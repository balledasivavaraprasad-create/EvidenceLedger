import hashlib
import logging
from typing import Any, Literal

from defusedxml import ElementTree as DefusedET

from app.core.config import Settings
from app.core.security import SsrfBlockedError, safe_storage_path, validate_outbound_url
from app.ingestion.acquisition import ArtifactAcquisitionService
from app.ingestion.parser import parse_jats_xml_to_chunks
from app.literature.adapters.provider_registry import LiteratureProviderRegistry
from app.literature.models.records import (
    LiteratureIngestionJobDocument,
    PaperAccessRightsDocument,
    PaperFulltextDocument,
)
from app.literature.providers.base import PermissionRestrictionError
from app.literature.providers.europe_pmc import EuropePMCProvider
from app.literature.providers.pmc import PMCProvider
from app.models.artifact import DocumentChunkDocument, MatchVerification, SourceArtifactDocument
from app.models.common import utc_now
from app.models.paper import PaperDocument
from app.repositories.artifacts import ArtifactRepository
from app.repositories.literature import LiteratureRepository
from app.repositories.papers import PaperRepository

_ALLOWED_FULLTEXT_HOSTS = {
    "www.ebi.ac.uk",
    "europepmc.org",
    "pmc.ncbi.nlm.nih.gov",
    "www.ncbi.nlm.nih.gov",
    "arxiv.org",
    "export.arxiv.org",
    "api.openalex.org",
}


