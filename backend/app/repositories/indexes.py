from pymongo import ASCENDING, DESCENDING, IndexModel

from app.core.db import MongoDatabaseType


async def ensure_indexes(db: MongoDatabaseType) -> None:
    """Create deterministic unique, sparse, and compound indexes across all five collections."""
    await db["papers"].create_indexes(
        [
            IndexModel([("canonical_key", ASCENDING)], unique=True),
            IndexModel([("identifiers.doi", ASCENDING)], unique=True, sparse=True),
            IndexModel([("identifiers.arxiv_id", ASCENDING)], unique=True, sparse=True),
            IndexModel([("identifiers.openalex_id", ASCENDING)], unique=True, sparse=True),
            IndexModel([("identifiers.pmid", ASCENDING)], unique=True, sparse=True),
            IndexModel([("identifiers.pmcid", ASCENDING)], unique=True, sparse=True),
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
