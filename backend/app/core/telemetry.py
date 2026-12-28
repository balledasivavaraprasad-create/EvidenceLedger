from collections.abc import Generator
from contextlib import contextmanager
from typing import Any

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider


class TelemetryManager:
    """Shared OpenTelemetry + Langfuse v5 tracing manager without global overwrites."""

    def __init__(
        self,
        *,
        enabled: bool = False,
        public_key: str | None = None,
        secret_key: str | None = None,
        base_url: str = "https://cloud.langfuse.com",
    ) -> None:
        self._langfuse: Any = None
        provider = trace.get_tracer_provider()
        if isinstance(provider, TracerProvider):
            self._provider = provider
        else:
            self._provider = TracerProvider()
            trace.set_tracer_provider(self._provider)
        self._tracer = self._provider.get_tracer("evidenceledger.backend")

        if enabled and public_key and secret_key:
            from langfuse import Langfuse
            from langfuse.span_filter import is_default_export_span

            self._langfuse = Langfuse(
                public_key=public_key,
                secret_key=secret_key,
                base_url=base_url,
                tracer_provider=self._provider,
                tracing_enabled=True,
                # SDK v5 filters custom OTel scopes by default. Keep its LLM defaults
                # and explicitly retain our research/ingestion parent spans.
                should_export_span=lambda span: (
                    is_default_export_span(span)
                    or (
                        span.instrumentation_scope is not None
                        and span.instrumentation_scope.name == "evidenceledger.backend"
                    )
                ),
            )

    @contextmanager
    def span(self, name: str, attributes: dict[str, str] | None = None) -> Generator[str]:
        """Open a structured OTel span and yield its hex trace ID."""
        with self._tracer.start_as_current_span(name, attributes=attributes or {}) as current:
            ctx = current.get_span_context()
            trace_id = f"{ctx.trace_id:032x}" if ctx.trace_id else ""
            yield trace_id

    def shutdown(self) -> None:
        """Flush buffered telemetry spans cleanly on FastAPI shutdown."""
        if self._langfuse is not None:
            self._langfuse.flush()
            self._langfuse.shutdown()
