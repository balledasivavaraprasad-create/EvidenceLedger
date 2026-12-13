from typing import Literal

from app.literature.models.records import (
    AccessStatus,
    OALocationRecord,
    PaperAccessRightsDocument,
    TriStatePermission,
)
from app.literature.schemas.literature import NormalizedProviderPaper
from app.models.paper import PaperDocument

_PERMISSIVE_AI_LICENSES = {
    "cc-by",
    "cc0",
    "cc-by-sa",
    "public-domain",
    "mit",
    "apache-2.0",
}

_TDM_ONLY_LICENSES = {
    "cc-by-nc",
    "cc-by-nc-sa",
    "cc-by-nd",
    "cc-by-nc-nd",
}


def _normalize_license_token(raw_license: str | None) -> str | None:
    if not raw_license:
        return None
    low = raw_license.strip().lower()
    for token in ("cc-by-nc-nd", "cc-by-nc-sa", "cc-by-nc", "cc-by-nd", "cc-by-sa", "cc-by", "cc0"):
        if token in low or token.replace("-", " ") in low:
            return token
    if "creativecommons.org/licenses/by-nc-nd" in low:
        return "cc-by-nc-nd"
    if "creativecommons.org/licenses/by-nc-sa" in low:
        return "cc-by-nc-sa"
    if "creativecommons.org/licenses/by-nc" in low:
        return "cc-by-nc"
    if "creativecommons.org/licenses/by-sa" in low:
        return "cc-by-sa"
    if "creativecommons.org/licenses/by/" in low:
        return "cc-by"
    if "creativecommons.org/publicdomain/zero" in low:
        return "cc0"
    return raw_license.strip()


class AccessResolver:
    """Explicit full-text access & rights resolver (never defaults unknown to allowed)."""

    def resolve(
        self,
        *,
        paper: PaperDocument,
        locations: list[OALocationRecord],
        source_records: list[NormalizedProviderPaper] | None = None,
    ) -> PaperAccessRightsDocument:
        oa_evidence: list[str] = []
        license_name: str | None = _normalize_license_token(paper.oa_status.license)
        license_source: str | None = None
        license_url: str | None = None

        if paper.oa_status.license:
            license_source = "paper_metadata"

        epmc_oa_subset = False
        for rec in source_records or []:
            if rec.provider == "europe_pmc" and rec.is_oa_subset:
                epmc_oa_subset = True
                oa_evidence.append("europe_pmc:isOpenAccess=Y")
            if rec.oa_status.is_oa:
                oa_evidence.append(f"{rec.provider}:is_oa=true")
            if not license_name and rec.oa_status.license:
                license_name = _normalize_license_token(rec.oa_status.license)
                license_source = rec.provider

        for loc in locations:
            if not license_name and loc.license:
                license_name = _normalize_license_token(loc.license)
                license_source = loc.source_provider
            oa_evidence.append(f"{loc.source_provider}:{loc.host_type}")

        # Prefer structured XML over PDF when permitted
        xml_loc = next((loc for loc in locations if loc.xml_url), None)
        pdf_loc = next((loc for loc in locations if loc.pdf_url), None)
        best_loc = xml_loc or pdf_loc or (locations[0] if locations else None)

        fulltext_url: str | None = None
        fulltext_format: Literal["jats_xml", "bioc_xml", "pdf", "html", "none"] = "none"
        retrieval_method: str | None = None
        article_version: str | None = best_loc.version if best_loc else None

        if xml_loc and xml_loc.xml_url and epmc_oa_subset:
            fulltext_url = xml_loc.xml_url
            fulltext_format = "bioc_xml" if "BioC_xml" in xml_loc.xml_url else "jats_xml"
            retrieval_method = xml_loc.source_provider
        elif pdf_loc and pdf_loc.pdf_url:
            fulltext_url = pdf_loc.pdf_url
            fulltext_format = "pdf"
            retrieval_method = pdf_loc.source_provider
        elif paper.oa_status.oa_url:
            fulltext_url = paper.oa_status.oa_url
            fulltext_format = "pdf" if paper.oa_status.oa_url.lower().endswith(".pdf") else "html"
            retrieval_method = "canonical_oa_url"

        # Determine access status
        access_status: AccessStatus = "unknown"
        if paper.oa_status.is_oa or epmc_oa_subset:
            if (
                best_loc
                and best_loc.host_type == "repository"
                and license_name not in _PERMISSIVE_AI_LICENSES
            ):
                access_status = "repository_copy_available"
            else:
                access_status = "open_access"
        elif locations:
            access_status = "repository_copy_available"
        elif paper.abstract:
            access_status = "abstract_only"

        # Strict tri-state rights evaluation (never default unknown -> allowed)
        tdm_permitted: TriStatePermission = "unknown"
        storage_permitted: TriStatePermission = "unknown"
        ai_processing_permitted: TriStatePermission = "unknown"
        usage_terms = (
            "License not explicitly verified; human inspection required prior to AI processing."
        )

        norm_lic = (license_name or "").lower()
        if norm_lic in _PERMISSIVE_AI_LICENSES or epmc_oa_subset:
            tdm_permitted = "allowed"
            storage_permitted = "allowed"
            ai_processing_permitted = "allowed"
            lic_label = license_name or "PMC/EuropePMC OA Subset"
            usage_terms = f"Permitted under verified open license ({lic_label})."
            if norm_lic.startswith("cc-"):
                license_url = (
                    f"https://creativecommons.org/licenses/{norm_lic.removeprefix('cc-')}/4.0/"
                )
        elif norm_lic in _TDM_ONLY_LICENSES:
            tdm_permitted = "allowed"
            storage_permitted = "allowed"
            ai_processing_permitted = "unknown"
            usage_terms = (
                f"Restricted/non-commercial license ({license_name}); "
                "confirm external AI processing terms."
            )
        elif access_status == "abstract_only":
            tdm_permitted = "denied"
            storage_permitted = "denied"
            ai_processing_permitted = "denied"
            usage_terms = (
                "No open-access full text found; retain bibliographic metadata and abstract only."
            )

        # Deduplicate evidence tokens preserving order
        dedup_evidence = list(dict.fromkeys(oa_evidence))

        return PaperAccessRightsDocument(
            paper_id=paper.id,
            access_status=access_status,
            license_name=license_name,
            license_url=license_url,
            license_source=license_source,
            oa_evidence=dedup_evidence,
            oa_locations=locations,
            fulltext_url=fulltext_url,
            fulltext_format=fulltext_format,
            article_version=article_version,
            retrieval_method=retrieval_method,
            usage_terms=usage_terms,
            tdm_permitted=tdm_permitted,
            storage_permitted=storage_permitted,
            ai_processing_permitted=ai_processing_permitted,
        )
