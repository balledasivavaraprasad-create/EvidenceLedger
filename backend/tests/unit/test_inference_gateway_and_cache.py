import asyncio
import secrets
from typing import Any

import pytest
from pydantic import BaseModel

from app.inference.cache import VersionedResearchCache
from app.inference.gateway import InferenceGateway, InferenceRequest


class _DummyOut(BaseModel):
    answer: str


@pytest.mark.asyncio
async def test_inference_gateway_fallback_circuit_breaker_and_secret_redaction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    gw = InferenceGateway(api_key=None, default_model="gemini-3.5-flash-lite")

    calls: list[tuple[str, str]] = []
    fake_secret = ("AI" + "za") + secrets.token_urlsafe(24).replace("-", "A").replace("_", "B")[:28]

    class _FakeModels:
        async def generate_content(
            self, *, model: str, contents: str, config: Any
        ) -> Any:
            del config
            calls.append((model, contents))
            if model == "gemini-3.5-flash-lite":
                raise RuntimeError("503 Service Unavailable")
            return type(
                "Resp",
                (),
                {
                    "text": '{"answer": "ok"}',
                    "usage_metadata": type(
                        "Usage",
                        (),
                        {
                            "prompt_token_count": 120,
                            "candidates_token_count": 30,
                            "cached_content_token_count": 0,
                        },
                    )(),
                },
            )()

    fake_client = type("Client", (), {"aio": type("Aio", (), {"models": _FakeModels()})()})()
    monkeypatch.setattr(gw, "_client", fake_client)

    parsed, resp = await gw.generate_structured(
        InferenceRequest(
            task_type="scientific_synthesis",
            prompt=f"Analyze with key {fake_secret}",
        ),
        response_schema=_DummyOut,
    )
    assert parsed.answer == "ok"
    assert resp.model_used == "gemini-3.1-flash-lite"
    assert resp.fallback_used is True
    assert resp.attempts == 2
    assert resp.prompt_tokens == 120
    assert resp.output_tokens == 30
    assert resp.measured is True
    # Raw secret must NEVER reach the Gemini client
    assert all(fake_secret not in prompt_sent for _, prompt_sent in calls)


@pytest.mark.asyncio
async def test_versioned_cache_owner_isolation_stampede_and_invalidation() -> None:
    cache = VersionedResearchCache(max_size=2, default_ttl_sec=60.0)
    k_pub = cache.make_key(layer="retrieval", owner_scope="public-corpus", parts=["q1"])

    compute_calls = 0

    async def _slow_compute() -> list[str]:
        nonlocal compute_calls
        compute_calls += 1
        await asyncio.sleep(0.05)
        return ["passage-1"]

    # Stampede protection: 5 concurrent callers share 1 computation
    results = await asyncio.gather(
        *(
            cache.get_or_compute(
                key=k_pub,
                owner_scope="public-corpus",
                paper_ids={"paper-1"},
                compute=_slow_compute,
            )
            for _ in range(5)
        )
    )
    assert compute_calls == 1
    assert all(val == ["passage-1"] for val, _ in results)

    # Cross-user isolation: different owner_scope cannot read another scope's key
    assert cache.get(k_pub, owner_scope="user-other") is None

    # Retraction invalidation removes cached entries referencing paper-1
    removed = cache.invalidate_paper("paper-1")
    assert removed == 1
    assert cache.get(k_pub, owner_scope="public-corpus") is None

    # Bounded LRU eviction
    k1 = cache.make_key(layer="r", owner_scope="s", parts=["1"])
    k2 = cache.make_key(layer="r", owner_scope="s", parts=["2"])
    k3 = cache.make_key(layer="r", owner_scope="s", parts=["3"])
    cache.set(k1, 1, owner_scope="s")
    cache.set(k2, 2, owner_scope="s")
    cache.set(k3, 3, owner_scope="s")
    assert cache.stats.evictions == 1
    assert cache.get(k1, owner_scope="s") is None
