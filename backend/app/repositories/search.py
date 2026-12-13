import re
from typing import Any

from pymongo import DESCENDING

from app.core.db import MongoDatabaseType
from app.models.evidence import EvidenceRecordDocument
from app.models.paper import PaperDocument


def _tokenize_safe_terms(query: str | None) -> list[str]:
    if not query:
        return []
    tokens = [tok.strip() for tok in query.split() if tok.strip()]
    return tokens[:8]


def build_paper_search_filter(
    *,
    query: str | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
    include_retracted: bool = False,
) -> dict[str, Any]:
    """Build parameterized, ReDoS-safe MongoDB filter for scholarly paper search."""
    filt: dict[str, Any] = {}
    if not include_retracted:
        filt["retraction.is_retracted"] = False

    if year_from is not None or year_to is not None:
        year_range: dict[str, int] = {}
        if year_from is not None:
            year_range["$gte"] = year_from
        if year_to is not None:
            year_range["$lte"] = year_to
        filt["year"] = year_range

    tokens = _tokenize_safe_terms(query)
    if tokens:
        and_clauses: list[dict[str, Any]] = []
        for token in tokens:
            escaped = re.escape(token)
            and_clauses.append(
                {
                    "$or": [
                        {"title": {"$regex": escaped, "$options": "i"}},
                        {"abstract": {"$regex": escaped, "$options": "i"}},
                        {"venue": {"$regex": escaped, "$options": "i"}},
                    ]
                }
            )
        filt["$and"] = and_clauses
    return filt


def build_evidence_search_filter(
    *,
    query: str | None = None,
    model_name: str | None = None,
    precision: str | None = None,
    hardware_sku: str | None = None,
    metric_name: str | None = None,
    claim_category: str | None = None,
    review_status: str | None = None,
    batch_policy: str | None = None,
) -> dict[str, Any]:
    """Build parameterized condition-faceted filter for `evidence_records`."""
    filt: dict[str, Any] = {}
    if precision:
        filt["conditions.precision"] = precision
    if claim_category:
        filt["claim.claim_category"] = claim_category
    if review_status:
        filt["review_history.status"] = review_status
    if batch_policy:
        filt["conditions.batch_policy"] = batch_policy
    if model_name:
        filt["conditions.model_name"] = {
            "$regex": re.escape(model_name.strip()),
            "$options": "i",
        }
    if hardware_sku:
        filt["conditions.hardware_sku"] = {
            "$regex": re.escape(hardware_sku.strip()),
            "$options": "i",
        }
    if metric_name:
        filt["measurement.metric_name"] = {
            "$regex": re.escape(metric_name.strip()),
            "$options": "i",
        }

    tokens = _tokenize_safe_terms(query)
    if tokens:
        and_clauses: list[dict[str, Any]] = []
        for token in tokens:
            escaped = re.escape(token)
            and_clauses.append(
                {
                    "$or": [
                        {"claim.verbatim_quote": {"$regex": escaped, "$options": "i"}},
                        {"measurement.metric_name": {"$regex": escaped, "$options": "i"}},
                        {"conditions.model_name": {"$regex": escaped, "$options": "i"}},
                        {"conditions.serving_engine": {"$regex": escaped, "$options": "i"}},
                    ]
                }
            )
        filt["$and"] = and_clauses
    return filt


class SearchRepository:
    """Faceted paper and condition-anchored evidence query repository."""

    def __init__(self, db: MongoDatabaseType) -> None:
        self._papers = db["papers"]
        self._evidence = db["evidence_records"]

    async def search_papers(
        self,
        *,
        query: str | None = None,
        year_from: int | None = None,
        year_to: int | None = None,
        include_retracted: bool = False,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[PaperDocument], int]:
        """Search papers safely with retraction filtering and pagination."""
        filt = build_paper_search_filter(
            query=query,
            year_from=year_from,
            year_to=year_to,
            include_retracted=include_retracted,
        )
        total = await self._papers.count_documents(filt)
        cursor = (
            self._papers.find(filt)
            .sort([("year", DESCENDING), ("updated_at", DESCENDING)])
            .skip(offset)
            .limit(limit)
        )
        rows = await cursor.to_list(length=limit)
        return [PaperDocument.from_mongo(row) for row in rows], int(total)

    async def search_evidence(
        self,
        *,
        query: str | None = None,
        model_name: str | None = None,
        precision: str | None = None,
        hardware_sku: str | None = None,
        metric_name: str | None = None,
        claim_category: str | None = None,
        review_status: str | None = None,
        batch_policy: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[EvidenceRecordDocument], int]:
        """Search extracted evidence records across experimental condition facets."""
        filt = build_evidence_search_filter(
            query=query,
            model_name=model_name,
            precision=precision,
            hardware_sku=hardware_sku,
            metric_name=metric_name,
            claim_category=claim_category,
            review_status=review_status,
            batch_policy=batch_policy,
        )
        total = await self._evidence.count_documents(filt)
        cursor = (
            self._evidence.find(filt)
            .sort([("review_history.updated_at", DESCENDING)])
            .skip(offset)
            .limit(limit)
        )
        rows = await cursor.to_list(length=limit)
        return [EvidenceRecordDocument.from_mongo(row) for row in rows], int(total)
