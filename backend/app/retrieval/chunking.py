import hashlib
import re
from typing import Literal

from pydantic import Field

from app.models.artifact import DocumentChunkDocument
from app.models.common import StrictModel

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9(\[])")
_SECTION_CANONICAL_MAP: dict[str, str] = {
    "abstract": "Abstract",
    "introduction": "Introduction",
    "background": "Introduction",
    "related work": "Introduction",
    "method": "Methods",
    "methods": "Methods",
    "methodology": "Methods",
    "experimental setup": "Methods",
    "materials and methods": "Methods",
    "result": "Results",
    "results": "Results",
    "experiments": "Results",
    "evaluation": "Results",
    "discussion": "Discussion",
    "limitation": "Limitations",
    "limitations": "Limitations",
    "conclusion": "Conclusion",
    "conclusions": "Conclusion",
}


def estimate_tokens(text: str) -> int:
    """Fast deterministic token estimate (~4 chars/token or word count * 1.3)."""
    words = len(text.split())
    return max(1, int(words * 1.3))


def normalize_section_label(section_path: list[str]) -> str:
    """Map raw section headings into canonical scientific section names while preserving path."""
    if not section_path:
        return "Body"
    raw = " > ".join(s.strip() for s in section_path if s.strip())
    head = section_path[0].strip().lower()
    canonical = _SECTION_CANONICAL_MAP.get(head)
    if canonical and len(section_path) == 1:
        return canonical
    return raw or "Body"


def deterministic_chunk_id(
    *,
    paper_id: str,
    document_version: str,
    chunk_index: int,
    content_hash: str,
) -> str:
    """Generate deterministic chunk ID from paper identity, version, index, and content hash."""
    raw = f"{paper_id}|{document_version}|{chunk_index}|{content_hash}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


class ScientificChunk(StrictModel):
    """Structure-aware scientific chunk with parent-child linkage and provenance."""

    chunk_id: str
    parent_chunk_id: str | None = None
    paper_id: str
    document_version: str = "v1"
    chunk_index: int = Field(ge=0)
    kind: Literal["section_text", "table", "caption", "footnote", "abstract"]
    section: str
    page_number: int = Field(default=1, ge=1)
    text: str = Field(min_length=1)
    contextual_text: str = Field(min_length=1)
    content_hash: str
    token_estimate: int = Field(ge=1)
    evidence_type: Literal["full_text", "abstract"] = "full_text"


