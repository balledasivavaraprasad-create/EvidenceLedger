import asyncio
from typing import Any

import pytest
from pydantic import ValidationError

from app.research.tools import (
    GenericToolOutput,
    RegisteredTool,
    ResearchToolRegistry,
    SearchLiteratureInput,
    ToolMetadata,
)


@pytest.mark.asyncio
async def test_tool_registry_enforces_security_rail_schema_budget_and_timeout() -> None:
    registry = ResearchToolRegistry()

    async def _search_handler(args: Any) -> GenericToolOutput:
        return GenericToolOutput(items_returned=args.limit, payload=["p1"])

    async def _slow_handler(_args: Any) -> GenericToolOutput:
        await asyncio.sleep(2.0)
        return GenericToolOutput(items_returned=0)

    registry.register(
        RegisteredTool(
            metadata=ToolMetadata(
                tool_id="search_literature",
                purpose="Federated scientific literature discovery",
                required_permissions=["authenticated_researcher"],
                side_effect="read_only",
                timeout_sec=5.0,
                max_retries=0,
                budget_category="provider",
                security_requirements=["presidio_sanitized_query"],
            ),
            input_schema=SearchLiteratureInput,
            output_schema=GenericToolOutput,
            handler=_search_handler,
        )
    )
    registry.register(
        RegisteredTool(
            metadata=ToolMetadata(
                tool_id="retrieve_passages",
                purpose="Slow test timeout",
                timeout_sec=1.0,
                max_retries=0,
            ),
            input_schema=SearchLiteratureInput,
            output_schema=GenericToolOutput,
            handler=_slow_handler,
        )
    )

    # 1. Disallowed shell tool -> blocked by NeMo execution rail
    res_blk, rec_blk = await registry.invoke("execute_shell", {"cmd": "ls"})
    assert res_blk is None
    assert rec_blk.status == "blocked"

    # 2. Invalid args -> Pydantic ValidationError
    with pytest.raises(ValidationError):
        await registry.invoke("search_literature", {"query": "x", "limit": 999})

    # 3. Exhausted budget -> skipped
    res_skip, rec_skip = await registry.invoke(
        "search_literature", {"query": "speculative decoding", "limit": 5}, budget_remaining=0
    )
    assert res_skip is None
    assert rec_skip.status == "skipped"
    assert rec_skip.error_code == "TOOL_BUDGET_EXHAUSTED"

    # 4. Valid call -> success + MCP descriptors exported
    res_ok, rec_ok = await registry.invoke(
        "search_literature", {"query": "speculative decoding", "limit": 5}, budget_remaining=2
    )
    assert res_ok is not None
    assert rec_ok.status == "success"
    assert rec_ok.items_returned == 5
    descriptors = registry.export_mcp_descriptors()
    assert any(d["name"] == "search_literature" for d in descriptors)

    # 5. Timeout -> bounded timeout record
    res_to, rec_to = await registry.invoke(
        "retrieve_passages", {"query": "speculative decoding", "limit": 5}
    )
    assert res_to is None
    assert rec_to.status == "timeout"
