import inspect

from pymongo import ASCENDING, DESCENDING, IndexModel

from app.core.db import MongoDatabaseType


async def _migrate_legacy_paper_indexes_and_nulls(db: MongoDatabaseType) -> None:
    """Safely migrate sparse identifier indexes to partialFilterExpression & unset null fields."""
    papers_col = db["papers"]
    for field in ("doi", "arxiv_id", "openalex_id", "pmid", "pmcid", "semantic_scholar_id"):
        key = f"identifiers.{field}"
        if hasattr(papers_col, "update_many"):
            res = papers_col.update_many({key: None}, {"$unset": {key: ""}})
            if inspect.isawaitable(res):
                await res

    if hasattr(papers_col, "index_information") and hasattr(papers_col, "drop_index"):
        info_call = papers_col.index_information()
        info = await info_call if inspect.isawaitable(info_call) else info_call
        if not isinstance(info, dict):
            return
        for field in ("doi", "arxiv_id", "openalex_id", "pmid", "pmcid", "semantic_scholar_id"):
            idx_name = f"identifiers.{field}_1"
            existing = info.get(idx_name)
            if isinstance(existing, dict) and "partialFilterExpression" not in existing:
                drop_call = papers_col.drop_index(idx_name)
                if inspect.isawaitable(drop_call):
                    await drop_call