def _split_sentences_with_overlap(
    text: str,
    *,
    target_tokens: int,
    overlap_tokens: int,
) -> list[str]:
    """Split prose on sentence boundaries within `target_tokens` without breaking units/numbers."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if estimate_tokens(cleaned) <= target_tokens:
        return [cleaned]

    sentences = _SENTENCE_SPLIT_RE.split(cleaned)
    chunks: list[str] = []
    current: list[str] = []
    current_tokens = 0

    for sent in sentences:
        sent_tokens = estimate_tokens(sent)
        if current and current_tokens + sent_tokens > target_tokens:
            chunks.append(" ".join(current))
            # Keep trailing sentences up to overlap_tokens
            overlap: list[str] = []
            ov_tokens = 0
            for prev in reversed(current):
                pt = estimate_tokens(prev)
                if ov_tokens + pt > overlap_tokens and overlap:
                    break
                overlap.insert(0, prev)
                ov_tokens += pt
            current = overlap
            current_tokens = ov_tokens
        current.append(sent)
        current_tokens += sent_tokens

    if current:
        chunks.append(" ".join(current))
    return chunks


def chunk_scientific_document(
    *,
    paper_id: str,
    paper_title: str,
    raw_chunks: list[DocumentChunkDocument],
    abstract: str | None = None,
    document_version: str = "v1",
    target_tokens: int = 450,
    overlap_tokens: int = 64,
) -> list[ScientificChunk]:
    """Convert parsed document chunks into structure-aware, parent-child linked chunks.

    - Tables and captions are kept intact (never split mid-row).
    - Sections larger than `target_tokens` split on sentence boundaries with overlap and share
      a deterministic `parent_chunk_id` so retrieval can expand to the full section.
    - Deduplicates repeated abstract text when an abstract chunk is already present.
    """
    results: list[ScientificChunk] = []
    seen_hashes: set[str] = set()
    idx = 0

    for raw in raw_chunks:
        text = raw.text.strip()
        if not text:
            continue
        section = normalize_section_label(raw.section_path)
        evidence_type: Literal["full_text", "abstract"] = (
            "abstract" if raw.kind == "abstract" else "full_text"
        )

        # Keep tables, captions, and short sections intact
        if raw.kind in ("table", "caption", "footnote") or estimate_tokens(text) <= target_tokens:
            chash = hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]
            if chash in seen_hashes:
                continue
            seen_hashes.add(chash)
            cid = deterministic_chunk_id(
                paper_id=paper_id,
                document_version=document_version,
                chunk_index=idx,
                content_hash=chash,
            )
            results.append(
                ScientificChunk(
                    chunk_id=cid,
                    parent_chunk_id=None,
                    paper_id=paper_id,
                    document_version=document_version,
                    chunk_index=idx,
                    kind=raw.kind,
                    section=section,
                    page_number=raw.page_number,
                    text=text,
                    contextual_text=f"Paper: {paper_title} | Section: {section}\n\n{text}",
                    content_hash=chash,
                    token_estimate=estimate_tokens(text),
                    evidence_type=evidence_type,
                )
            )
            idx += 1
            continue

        # Long section: assign a parent ID and split on sentence boundaries
        parent_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]
        parent_id = deterministic_chunk_id(
            paper_id=paper_id,
            document_version=document_version,
            chunk_index=idx,
            content_hash=f"parent:{parent_hash}",
        )
        for piece in _split_sentences_with_overlap(
            text, target_tokens=target_tokens, overlap_tokens=overlap_tokens
        ):
            chash = hashlib.sha256(piece.encode("utf-8")).hexdigest()[:24]
            if chash in seen_hashes:
                continue
            seen_hashes.add(chash)
            cid = deterministic_chunk_id(
                paper_id=paper_id,
                document_version=document_version,
                chunk_index=idx,
                content_hash=chash,
            )
            results.append(
                ScientificChunk(
                    chunk_id=cid,
                    parent_chunk_id=parent_id,
                    paper_id=paper_id,
                    document_version=document_version,
                    chunk_index=idx,
                    kind=raw.kind,
                    section=section,
                    page_number=raw.page_number,
                    text=piece,
                    contextual_text=f"Paper: {paper_title} | Section: {section}\n\n{piece}",
                    content_hash=chash,
                    token_estimate=estimate_tokens(piece),
                    evidence_type=evidence_type,
                )
            )
            idx += 1

    # Add abstract only if not already represented in parsed chunks
    if abstract and abstract.strip():
        abs_text = abstract.strip()
        abs_hash = hashlib.sha256(abs_text.encode("utf-8")).hexdigest()[:24]
        if abs_hash not in seen_hashes:
            cid = deterministic_chunk_id(
                paper_id=paper_id,
                document_version=document_version,
                chunk_index=idx,
                content_hash=abs_hash,
            )
            results.append(
                ScientificChunk(
                    chunk_id=cid,
                    parent_chunk_id=None,
                    paper_id=paper_id,
                    document_version=document_version,
                    chunk_index=idx,
                    kind="abstract",
                    section="Abstract",
                    page_number=1,
                    text=abs_text,
                    contextual_text=f"Paper: {paper_title} | Section: Abstract\n\n{abs_text}",
                    content_hash=abs_hash,
                    token_estimate=estimate_tokens(abs_text),
                    evidence_type="abstract",
                )
            )

    return results
