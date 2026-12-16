import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.models.common import StrictModel
from app.research.state import ToolExecutionRecord
from app.security.guardrails import get_guardrails_service

SideEffectClass = Literal["read_only", "idempotent_write"]


class ToolMetadata(StrictModel):
    """Typed declaration for every governed research tool."""

    tool_id: str = Field(min_length=1)
    purpose: str = Field(min_length=1)
    required_permissions: list[str] = Field(default_factory=list)
    side_effect: SideEffectClass = "read_only"
    timeout_sec: float = Field(default=20.0, ge=1.0, le=120.0)
    max_retries: int = Field(default=1, ge=0, le=3)
    budget_category: Literal["provider", "fulltext", "retrieval", "verification"] = "retrieval"
    security_requirements: list[str] = Field(default_factory=list)


class SearchLiteratureInput(StrictModel):
    query: str = Field(min_length=2, max_length=500)
    limit: int = Field(default=12, ge=1, le=50)


class HybridRetrieveInput(StrictModel):
    query: str = Field(min_length=2, max_length=1000)
    top_k: int = Field(default=16, ge=1, le=40)


class AcquireFulltextInput(StrictModel):
    paper_id: str = Field(min_length=1)
    max_downloads: int = Field(default=4, ge=1, le=15)


class GenericToolOutput(StrictModel):
    items_returned: int = 0
    untrusted_data: bool = True
    payload: Any = None


class RegisteredTool:
    """In-process governed research tool with strict schema validation and handler."""

    def __init__(
        self,
        *,
        metadata: ToolMetadata,
        input_schema: type[BaseModel],
        output_schema: type[BaseModel],
        handler: Callable[[BaseModel], Awaitable[Any]],
    ) -> None:
        self.metadata = metadata
        self.input_schema = input_schema
        self.output_schema = output_schema
        self.handler = handler


class ResearchToolRegistry:
    """Deterministic tool router enforcing schemas, security rails, timeouts, and budgets."""

    def __init__(self) -> None:
        self._tools: dict[str, RegisteredTool] = {}

    def register(self, tool: RegisteredTool) -> None:
        self._tools[tool.metadata.tool_id] = tool

    def list_metadata(self) -> list[ToolMetadata]:
        return [t.metadata for t in self._tools.values()]

    def export_mcp_descriptors(self) -> list[dict[str, Any]]:
        """Expose MCP-compatible JSON schemas for external interoperability audits."""
        return [
            {
                "name": t.metadata.tool_id,
                "description": t.metadata.purpose,
                "inputSchema": t.input_schema.model_json_schema(),
                "annotations": {
                    "readOnlyHint": t.metadata.side_effect == "read_only",
                    "securityRequirements": t.metadata.security_requirements,
                },
            }
            for t in self._tools.values()
        ]

    async def invoke(
        self,
        tool_id: str,
        raw_args: dict[str, Any],
        *,
        iteration: int = 1,
        budget_remaining: int | None = None,
    ) -> tuple[Any, ToolExecutionRecord]:
        """Validate tool, enforce NeMo execution rail, budget, timeout, and retries."""
        t0 = time.perf_counter()
        guardrails = get_guardrails_service()
        sec_dec = guardrails.evaluate_tool_execution(tool_name=tool_id)
        if sec_dec.blocked or tool_id not in self._tools:
            return None, ToolExecutionRecord(
                tool_id=tool_id,
                iteration=iteration,
                status="blocked",
                duration_ms=round((time.perf_counter() - t0) * 1000, 2),
                error_code=sec_dec.reason_code or "TOOL_NOT_REGISTERED",
            )

        if budget_remaining is not None and budget_remaining <= 0:
            return None, ToolExecutionRecord(
                tool_id=tool_id,
                iteration=iteration,
                status="skipped",
                duration_ms=round((time.perf_counter() - t0) * 1000, 2),
                error_code="TOOL_BUDGET_EXHAUSTED",
            )

        tool = self._tools[tool_id]
        validated_in = tool.input_schema.model_validate(raw_args)

        last_err = ""
        for attempt in range(tool.metadata.max_retries + 1):
            try:
                async with asyncio.timeout(tool.metadata.timeout_sec):
                    result = await tool.handler(validated_in)
                count = (
                    len(result)
                    if isinstance(result, (list, tuple, set))
                    else int(getattr(result, "items_returned", 1) or 0)
                )
                return result, ToolExecutionRecord(
                    tool_id=tool_id,
                    iteration=iteration,
                    status="success",
                    duration_ms=round((time.perf_counter() - t0) * 1000, 2),
                    items_returned=count,
                )
            except TimeoutError:
                last_err = "TOOL_TIMEOUT"
            except Exception as exc:
                last_err = type(exc).__name__
            if attempt < tool.metadata.max_retries:
                await asyncio.sleep(0.05 * (attempt + 1))

        return None, ToolExecutionRecord(
            tool_id=tool_id,
            iteration=iteration,
            status="timeout" if last_err == "TOOL_TIMEOUT" else "error",
            duration_ms=round((time.perf_counter() - t0) * 1000, 2),
            error_code=last_err,
        )