async def ensure_indexes(db: MongoDatabaseType) -> None:
    """Create deterministic unique, partial, and compound indexes across all collections."""
    await _migrate_legacy_paper_indexes_and_nulls(db)
    await db["papers"].create_indexes(
        [
            IndexModel([("canonical_key", ASCENDING)], unique=True),
            IndexModel(
                [("identifiers.doi", ASCENDING)],
                unique=True,
                partialFilterExpression={"identifiers.doi": {"$type": "string"}},
            ),
            IndexModel(
                [("identifiers.arxiv_id", ASCENDING)],
                unique=True,
                partialFilterExpression={"identifiers.arxiv_id": {"$type": "string"}},
            ),
            IndexModel(
                [("identifiers.openalex_id", ASCENDING)],
                unique=True,
                partialFilterExpression={"identifiers.openalex_id": {"$type": "string"}},
            ),
            IndexModel(
                [("identifiers.pmid", ASCENDING)],
                unique=True,
                partialFilterExpression={"identifiers.pmid": {"$type": "string"}},
            ),
            IndexModel(
                [("identifiers.pmcid", ASCENDING)],
                unique=True,
                partialFilterExpression={"identifiers.pmcid": {"$type": "string"}},
            ),
            IndexModel(
                [("identifiers.semantic_scholar_id", ASCENDING)],
                unique=True,
                partialFilterExpression={"identifiers.semantic_scholar_id": {"$type": "string"}},
            ),
            IndexModel([("retraction.is_retracted", ASCENDING), ("year", DESCENDING)]),
        ]
    )

    await db["source_artifacts"].create_indexes(
        [
            IndexModel([("paper_id", ASCENDING), ("sha256", ASCENDING)], unique=True),
            IndexModel([("paper_id", ASCENDING), ("acquired_at", DESCENDING)]),
        ]
    )

    await db["document_chunks"].create_indexes(
        [
            IndexModel(
                [("artifact_id", ASCENDING), ("page_number", ASCENDING), ("chunk_index", ASCENDING)]
            ),
            IndexModel([("paper_id", ASCENDING), ("kind", ASCENDING)]),
        ]
    )

    await db["evidence_records"].create_indexes(
        [
            IndexModel([("paper_id", ASCENDING), ("review_history.status", ASCENDING)]),
            IndexModel([("paper_id", ASCENDING), ("conditions.precision", ASCENDING)]),
            IndexModel([("extraction_run_id", ASCENDING)]),
            IndexModel([("conditions.model_name", ASCENDING), ("conditions.precision", ASCENDING)]),
            IndexModel([("measurement.metric_name", ASCENDING)]),
        ]
    )

    await db["extraction_runs"].create_indexes(
        [
            IndexModel([("paper_id", ASCENDING), ("created_at", DESCENDING)]),
        ]
    )

    await db["users"].create_indexes(
        [
            IndexModel([("email", ASCENDING)], unique=True),
            IndexModel([("username", ASCENDING)], unique=True, sparse=True),
            IndexModel([("google_sub", ASCENDING)], unique=True, sparse=True),
        ]
    )

    await db["auth_sessions"].create_indexes(
        [
            IndexModel([("token_hash", ASCENDING)], unique=True),
            IndexModel([("user_id", ASCENDING)]),
            IndexModel([("expires_at", ASCENDING)], expireAfterSeconds=0),
        ]
    )

    await db["auth_action_tokens"].create_indexes(
        [
            IndexModel([("token_hash", ASCENDING)], unique=True),
            IndexModel([("expires_at", ASCENDING)], expireAfterSeconds=0),
        ]
    )

    await db["watchlists"].create_indexes(
        [
            IndexModel([("owner_user_id", ASCENDING), ("created_at", DESCENDING)]),
        ]
    )

    await db["watchlist_events"].create_indexes(
        [
            IndexModel([("watchlist_id", ASCENDING), ("dedupe_key", ASCENDING)], unique=True),
            IndexModel([("owner_user_id", ASCENDING), ("created_at", DESCENDING)]),
        ]
    )

    await db["projects"].create_indexes(
        [
            IndexModel([("owner_user_id", ASCENDING), ("updated_at", DESCENDING)]),
        ]
    )

    await db["research_runs"].create_indexes(
        [
            IndexModel([("owner_user_id", ASCENDING), ("created_at", DESCENDING)]),
            IndexModel([("status", ASCENDING), ("lease_expires_at", ASCENDING)]),
        ]
    )

    await db["paper_sources"].create_indexes(
        [
            IndexModel([("paper_id", ASCENDING), ("provider", ASCENDING)], unique=True),
            IndexModel([("doi", ASCENDING)], sparse=True),
        ]
    )

    await db["paper_access_rights"].create_indexes(
        [
            IndexModel([("paper_id", ASCENDING)], unique=True),
            IndexModel([("access_status", ASCENDING)]),
        ]
    )

    await db["paper_fulltexts"].create_indexes(
        [
            IndexModel([("paper_id", ASCENDING), ("sha256", ASCENDING)], unique=True),
        ]
    )

    await db["research_searches"].create_indexes(
        [
            IndexModel([("cache_key", ASCENDING)]),
            IndexModel([("owner_user_id", ASCENDING), ("created_at", DESCENDING)]),
            IndexModel([("expires_at", ASCENDING)], expireAfterSeconds=0),
        ]
    )

    await db["literature_ingestion_jobs"].create_indexes(
        [
            IndexModel([("idempotency_key", ASCENDING)], unique=True),
            IndexModel([("paper_id", ASCENDING), ("created_at", DESCENDING)]),
        ]
    )

    await db["provider_health"].create_indexes(
        [
            IndexModel([("provider", ASCENDING)], unique=True),
        ]
    )

    await db["research_checkpoints"].create_indexes(
        [
            IndexModel([("run_id", ASCENDING), ("checkpoint_version", DESCENDING)]),
        ]
    )

    await db["memories"].create_indexes(
        [
            IndexModel([("memory_id", ASCENDING)], unique=True),
            IndexModel(
                [("owner_user_id", ASCENDING), ("status", ASCENDING), ("updated_at", DESCENDING)]
            ),
            IndexModel(
                [
                    ("owner_user_id", ASCENDING),
                    ("category", ASCENDING),
                    ("key", ASCENDING),
                    ("status", ASCENDING),
                ]
            ),
            IndexModel([("expires_at", ASCENDING)], expireAfterSeconds=0),
        ]
    )

    await db["memory_settings"].create_indexes(
        [
            IndexModel([("owner_user_id", ASCENDING)], unique=True),
        ]
    )
