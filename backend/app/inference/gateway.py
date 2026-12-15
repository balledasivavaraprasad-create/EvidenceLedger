import asyncio
import logging
import random
import time
from collections import OrderedDict
from typing import Literal, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from app.core.config import Settings
from app.models.common import StrictModel
from app.security.secrets import get_secret_redactor

_LOGGER = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

InferenceTaskType = Literal[
    "simple_classification",
    "query_understanding",
    "structured_extraction",
    "scientific_synthesis",
    "semantic_verification",
    "contradiction_analysis",
]

# Verified available & live-tested Gemini models (excluding retired 2.5 models)
_TASK_MODEL_CHAINS: dict[InferenceTaskType, list[str]] = {
    "simple_classification": ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite"],
    "query_understanding": ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite"],
    "semantic_verification": ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite"],
    "structured_extraction": ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"],
    "scientific_synthesis": [
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-3.5-flash",
    ],
    "contradiction_analysis": [
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-3.5-flash",
    ],
}

_MODEL_PRICING_PER_M: dict[str, tuple[float, float]] = {
    "gemini-3.1-flash-lite": (0.10, 0.40),
    "gemini-3.5-flash-lite": (0.10, 0.40),
    "gemini-3.5-flash": (0.15, 0.60),
}


class InferenceRequest(StrictModel):
    """Typed request passed to the central InferenceGateway."""

    task_type: InferenceTaskType
    prompt: str = Field(min_length=1)
    system_instruction: str = ""
    preferred_model: str | None = None
    temperature: float = Field(default=0.1, ge=0.0, le=1.0)
    max_output_tokens: int = Field(default=3072, ge=64, le=8192)
    deadline_sec: float = Field(default=25.0, ge=2.0, le=120.0)
    priority: Literal["interactive", "background"] = "interactive"


class InferenceResponse(StrictModel):
    """Structured telemetry & output wrapper returned by InferenceGateway."""

    text: str
    model_used: str
    fallback_used: bool = False
    attempts: int = 1
    prompt_tokens: int = 0
    output_tokens: int = 0
    cached_tokens: int = 0
    estimated_cost_usd: float = 0.0
    latency_ms: float = 0.0
    measured: bool = False


class _ModelCircuit:
    def __init__(self) -> None:
        self.consecutive_failures: int = 0
        self.open_until: float = 0.0

    def is_open(self) -> bool:
        return time.monotonic() < self.open_until

    def record_success(self) -> None:
        self.consecutive_failures = 0
        self.open_until = 0.0

    def record_failure(self, *, cooldown_sec: float = 20.0) -> None:
        self.consecutive_failures += 1
        if self.consecutive_failures >= 2:
            self.open_until = time.monotonic() + cooldown_sec


