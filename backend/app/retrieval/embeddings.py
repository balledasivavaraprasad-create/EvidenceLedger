import asyncio
import hashlib
import logging
from collections import OrderedDict
from typing import Any, Literal, cast

from google.genai import types
from pinecone import Pinecone
from pydantic import Field

from app.core.config import Settings
from app.inference.gateway import get_inference_gateway
from app.models.common import StrictModel
from app.security.privacy import get_privacy_service

_LOGGER = logging.getLogger(__name__)


class SparseVector(StrictModel):
    """Sparse lexical vector representation compatible with Pinecone sparse indexes."""

    indices: list[int] = Field(default_factory=list)
    values: list[float] = Field(default_factory=list)


class EmbeddingService:
    """Async batched dense + sparse embedding service with content-hash caching & validation."""

    def __init__(
        self,
        settings: Settings,
        *,
        genai_client: Any | None = None,
        pinecone_client: Any | None = None,
    ) -> None:
        self._settings = settings
        self._genai = genai_client or get_inference_gateway(settings)._client
        self._pc = pinecone_client or (
            Pinecone(api_key=settings.pinecone_api_key) if settings.pinecone_api_key else None
        )
        self._dense_cache: OrderedDict[str, list[float]] = OrderedDict()
        self._sparse_cache: OrderedDict[str, SparseVector] = OrderedDict()
        self._cache_max = 512

    @property
    def dense_available(self) -> bool:
        return self._genai is not None

    @property
    def sparse_available(self) -> bool:
        return self._pc is not None

    def _cache_key(self, kind: str, model: str, task_type: str, text: str) -> str:
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        return f"{kind}:{model}:{self._settings.embedding_dimension}:{task_type}:{digest}"

    def _validate_dimension(self, vec: list[float]) -> list[float]:
        expected = self._settings.embedding_dimension
        if len(vec) != expected:
            raise ValueError(
                f"Embedding dimension mismatch: expected {expected}, got {len(vec)}"
            )
        return vec

    async def embed_dense(
        self,
        texts: list[str],
        *,
        task_type: Literal["RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY"] = "RETRIEVAL_DOCUMENT",
        batch_size: int = 32,
    ) -> list[list[float]]:
        """Generate batched dense embeddings via Gemini with content-hash caching."""
        if not texts:
            return []
        if self._genai is None:
            raise RuntimeError("GEMINI_API_KEY is required for dense embeddings")

        results: dict[int, list[float]] = {}
        pending_indices: list[int] = []
        pending_texts: list[str] = []

        for i, text in enumerate(texts):
            truncated = get_privacy_service().sanitize(text[:8000]).sanitized_text
            key = self._cache_key("dense", self._settings.embedding_model, task_type, truncated)
            cached = self._dense_cache.get(key)
            if cached is not None:
                results[i] = cached
            else:
                pending_indices.append(i)
                pending_texts.append(truncated)

        for start in range(0, len(pending_texts), batch_size):
            batch_texts = pending_texts[start : start + batch_size]
            batch_indices = pending_indices[start : start + batch_size]
            resp = await asyncio.wait_for(
                self._genai.aio.models.embed_content(
                    model=self._settings.embedding_model,
                    contents=cast(Any, batch_texts),
                    config=types.EmbedContentConfig(
                        task_type=task_type,
                        output_dimensionality=self._settings.embedding_dimension,
                    ),
                ),
                timeout=self._settings.http_timeout_sec,
            )
            embeddings = getattr(resp, "embeddings", None) or []
            if len(embeddings) != len(batch_texts):
                raise RuntimeError(
                    f"Gemini returned {len(embeddings)} embeddings for {len(batch_texts)} inputs"
                )
            for idx, txt, emb in zip(batch_indices, batch_texts, embeddings, strict=True):
                vec = self._validate_dimension([float(v) for v in emb.values])
                key = self._cache_key("dense", self._settings.embedding_model, task_type, txt)
                self._dense_cache[key] = vec
                self._dense_cache.move_to_end(key)
                while len(self._dense_cache) > self._cache_max:
                    self._dense_cache.popitem(last=False)
                results[idx] = vec

        return [results[i] for i in range(len(texts))]

    async def embed_sparse(
        self,
        texts: list[str],
        *,
        input_type: Literal["passage", "query"] = "passage",
        batch_size: int = 32,
    ) -> list[SparseVector]:
        """Generate learned sparse lexical vectors via Pinecone `pinecone-sparse-english-v0`."""
        if not texts:
            return []
        if self._pc is None:
            raise RuntimeError("PINECONE_API_KEY is required for Pinecone sparse embeddings")

        results: dict[int, SparseVector] = {}
        pending_indices: list[int] = []
        pending_texts: list[str] = []

        for i, text in enumerate(texts):
            truncated = get_privacy_service().sanitize(text[:4000]).sanitized_text
            key = self._cache_key(
                "sparse", self._settings.sparse_embedding_model, input_type, truncated
            )
            cached = self._sparse_cache.get(key)
            if cached is not None:
                results[i] = cached
            else:
                pending_indices.append(i)
                pending_texts.append(truncated)

        for start in range(0, len(pending_texts), batch_size):
            batch_texts = pending_texts[start : start + batch_size]
            batch_indices = pending_indices[start : start + batch_size]
            resp = await asyncio.wait_for(
                asyncio.to_thread(
                    self._pc.inference.embed,
                    model=self._settings.sparse_embedding_model,
                    inputs=batch_texts,
                    parameters={"input_type": input_type, "truncate": "END"},
                ),
                timeout=self._settings.http_timeout_sec,
            )
            data = getattr(resp, "data", None) or []
            for idx, txt, item in zip(batch_indices, batch_texts, data, strict=True):
                sv = SparseVector(
                    indices=[int(x) for x in (getattr(item, "sparse_indices", None) or [])],
                    values=[float(v) for v in (getattr(item, "sparse_values", None) or [])],
                )
                key = self._cache_key(
                    "sparse", self._settings.sparse_embedding_model, input_type, txt
                )
                self._sparse_cache[key] = sv
                results[idx] = sv

        return [results[i] for i in range(len(texts))]
