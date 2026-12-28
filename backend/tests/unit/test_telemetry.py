from types import SimpleNamespace
from unittest.mock import patch

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from app.core.telemetry import TelemetryManager


def test_custom_research_scope_is_exported_without_exporting_unrelated_spans():
    with (
        patch("langfuse.Langfuse") as client,
        patch("langfuse.span_filter.is_default_export_span", return_value=False),
        patch("app.core.telemetry.trace.get_tracer_provider", return_value=TracerProvider()),
    ):
        TelemetryManager(enabled=True, public_key="test-project", secret_key="test-secret")  # noqa: S106
        export = client.call_args.kwargs["should_export_span"]
        assert export(
            SimpleNamespace(instrumentation_scope=SimpleNamespace(name="evidenceledger.backend"))
        )
        assert not export(SimpleNamespace(instrumentation_scope=SimpleNamespace(name="httpx")))
        assert not export(SimpleNamespace(instrumentation_scope=None))


def test_research_child_spans_keep_parent_and_trace_identity():
    provider = TracerProvider()
    exporter = InMemorySpanExporter()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    with patch("app.core.telemetry.trace.get_tracer_provider", return_value=provider):
        telemetry = TelemetryManager()
        with telemetry.span("research_run") as trace_id:
            with telemetry.span("retrieval") as child_trace_id:
                assert child_trace_id == trace_id
    child, parent = exporter.get_finished_spans()
    assert child.parent is not None
    assert child.parent.span_id == parent.context.span_id
    provider.shutdown()
