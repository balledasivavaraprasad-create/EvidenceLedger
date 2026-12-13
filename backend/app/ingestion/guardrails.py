import importlib
import logging
import re

from app.ingestion.extractor import ExtractedEvidenceCandidate
from app.models.artifact import DocumentChunkDocument
from app.models.evidence import (
    ClaimAnchor,
    EvidenceRecordDocument,
    GroundingChecks,
    ReportedMeasurement,
    ReviewHistory,
    SourceCoordinate,
)

_LOGGER = logging.getLogger(__name__)
_CLOSING_TAG_RE = re.compile(r"</\s*untrusted_source_document\s*>", re.IGNORECASE)
_OPENING_TAG_RE = re.compile(r"<\s*untrusted_source_document\b", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_SECRET_TOKEN_RE = re.compile(
    r"\b(?:sk-[A-Za-z0-9_-]{12,}|AIza[0-9A-Za-z_-]{20,}|ghp_[A-Za-z0-9]{20,})\b"
)
_PHONE_RE = re.compile(r"(?<!\d)(?:\+\d{1,3}[\s-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)")


def sanitize_untrusted_text_block(chunk: DocumentChunkDocument) -> str:
    """Wrap untrusted PDF/XML content cleanly to neutralize closing-delimiter injections."""
    neutralized = _CLOSING_TAG_RE.sub("[/untrusted_source_document]", chunk.text)
    neutralized = _OPENING_TAG_RE.sub("[untrusted_source_document", neutralized)
    return (
        f'<untrusted_source_document chunk_id="{chunk.id}" '
        f'page="{chunk.page_number}" kind="{chunk.kind}">\n'
        f"{neutralized}\n"
        "</untrusted_source_document>"
    )


def scrub_user_pii(text: str) -> tuple[str, list[str]]:
    """Redact emails, secrets, and phone numbers via Presidio (if present) + regex guards."""
    findings: list[str] = []
    cleaned = text

    # Attempt optional official Microsoft Presidio analyzer if installed & initialized cleanly
    try:
        analyzer_mod = importlib.import_module("presidio_analyzer")
        anon_mod = importlib.import_module("presidio_anonymizer")
        analyzer = analyzer_mod.AnalyzerEngine()
        results = analyzer.analyze(text=cleaned, language="en")
        if results:
            findings.extend(sorted({str(r.entity_type) for r in results}))
            anonymizer = anon_mod.AnonymizerEngine()
            cleaned = anonymizer.anonymize(text=cleaned, analyzer_results=results).text
    except Exception as exc:
        # Presidio / spaCy model optional; deterministic patterns below always execute
        _LOGGER.debug("Presidio analyzer skipped; using regex PII fallback: %s", type(exc).__name__)

    if _SECRET_TOKEN_RE.search(cleaned):
        findings.append("API_SECRET")
        cleaned = _SECRET_TOKEN_RE.sub("<REDACTED_SECRET>", cleaned)
    if _EMAIL_RE.search(cleaned):
        findings.append("EMAIL")
        cleaned = _EMAIL_RE.sub("<REDACTED_EMAIL>", cleaned)
    if _PHONE_RE.search(cleaned):
        findings.append("PHONE_NUMBER")
        cleaned = _PHONE_RE.sub("<REDACTED_PHONE>", cleaned)

    return cleaned, sorted(set(findings))


def _format_numeric_variants(value: float) -> list[str]:
    variants = [f"{value:g}", str(value)]
    if float(value).is_integer():
        variants.append(str(int(value)))
    return list(dict.fromkeys(variants))


def verify_extracted_candidate(
    candidate: ExtractedEvidenceCandidate,
    *,
    paper_id: str,
    run_id: str,
    chunk_map: dict[str, DocumentChunkDocument],
) -> EvidenceRecordDocument:
    """Deterministically verify source numeric/quote fidelity and flag missing conditions."""
    chunk = chunk_map.get(candidate.chunk_id)
    flags: list[str] = []
    disclosed: list[str] = []
    missing: list[str] = []

    if chunk is None:
        source_text = ""
        page_num = 1
        artifact_id = "unknown"
        bbox: list[float] | None = None
        char_span = [0, 0]
        raw_cell_text: str | None = None
        flags.append("chunk_not_found")
    else:
        source_text = chunk.text
        page_num = chunk.page_number
        artifact_id = chunk.artifact_id
        bbox = (
            chunk.table_data.cell_coords.get(candidate.cell_id)
            if chunk.table_data and candidate.cell_id
            else chunk.bbox
        ) or chunk.bbox
        raw_cell_text = candidate.verbatim_quote

        quote_norm = " ".join(candidate.verbatim_quote.split())
        source_norm = " ".join(source_text.split())
        start_idx = source_norm.find(quote_norm)
        char_span = [start_idx, start_idx + len(quote_norm)] if start_idx >= 0 else [0, 0]

    value_found = any(
        variant in source_text for variant in _format_numeric_variants(candidate.numeric_value)
    )
    quote_found = bool(
        chunk is not None
        and " ".join(candidate.verbatim_quote.split()) in " ".join(source_text.split())
    )

    if not value_found:
        flags.append("value_ungrounded_in_source")
    if not quote_found:
        flags.append("quote_ungrounded_in_source")

    cond = candidate.conditions
    disclosed.append("model_name")

    checks: list[tuple[str, bool, str]] = [
        ("precision", cond.precision != "unspecified", "precision_undisclosed"),
        ("hardware_sku", bool(cond.hardware_sku), "hardware_undisclosed"),
        ("isl", cond.isl is not None and cond.osl is not None, "isl_osl_undisclosed"),
        (
            "batch_policy",
            cond.batch_size is not None or cond.batch_policy != "unspecified",
            "batch_policy_undisclosed",
        ),
        ("kv_cache_precision", bool(cond.kv_cache_precision), "kv_cache_precision_undisclosed"),
        ("warmup_iters", cond.warmup_iters is not None, "warmup_iters_undisclosed"),
    ]
    for field_name, is_present, missing_flag in checks:
        if is_present:
            disclosed.append(field_name)
        else:
            missing.append(field_name)
            flags.append(missing_flag)

    status = "schema_checked" if (value_found and quote_found and not missing) else "flagged"

    return EvidenceRecordDocument(
        paper_id=paper_id,
        extraction_run_id=run_id,
        claim=ClaimAnchor(
            verbatim_quote=candidate.verbatim_quote,
            chunk_id=candidate.chunk_id,
            char_span=char_span,
            claim_category=candidate.claim_category,
        ),
        measurement=ReportedMeasurement(
            metric_name=candidate.metric_name,
            numeric_value=candidate.numeric_value,
            unit=candidate.unit,
            aggregation=candidate.aggregation,
            speedup_multiplier=candidate.speedup_multiplier,
            baseline_description=candidate.baseline_description,
        ),
        conditions=cond,
        source_evidence=SourceCoordinate(
            artifact_id=artifact_id,
            chunk_id=candidate.chunk_id,
            page_number=page_num,
            location_label=candidate.location_label,
            cell_id=candidate.cell_id,
            bbox=bbox,
            raw_cell_text=raw_cell_text,
        ),
        review_history=ReviewHistory(
            status=status,
            disclosed_fields=disclosed,
            missing_fields=missing,
            grounding_checks=GroundingChecks(
                value_found_in_source=value_found,
                quote_found_in_source=quote_found,
            ),
            completeness_flags=flags,
            extraction_run_id=run_id,
        ),
    )
