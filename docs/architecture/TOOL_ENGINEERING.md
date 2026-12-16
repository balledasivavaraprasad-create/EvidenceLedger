# EvidenceLedger Phase 3 — Typed Tool Governance

## `ResearchToolRegistry` (`app/research/tools.py`)
- **Metadata & Contracts**: Every `RegisteredTool` declares `tool_id`, `purpose`, `input_schema`, `output_schema`, `required_permissions`, `side_effect` (`read_only` | `idempotent_write`), `timeout_sec`, `max_retries`, `budget_category`, and `security_requirements`.
- **Security Enforcement**: `ResearchToolRegistry.invoke()` calls `guardrails.evaluate_tool_execution(tool_name=tool_id)` on every invocation. Unregistered or non-allowlisted tools (e.g., `execute_shell`) return `status="blocked"`.
- **Budget, Timeout & Retry**:
  - Validates input against Pydantic `input_schema` before execution.
  - Enforces `budget_remaining > 0` (`status="skipped"`, `TOOL_BUDGET_EXHAUSTED`).
  - Wraps execution in `asyncio.timeout(timeout_sec)` with bounded retries and records a `ToolExecutionRecord`.
- **In-Process & MCP Readiness**: Latency-sensitive internal tools remain in-process while `export_mcp_descriptors()` exposes MCP-compatible JSON schemas (`name`, `description`, `inputSchema`, `annotations`) for future interoperability.
