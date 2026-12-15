import math
import re
from collections import Counter
from typing import Literal

from pydantic import Field

from app.core.db import MongoDatabaseType
from app.models.common import StrictModel
from app.models.paper import PaperDocument

_TOKEN_RE = re.compile(r"[a-zA-Z0-9-]{2,}")
_TOKEN_CACHE: dict[str, list[str]] = {}
_TOKEN_CACHE_MAX = 2048


class RetrievedPassage(StrictModel):
    """Grounded passage retrieved from `document_chunks` or paper abstract."""

    passage_id: str
    paper_id: str
    paper_title: str
    doi: str | None = None
    pmid: str | None = None
    pmcid: str | None = None
    source_url: str | None = None
    chunk_id: str | None = None
    section: str = ""
    page_number: int | None = None
    evidence_type: Literal["full_text", "abstract"] = "abstract"
    text: str
    score: float = Field(default=0.0)


def _tokenize(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN_RE.findall(text)]


def _cached_tokenize(cache_key: str, text: str) -> list[str]:
    cached = _TOKEN_CACHE.get(cache_key)
    if cached is not None:
        return cached
    tokens = _tokenize(text)
    if len(_TOKEN_CACHE) >= _TOKEN_CACHE_MAX:
        _TOKEN_CACHE.clear()
    _TOKEN_CACHE[cache_key] = tokens
    return tokens


class LocalPassageRetriever:
    """BM25 / TF-IDF local retriever over MongoDB `document_chunks` and paper abstracts.

    Note: Standard local MongoDB 8.0 Community containers do not support Atlas `$vectorSearch`;
    this retriever executes deterministic lexical/BM25 scoring across persisted chunks cleanly.
    """

    def __init__(self, db: MongoDatabaseType) -> None:
        self._chunks = db["document_chunks"]

    async def retrieve(
        self,
        *,
        query: str,
        papers: list[PaperDocument],
        max_passages: int = 16,
    ) -> list[RetrievedPassage]:
        if not papers:
            return []

        paper_map = {p.id: p for p in papers}
        paper_ids = list(paper_map.keys())
        candidates: list[RetrievedPassage] = []

        cursor = self._chunks.find({"paper_id": {"$in": paper_ids}}).limit(600)
        chunk_docs = await cursor.to_list(length=600)
        papers_with_fulltext: set[str] = set()

        for doc in chunk_docs:
            pid = str(doc.get("paper_id") or "")
            paper = paper_map.get(pid)
            text = str(doc.get("text") or "").strip()
            if not paper or not text:
                continue
            papers_with_fulltext.add(pid)
            sec_path = doc.get("section_path") or []
            section = " > ".join(str(s) for s in sec_path) if sec_path else ""
            candidates.append(
                RetrievedPassage(
                    passage_id=str(doc.get("_id") or ""),
                    paper_id=pid,
                    paper_title=paper.title,
                    doi=paper.identifiers.doi,
                    pmid=paper.identifiers.pmid,
                    pmcid=paper.identifiers.pmcid,
                    source_url=paper.canonical_url,
                    chunk_id=str(doc.get("_id") or ""),
                    section=section,
                    page_number=doc.get("page_number"),
                    evidence_type="full_text",
                    text=text,
                )
            )

        # For papers without persisted full-text chunks, include abstract cleanly tagged `abstract`
        for pid, paper in paper_map.items():
            if pid in papers_with_fulltext or not paper.abstract:
                continue
            candidates.append(
                RetrievedPassage(
                    passage_id=f"abs:{pid}",
                    paper_id=pid,
                    paper_title=paper.title,
                    doi=paper.identifiers.doi,
                    pmid=paper.identifiers.pmid,
                    pmcid=paper.identifiers.pmcid,
                    source_url=paper.canonical_url,
                    chunk_id=None,
                    section="Abstract",
                    page_number=1,
                    evidence_type="abstract",
                    text=paper.abstract.strip(),
                )
            )

        if not candidates:
            return []

        # BM25-style scoring with full-text priority bonus
        q_tokens = _tokenize(query)
        doc_tokens = [
            _cached_tokenize(f"{c.passage_id}:{len(c.text)}", c.text) for c in candidates
        ]
        n_docs = len(candidates)
        avg_dl = sum(len(dt) for dt in doc_tokens) / max(1, n_docs)

        df: Counter[str] = Counter()
        for dt in doc_tokens:
            for tok in set(dt):
                df[tok] += 1

        k1, b = 1.5, 0.75
        for cand, dt in zip(candidates, doc_tokens, strict=True):
            tf = Counter(dt)
            dl = len(dt)
            score = 0.0
            for qt in q_tokens:
                freq = tf.get(qt, 0)
                if freq == 0:
                    continue
                idf = math.log((n_docs - df[qt] + 0.5) / (df[qt] + 0.5) + 1.0)
                denom = freq + k1 * (1.0 - b + b * (dl / max(1.0, avg_dl)))
                score += idf * ((freq * (k1 + 1.0)) / max(0.01, denom))
            if cand.evidence_type == "full_text":
                score *= 1.2
            cand.score = round(score, 4)

        candidates.sort(key=lambda c: c.score, reverse=True)
        return candidates[:max_passages]
