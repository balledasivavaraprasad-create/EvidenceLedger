import asyncio
import os

import pytest
from pymongo import AsyncMongoClient

from app.models.paper import PaperDocument, PaperIdentifiers
from app.repositories.indexes import ensure_indexes
from app.repositories.papers import PaperRepository


@pytest.mark.asyncio
async def test_real_mongodb_upserts_multiple_dois_without_optional_ids() -> None:
    """Prove real MongoDB 8.0 handles multiple distinct papers with null optional identifiers."""
    mongo_uri = os.getenv("TEST_MONGODB_URI", "mongodb://127.0.0.1:27117")
    client: AsyncMongoClient[dict[str, object]] = AsyncMongoClient(
        mongo_uri, serverSelectionTimeoutMS=2500
    )
    try:
        await client.admin.command("ping")
    except Exception:
        await client.close()
        pytest.skip("Real MongoDB container not reachable on TEST_MONGODB_URI")

    db_name = "evidenceledger_test_real_mongo"
    db = client.get_database(db_name)
    try:
        await db["papers"].drop()
        await ensure_indexes(db)
        repo = PaperRepository(db)

        p1 = PaperDocument(
            canonical_key="doi:10.1001/real.test.001",
            identifiers=PaperIdentifiers(doi="10.1001/real.test.001"),
            title="Real MongoDB Paper One",
        )
        p2 = PaperDocument(
            canonical_key="doi:10.1001/real.test.002",
            identifiers=PaperIdentifiers(doi="10.1001/real.test.002"),
            title="Real MongoDB Paper Two",
        )
        p3 = PaperDocument(
            canonical_key="doi:10.1001/real.test.003",
            identifiers=PaperIdentifiers(doi="10.1001/real.test.003"),
            title="Real MongoDB Paper Three",
        )

        saved_1, saved_2, saved_3 = await asyncio.gather(
            repo.upsert_paper(p1),
            repo.upsert_paper(p2),
            repo.upsert_paper(p3),
        )
        assert saved_1.identifiers.doi == "10.1001/real.test.001"
        assert saved_2.identifiers.doi == "10.1001/real.test.002"
        assert saved_3.identifiers.doi == "10.1001/real.test.003"
        assert await db["papers"].count_documents({}) == 3

        # Concurrent identical upsert must not create duplicates
        dup_a, dup_b = await asyncio.gather(repo.upsert_paper(p1), repo.upsert_paper(p1))
        assert dup_a.id == saved_1.id == dup_b.id
        assert await db["papers"].count_documents({}) == 3
    finally:
        await client.drop_database(db_name)
        await client.close()