class FulltextRetrievalService:
    """Rights-gated full-text downloader, safe XML/PDF parser, and RAG chunk persister."""

    def __init__(
        self,
        *,
        registry: LiteratureProviderRegistry,
        paper_repo: PaperRepository,
        lit_repo: LiteratureRepository,
        artifact_repo: ArtifactRepository,
        acquisition: ArtifactAcquisitionService,
        settings: Settings,
        workflow: Any | None = None,
        vector_indexer: Any | None = None,
    ) -> None:
        self._registry = registry
        self._paper_repo = paper_repo
        self._lit_repo = lit_repo
        self._artifact_repo = artifact_repo
        self._acquisition = acquisition
        self._settings = settings
        self._workflow = workflow
        self._vector_indexer = vector_indexer

    async def execute_job(
        self,
        *,
        job: LiteratureIngestionJobDocument,
        paper: PaperDocument,
        access_rights: PaperAccessRightsDocument,
        run_rag_extraction: bool = False,
    ) -> LiteratureIngestionJobDocument:
        """Execute permitted full-text retrieval and hand chunks off to the RAG store."""
        await self._lit_repo.update_job(
            job.id, status="running", processing_stage="verifying_rights"
        )

        try:
            if (
                access_rights.tdm_permitted != "allowed"
                or access_rights.storage_permitted != "allowed"
            ):
                raise PermissionRestrictionError(
                    f"Full-text retrieval denied ({access_rights.access_status}): "
                    f"{access_rights.usage_terms or 'Permission not granted'}",
                    provider=access_rights.retrieval_method or "access_resolver",
                )

            raw_bytes: bytes
            fmt: Literal["jats_xml", "bioc_xml", "pdf", "html"]
            provider_used = access_rights.retrieval_method or "direct_oa"

            # Prefer structured XML via Europe PMC / PMC BioC when PMCID + OA subset confirmed
            epmc = self._registry.get("europe_pmc")
            pmc = self._registry.get("pmc")
            if (
                paper.identifiers.pmcid
                and isinstance(epmc, EuropePMCProvider)
                and access_rights.fulltext_format in {"jats_xml", "bioc_xml"}
            ):
                raw_bytes = await epmc.fetch_permitted_fulltext_xml(
                    paper.identifiers.pmcid,
                    is_open_access=(access_rights.access_status == "open_access"),
                )
                fmt = "jats_xml"
                provider_used = "europe_pmc"
            elif (
                paper.identifiers.pmcid
                and isinstance(pmc, PMCProvider)
                and access_rights.fulltext_format == "bioc_xml"
            ):
                raw_bytes = await pmc.fetch_bioc_fulltext_xml(
                    paper.identifiers.pmcid,
                    verified_oa_subset=True,
                )
                fmt = "bioc_xml"
                provider_used = "pmc"
            else:
                if not access_rights.fulltext_url:
                    raise PermissionRestrictionError(
                        "No permitted full-text URL available for retrieval",
                        provider="access_resolver",
                    )
                validated_url = await validate_outbound_url(access_rights.fulltext_url)
                from urllib.parse import urlparse

                host = (urlparse(validated_url).hostname or "").lower()
                if (
                    host not in _ALLOWED_FULLTEXT_HOSTS
                    and access_rights.access_status != "open_access"
                ):
                    raise SsrfBlockedError(f"Host {host} is not in allowlisted full-text domains")
                raw_bytes, detected_fmt, _ = await self._acquisition.download_verified_bytes(
                    validated_url
                )
                fmt = "jats_xml" if detected_fmt == "jats_xml" else detected_fmt

            await self._lit_repo.update_job(
                job.id, processing_stage="parsing_sections", source_provider=provider_used
            )

            sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
            chunks: list[DocumentChunkDocument] = []
            artifact_id = f"lit_{sha256_hex[:16]}"

            if fmt in {"jats_xml", "bioc_xml"}:
                # Validate safely with defusedxml before parsing sections
                DefusedET.fromstring(raw_bytes)
                ext = ".xml"
                storage_path = safe_storage_path(
                    self._settings.artifact_storage_dir, sha256_hex, ext
                )
                storage_path.parent.mkdir(parents=True, exist_ok=True)
                storage_path.write_bytes(raw_bytes)
                artifact_doc = SourceArtifactDocument(
                    paper_id=paper.id,
                    source_url=access_rights.fulltext_url or "",
                    artifact_type="jats_xml",
                    sha256=sha256_hex,
                    byte_size=len(raw_bytes),
                    storage_uri=str(storage_path),
                    match_verification=MatchVerification(
                        verified_by_doi=bool(paper.identifiers.doi),
                        verified_by_title=True,
                        method="doi_exact",
                        confidence=1.0,
                    ),
                )
                persisted_art, _created = await self._artifact_repo.insert_if_new(artifact_doc)
                artifact_id = persisted_art.id
                chunks = parse_jats_xml_to_chunks(
                    paper_id=paper.id,
                    artifact_id=artifact_id,
                    xml_bytes=raw_bytes,
                )
                await self._artifact_repo.insert_chunks(chunks)
                await self._artifact_repo.update_status(artifact_id, "parsed")
            else:
                # Delegate PDF/HTML storage + chunk parsing to ArtifactAcquisitionService
                persisted_art, _created = await self._acquisition.acquire_for_paper(
                    paper=paper,
                    explicit_url=access_rights.fulltext_url,
                )
                artifact_id = persisted_art.id
                chunks = await self._artifact_repo.list_chunks_for_artifact(artifact_id)

            await self._lit_repo.upsert_fulltext_record(
                PaperFulltextDocument(
                    paper_id=paper.id,
                    artifact_id=artifact_id,
                    provider=provider_used,
                    content_format=fmt,
                    sha256=sha256_hex,
                    byte_size=len(raw_bytes),
                    section_count=len({c.section_path[0] for c in chunks if c.section_path}),
                    chunk_count=len(chunks),
                    license_name=access_rights.license_name,
                    ai_processing_permitted=access_rights.ai_processing_permitted,
                )
            )

            paper.full_text_status = "retrieved"
            paper.updated_at = utc_now()
            await self._paper_repo.upsert_paper(paper)

            if self._vector_indexer is not None and chunks:
                try:
                    await self._vector_indexer.index_paper(
                        paper=paper,
                        access_rights=access_rights,
                        raw_chunks=chunks,
                        is_public=True,
                    )
                except Exception as exc:
                    logging.getLogger(__name__).warning(
                        "Vector indexing skipped for %s: %s", paper.id, exc
                    )

            extraction_run_id: str | None = None
            if (
                run_rag_extraction
                and self._workflow is not None
                and access_rights.ai_processing_permitted == "allowed"
            ):
                result = await self._workflow.ainvoke(
                    {
                        "paper": paper,
                        "explicit_url": access_rights.fulltext_url,
                        "user_notes": "Unified literature RAG ingestion",
                    }
                )
                run_obj = result.get("run")
                if run_obj is not None:
                    extraction_run_id = getattr(run_obj, "id", None)

            updated = await self._lit_repo.update_job(
                job.id,
                status="completed",
                processing_stage="completed",
                artifact_id=artifact_id,
                extraction_run_id=extraction_run_id,
                chunks_created=len(chunks),
            )
            return updated or job

        except PermissionRestrictionError as exc:
            updated = await self._lit_repo.update_job(
                job.id,
                status="failed",
                processing_stage="rights_check",
                failure_classification=exc.error_type,
                error_message=str(exc),
            )
            return updated or job
        except SsrfBlockedError as exc:
            updated = await self._lit_repo.update_job(
                job.id,
                status="failed",
                processing_stage="security_validation",
                failure_classification="ssrf_blocked",
                error_message=str(exc),
            )
            return updated or job
        except Exception as exc:
            updated = await self._lit_repo.update_job(
                job.id,
                status="failed",
                processing_stage="retrieval",
                failure_classification=type(exc).__name__,
                error_message=str(exc)[:300],
            )
            return updated or job
