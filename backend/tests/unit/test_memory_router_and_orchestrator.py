from typing import Any, cast

import pytest

from app.core.config import Settings
from app.memory.orchestrator import MemoryOrchestrator, MemoryPolicyError
from app.memory.provider import MemorySearchHit
from app.memory.router import MemoryRouter
from app.models.memory import MemoryCreateRequest, MemorySettingsUpdateRequest
from app.repositories.memory import MemoryRepository
from tests.unit.test_memory_provider_and_repo import _FakeDB


class _StubMem0Provider:
    def __init__(self, *, fail_search: bool = False) -> None:
        self.fail_search = fail_search
        self.items: dict[str, dict[str, Any]] = {}
        self.deleted_ids: list[str] = []
        self.cleared_users: list[str] = []
        self._seq = 0

    @property
    def name(self) -> str:
        return "mem0"

    @property
    def is_enabled(self) -> bool:
        return True

    async def add_memory(
        self,
        *,
        user_id: str,
        content: str,
        memory_id: str,
        category: str,
        metadata: dict[str, Any] | None = None,
    ) -> str | None:
        self._seq += 1
        mid = f"mem0-{self._seq}"
        self.items[mid] = {
            "id": mid,
            "user_id": user_id,
            "memory_id": memory_id,
            "content": content,
            "category": category,
            "metadata": metadata or {},
        }
        return mid

    async def search_memories(
        self,
        *,
        user_id: str,
        query: str,
        limit: int = 5,
        categories: list[str] | None = None,
    ) -> list[MemorySearchHit]:
        if self.fail_search:
            return []
        hits: list[MemorySearchHit] = []
        for mid, item in self.items.items():
            if item["user_id"] != user_id:
                continue
            if categories and item["category"] not in categories:
                continue
            hits.append(
                MemorySearchHit(
                    memory_id=item["memory_id"],
                    mem0_id=mid,
                    content=item["content"],
                    category=item["category"],
                    score=0.92,
                )
            )
        return hits[:limit]

    async def update_memory(self, *, mem0_id: str, content: str) -> bool:
        if mem0_id in self.items:
            self.items[mem0_id]["content"] = content
            return True
        return False

    async def delete_memory(self, *, mem0_id: str) -> bool:
        self.deleted_ids.append(mem0_id)
        return self.items.pop(mem0_id, None) is not None

    async def delete_all_user_memories(self, *, user_id: str) -> bool:
        self.cleared_users.append(user_id)
        for mid in [k for k, v in self.items.items() if v["user_id"] == user_id]:
            self.items.pop(mid, None)
        return True

    async def warmup(self) -> bool:
        return True


def test_memory_router_labelled_evaluation_dataset() -> None:
    router = MemoryRouter()
    dataset = [
        # (query, has_project_context, exp_read, exp_continuity, exp_write, exp_category)
        ("What is PagedAttention?", False, False, False, False, None),
        ("Compare FP8 vs INT4 quantization on H100", False, False, False, False, None),
        ("Explain speculative decoding acceptance rate", False, False, False, False, None),
        ("I am testing FP8 on H100 today", False, False, False, False, None),
        ("Continue my previous research on speculative decoding", False, True, True, False, None),
        ("Resume the prior study on KV-cache compression", False, True, True, False, None),
        ("What did I find earlier about Medusa?", False, True, True, False, None),
        ("Compare with my previous run on Llama-3 8B", False, True, True, False, None),
        ("Show throughput using my preferred metric", False, True, False, False, None),
        ("What is PagedAttention?", True, True, False, False, None),
        (
            "Remember that I prefer TPOT p50 on H100",
            False,
            False,
            False,
            True,
            "personal_preferences",
        ),
        (
            "Save preference: concise markdown tables",
            False,
            False,
            False,
            True,
            "personal_preferences",
        ),
        (
            "Save note: check FlashAttention-3 FP8 numbers",
            False,
            False,
            False,
            True,
            "saved_notes",
        ),
    ]
    correct = 0
    for query, has_proj, exp_read, exp_cont, exp_write, exp_cat in dataset:
        dec = router.route(query, has_project_context=has_proj)
        assert dec.should_read == exp_read, f"Failed should_read for {query}"
        assert dec.continuity_requested == exp_cont, f"Failed continuity for {query}"
        assert dec.explicit_write_intent == exp_write, f"Failed write_intent for {query}"
        assert dec.extracted_write_category == exp_cat, f"Failed write_category for {query}"
        correct += 1
    assert correct == len(dataset)


@pytest.mark.asyncio
async def test_memory_orchestrator_consent_supersession_and_fast_skip() -> None:
    db = _FakeDB()
    repo = MemoryRepository(cast(Any, db))
    provider = _StubMem0Provider()
    settings = Settings(enable_memory=True, enable_mem0=True)
    orch = MemoryOrchestrator(repo=repo, settings=settings, provider=provider)

    # Consent required
    with pytest.raises(MemoryPolicyError) as exc:
        await orch.save_explicit_memory(
            owner_user_id="user-1",
            request=MemoryCreateRequest(
                category="personal_preferences",
                content="Prefer TPOT p50",
                confirm_consent=False,
            ),
        )
    assert exc.value.reason_code == "consent_required"

    # Explicit save + supersession
    m1 = await orch.save_explicit_memory(
        owner_user_id="user-1",
        request=MemoryCreateRequest(
            category="personal_preferences",
            content="Prefer TTFT p95",
            confirm_consent=True,
        ),
    )
    assert m1.key == "preferred_metric"
    assert m1.mem0_id == "mem0-1"

    m2 = await orch.save_explicit_memory(
        owner_user_id="user-1",
        request=MemoryCreateRequest(
            category="personal_preferences",
            content="Prefer TPOT p50",
            confirm_consent=True,
        ),
    )
    assert m2.mem0_id == "mem0-2"
    assert "mem0-1" in provider.deleted_ids

    # Fast no-memory path for standalone factual query
    skipped = await orch.retrieve_for_query(
        owner_user_id="user-1", query="What is PagedAttention?"
    )
    assert skipped.items == []
    assert skipped.provider_used == "skipped_by_router"

    # Continuity / preference path retrieves active non-superseded item
    recalled = await orch.retrieve_for_query(
        owner_user_id="user-1", query="Show throughput using my preferred metric"
    )
    assert recalled.provider_used == "mem0"
    assert [i.memory_id for i in recalled.items] == [m2.memory_id]

    # Disabling user memory stops retrieval immediately
    await orch.update_settings(
        "user-1", MemorySettingsUpdateRequest(memory_enabled=False)
    )
    disabled = await orch.retrieve_for_query(
        owner_user_id="user-1", query="Continue my previous research on FlashAttention"
    )
    assert disabled.items == []
    assert disabled.provider_used == "disabled_by_user"