class InferenceGateway:
    """Central governed AI inference gateway with adaptive routing, circuit breakers,
    bounded retries, fallback model chains, secret redaction, and usage accounting.
    """

    def __init__(
        self,
        *,
        api_key: str | None,
        default_model: str = "gemini-3.5-flash-lite",
        max_concurrent: int = 6,
    ) -> None:
        self._api_key = api_key
        self._default_model = default_model
        self._client: genai.Client | None = (
            genai.Client(api_key=api_key) if api_key else None
        )
        self._interactive_sem = asyncio.Semaphore(max_concurrent)
        self._bg_sem = asyncio.Semaphore(max(1, max_concurrent // 2))
        self._circuits: dict[str, _ModelCircuit] = {}
        self._secrets = get_secret_redactor()
        # Bounded embedding LRU cache keyed by (embedding_model, dim, sha256(text))
        self._embed_cache: OrderedDict[str, list[float]] = OrderedDict()
        self._embed_cache_max = 512

    @property
    def enabled(self) -> bool:
        return self._client is not None

    def _circuit(self, model: str) -> _ModelCircuit:
        if model not in self._circuits:
            self._circuits[model] = _ModelCircuit()
        return self._circuits[model]

    def select_models(
        self,
        task_type: InferenceTaskType,
        *,
        preferred_model: str | None = None,
    ) -> list[str]:
        """Return ordered verified model candidates skipping currently open circuits."""
        chain = list(_TASK_MODEL_CHAINS.get(task_type, [self._default_model]))
        if preferred_model and preferred_model not in chain:
            chain.insert(0, preferred_model)
        elif preferred_model and preferred_model in chain:
            chain.remove(preferred_model)
            chain.insert(0, preferred_model)

        healthy = [m for m in chain if not self._circuit(m).is_open()]
        return healthy if healthy else chain

    async def generate_structured(
        self,
        request: InferenceRequest,
        *,
        response_schema: type[T],
    ) -> tuple[T, InferenceResponse]:
        """Execute structured JSON generation with fallback routing and circuit breakers."""
        if self._client is None:
            raise RuntimeError("GEMINI_API_KEY is not configured")

        # Enforce secret redaction before any external model call
        safe_prompt = self._secrets.redact(request.prompt).redacted_text
        safe_sys = (
            self._secrets.redact(request.system_instruction).redacted_text
            if request.system_instruction
            else ""
        )

        candidates = self.select_models(
            request.task_type, preferred_model=request.preferred_model
        )
        sem = (
            self._interactive_sem
            if request.priority == "interactive"
            else self._bg_sem
        )

        t0 = time.perf_counter()
        attempts = 0
        last_exc: Exception | None = None
        primary_model = candidates[0]

        async with sem:
            async with asyncio.timeout(request.deadline_sec):
                for model_name in candidates:
                    attempts += 1
                    try:
                        cfg = types.GenerateContentConfig(
                            system_instruction=safe_sys or None,
                            response_mime_type="application/json",
                            response_schema=response_schema,
                            temperature=request.temperature,
                            max_output_tokens=request.max_output_tokens,
                        )
                        resp = await self._client.aio.models.generate_content(
                            model=model_name,
                            contents=safe_prompt,
                            config=cfg,
                        )
                        if not resp.text:
                            raise RuntimeError(f"Empty response from {model_name}")
                        parsed = response_schema.model_validate_json(resp.text)
                        self._circuit(model_name).record_success()

                        usage = resp.usage_metadata
                        p_tok = (usage.prompt_token_count or 0) if usage else 0
                        o_tok = (usage.candidates_token_count or 0) if usage else 0
                        c_tok = (
                            (getattr(usage, "cached_content_token_count", 0) or 0) if usage else 0
                        )
                        in_price, out_price = _MODEL_PRICING_PER_M.get(model_name, (0.10, 0.40))
                        cost = round(
                            (p_tok / 1_000_000) * in_price + (o_tok / 1_000_000) * out_price,
                            6,
                        )
                        return parsed, InferenceResponse(
                            text=resp.text,
                            model_used=model_name,
                            fallback_used=(model_name != primary_model),
                            attempts=attempts,
                            prompt_tokens=p_tok,
                            output_tokens=o_tok,
                            cached_tokens=c_tok,
                            estimated_cost_usd=cost,
                            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                            measured=bool(usage and p_tok > 0),
                        )
                    except Exception as exc:
                        last_exc = exc
                        err_str = str(exc).lower()
                        is_transient = (
                            "503" in err_str
                            or "429" in err_str
                            or "unavailable" in err_str
                            or "resource_exhausted" in err_str
                            or "servererror" in type(exc).__name__.lower()
                        )
                        _LOGGER.warning(
                            "InferenceGateway model=%s failed (%s); trying fallback",
                            model_name,
                            type(exc).__name__,
                        )
                        if is_transient:
                            self._circuit(model_name).record_failure(cooldown_sec=20.0)
                            await asyncio.sleep(random.uniform(0.1, 0.35))  # noqa: S311
                        else:
                            # Schema/validation or client error: still try next model once
                            self._circuit(model_name).record_failure(cooldown_sec=5.0)

        if last_exc is not None:
            raise last_exc
        raise RuntimeError("No candidate models available in InferenceGateway")


_GATEWAY_SINGLETONS: dict[str, InferenceGateway] = {}


def get_inference_gateway(settings: Settings) -> InferenceGateway:
    """Return cached InferenceGateway reusing a single genai.Client per API key."""
    key = f"{settings.gemini_api_key or 'none'}:{settings.gemini_model}"
    if key not in _GATEWAY_SINGLETONS:
        _GATEWAY_SINGLETONS[key] = InferenceGateway(
            api_key=settings.gemini_api_key,
            default_model=settings.gemini_model,
        )
    return _GATEWAY_SINGLETONS[key]
