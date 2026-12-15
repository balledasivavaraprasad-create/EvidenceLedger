import hashlib
from difflib import SequenceMatcher
from typing import Literal
from urllib.parse import urljoin

import httpx

from app.core.config import Settings
from app.core.security import (
    ArtifactTooLargeError,
    ResolverFn,
    SsrfBlockedError,
    safe_storage_path,
    validate_outbound_url,
)
from app.ingestion.parser import (
    extract_first_pages_text,
    parse_jats_xml_to_chunks,
    parse_pdf_to_chunks,
)
from app.models.artifact import DocumentChunkDocument, MatchVerification, SourceArtifactDocument
from app.models.paper import PaperDocument
from app.repositories.artifacts import ArtifactRepository
from app.security.scanner import MalwareScannerService


def _verify_text_matches_paper(text: str, paper: PaperDocument) -> MatchVerification:
    lowered = text.lower()
    if paper.identifiers.doi and paper.identifiers.doi.lower() in lowered:
        return MatchVerification(
            verified_by_doi=True,
            verified_by_title=True,
            method="doi_exact",
            confidence=1.0,
        )
    if paper.identifiers.arxiv_id and paper.identifiers.arxiv_id.lower() in lowered:
        return MatchVerification(
            verified_by_doi=True,
            verified_by_title=True,
            method="doi_exact",
            confidence=0.95,
        )

    title_norm = " ".join(paper.title.lower().split())
    text_norm = " ".join(lowered.split())
    if title_norm and title_norm in text_norm:
        return MatchVerification(
            verified_by_title=True,
            method="title_fuzzy",
            confidence=0.9,
        )

    snippet = text_norm[: max(len(title_norm) * 3, 400)]
    ratio = SequenceMatcher(None, title_norm, snippet).ratio()
    if ratio >= 0.65:
        return MatchVerification(
            verified_by_title=True,
            method="title_fuzzy",
            confidence=round(ratio, 3),
        )
    return MatchVerification(method="unverified", confidence=round(ratio, 3))


class ArtifactAcquisitionService:
    """SSRF-safe full-text downloader, integrity checker, and coordinate chunk persister."""

    def __init__(
        self,
        *,
        http: httpx.AsyncClient,
        settings: Settings,
        repo: ArtifactRepository,
        url_resolver: ResolverFn | None = None,
    ) -> None:
        self._http = http
        self._settings = settings
        self._repo = repo
        self._resolver = url_resolver

    async def download_verified_bytes(
        self,
        initial_url: str,
        *,
        max_redirects: int = 3,
    ) -> tuple[bytes, Literal["pdf", "jats_xml", "html"], str]:
        """Download bytes after validating initial URL and every redirect target against SSRF."""
        current_url = await validate_outbound_url(initial_url, resolver=self._resolver)
        hops = 0

        while True:
            response = await self._http.get(current_url, follow_redirects=False)
            if response.status_code in {301, 302, 303, 307, 308}:
                hops += 1
                if hops > max_redirects:
                    raise SsrfBlockedError("Exceeded maximum permitted redirect hops")
                location = response.headers.get("location")
                if not location:
                    raise SsrfBlockedError("Redirect response missing Location header")
                next_url = urljoin(current_url, location)
                current_url = await validate_outbound_url(next_url, resolver=self._resolver)
                continue

            response.raise_for_status()
            payload = response.content
            if len(payload) > self._settings.max_artifact_bytes:
                raise ArtifactTooLargeError(
                    f"Artifact byte size {len(payload)} exceeds {self._settings.max_artifact_bytes}"
                )

            content_type = response.headers.get("content-type", "").lower()
            artifact_type = self._detect_type(payload, content_type)
            return payload, artifact_type, current_url

    async def acquire_for_paper(
        self,
        paper: PaperDocument,
        *,
        explicit_url: str | None = None,
    ) -> tuple[SourceArtifactDocument, bool]:
        """Acquire, hash, verify, store, and parse chunks for a paper artifact."""
        candidate_url = (
            explicit_url
            or paper.oa_status.oa_url
            or (paper.source_urls[0] if paper.source_urls else None)
        )
        if not candidate_url:
            raise ValueError(f"Paper {paper.id} has no resolvable open-access artifact URL")

        raw_bytes, artifact_type, final_url = await self.download_verified_bytes(candidate_url)
        scan_res = await MalwareScannerService(self._settings).scan_bytes(
            raw_bytes,
            declared_kind=artifact_type,
            max_bytes=self._settings.max_artifact_bytes,
        )
        if not scan_res.clean:
            raise SsrfBlockedError(
                f"Artifact quarantined by security scanner ({scan_res.threat_name})"
            )
        sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
        ext = ".pdf" if artifact_type == "pdf" else ".xml"

        self._settings.artifact_storage_dir.mkdir(parents=True, exist_ok=True)
        dest_path = safe_storage_path(self._settings.artifact_storage_dir, sha256_hex, ext)
        if not dest_path.exists():
            dest_path.write_bytes(raw_bytes)

        if artifact_type == "pdf":
            opening_text = extract_first_pages_text(raw_bytes, max_pages=2)
            verification = _verify_text_matches_paper(opening_text, paper)
            page_count, chunks = parse_pdf_to_chunks(paper.id, "pending", raw_bytes)
        else:
            decoded = raw_bytes.decode("utf-8", errors="replace")
            verification = _verify_text_matches_paper(decoded[:6000], paper)
            page_count = 1
            chunks = parse_jats_xml_to_chunks(paper.id, "pending", raw_bytes)

        artifact = SourceArtifactDocument(
            paper_id=paper.id,
            artifact_type=artifact_type,
            source_url=final_url,
            storage_uri=str(dest_path),
            sha256=sha256_hex,
            byte_size=len(raw_bytes),
            page_count=page_count,
            match_verification=verification,
            extraction_status="parsed" if chunks else "acquired",
        )
        saved_artifact, created = await self._repo.insert_if_new(artifact)
        if created and chunks:
            bound_chunks: list[DocumentChunkDocument] = [
                chunk.model_copy(update={"artifact_id": saved_artifact.id}) for chunk in chunks
            ]
            await self._repo.insert_chunks(bound_chunks)
        return saved_artifact, created

    @staticmethod
    def _detect_type(payload: bytes, content_type: str) -> Literal["pdf", "jats_xml", "html"]:
        if payload.startswith(b"%PDF-") or "application/pdf" in content_type:
            return "pdf"
        trimmed = payload.lstrip()
        if "xml" in content_type or trimmed.startswith(b"<?xml") or trimmed.startswith(b"<article"):
            return "jats_xml"
        return "html"
