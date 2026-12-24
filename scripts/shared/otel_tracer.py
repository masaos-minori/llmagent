#!/usr/bin/env python3
"""scripts/shared/otel_tracer.py

OpenTelemetry tracer initialisation for the agent pipeline.

Design (R10):
  build_tracer() creates a private TracerProvider instance and does NOT call
  trace.set_tracer_provider().  This prevents cross-test provider pollution and
  allows multiple independent tracer instances to coexist in the same process.

When enabled=False, a NoOp-compatible tracer is returned without importing the
OpenTelemetry SDK, so the dependency remains optional for environments that do
not install opentelemetry-sdk.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any, Protocol, cast

logger = logging.getLogger(__name__)


class NoOpTracer:
    """Minimal tracer stub for otel_enabled=False.

    Returns a NoOpSpan from start_as_current_span().
    """

    def start_as_current_span(self, name: str, **kwargs: object) -> NoOpSpan:
        """Return a no-op span without recording any telemetry."""
        return NoOpSpan()

    def __repr__(self) -> str:
        """Return string representation of this no-op tracer."""
        return "_NoOpTracer()"


class NoOpSpan:
    """No-op span that supports context manager protocol, set_attribute() and
    record_exception()."""

    def __enter__(self) -> NoOpSpan:
        """Enter the span context manager (no-op)."""
        return self

    def __exit__(self, *args: object) -> None:
        """Exit the span context manager (no-op)."""
        pass

    def set_attribute(self, _key: str, _value: object) -> None:
        """Set an attribute on this no-op span (no-op)."""
        pass

    def record_exception(self, _exc: BaseException) -> None:
        """Record an exception on this no-op span (no-op)."""
        pass


class SpanProtocol(Protocol):
    """Minimal protocol for OTel-compatible spans used by the agent pipeline."""

    def __enter__(self) -> SpanProtocol:
        """Enter the span context manager."""
        ...

    def __exit__(self, *args: object) -> None:
        """Exit the span context manager."""
        ...

    def set_attribute(self, key: str, value: object) -> None:
        """Set an attribute on the span."""
        ...

    def record_exception(self, exc: BaseException) -> None:
        """Record an exception on the span."""
        ...


class TracerProtocol(Protocol):
    """Minimal protocol for OTel-compatible tracers used by the agent pipeline."""

    def start_as_current_span(self, name: str, **kwargs: object) -> SpanProtocol:
        """Start a new span with the given name."""
        ...


class _ProcessorHost(Protocol):
    """The part of an SDK TracerProvider that exporter attachment uses."""

    def add_span_processor(self, span_processor: object) -> None:
        """Register a span processor."""
        ...


def build_tracer(
    enabled: bool,
    service_name: str = "llm-agent",
    otlp_endpoint: str = "",
) -> TracerProtocol:
    """Build and return a private OTel Tracer (or NoOp) without modifying the global provider."""
    noop: TracerProtocol = NoOpTracer()
    if not enabled:
        return noop

    sdk = _import_sdk()
    if sdk is None:
        logger.warning("opentelemetry-sdk not installed; falling back to NoOp tracer")
        return noop

    resource = sdk.Resource.create({"service.name": service_name})
    provider = sdk.TracerProvider(resource=resource)
    _attach_exporter(provider, otlp_endpoint, service_name)
    return cast(TracerProtocol, provider.get_tracer(service_name))


def _import_sdk() -> SimpleNamespace | None:
    """Lazy-import the OpenTelemetry SDK; returns None on ImportError."""
    try:
        from opentelemetry.sdk.resources import (
            Resource,
        )
        from opentelemetry.sdk.trace import (
            TracerProvider,
        )
        from opentelemetry.sdk.trace.export import (
            ConsoleSpanExporter,
            SimpleSpanProcessor,
        )

        return SimpleNamespace(
            Resource=Resource,
            TracerProvider=TracerProvider,
            ConsoleSpanExporter=ConsoleSpanExporter,
            SimpleSpanProcessor=SimpleSpanProcessor,
        )
    except ImportError:
        return None


def _attach_exporter(
    provider: _ProcessorHost, otlp_endpoint: str, service_name: str
) -> None:
    """Attach either OTLP or Console exporter to the given provider."""
    if not otlp_endpoint:
        _attach_console_exporter(provider, service_name)
        return
    _attach_otlp_exporter(provider, otlp_endpoint, service_name)


def _attach_console_processor(
    provider: _ProcessorHost, log_fn: Callable[..., None], message: str, *args: object
) -> None:
    """Attach a ConsoleSpanExporter-backed processor and log the given message."""
    processor = _ConsoleProcessor()
    provider.add_span_processor(processor)
    log_fn(message, *args)


def _attach_console_exporter(provider: _ProcessorHost, service_name: str) -> None:
    """Attach ConsoleSpanExporter to the given provider."""
    _attach_console_processor(
        provider,
        logger.info,
        "OTel tracer configured: ConsoleSpanExporter service=%s",
        service_name,
    )


def _attach_otlp_exporter(
    provider: _ProcessorHost, otlp_endpoint: str, service_name: str
) -> None:
    """Attach OTLP exporter to the given provider."""
    otlp = _import_otlp()
    if otlp is None:
        _attach_console_processor(
            provider,
            logger.warning,
            "opentelemetry-exporter-otlp not installed; falling back to ConsoleSpanExporter",
        )
        return

    exporter = otlp.OTLPSpanExporter(endpoint=otlp_endpoint)
    provider.add_span_processor(otlp.BatchSpanProcessor(exporter))
    logger.info(
        "OTel tracer configured: OTLP endpoint=%s service=%s",
        otlp_endpoint,
        service_name,
    )


def _import_otlp() -> SimpleNamespace | None:
    """Lazy-import the OTLP exporter; returns None on ImportError."""
    try:
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
            OTLPSpanExporter,
        )
        from opentelemetry.sdk.trace.export import (
            BatchSpanProcessor,
        )

        return SimpleNamespace(
            OTLPSpanExporter=OTLPSpanExporter,
            BatchSpanProcessor=BatchSpanProcessor,
        )
    except ImportError:
        return None


class _ConsoleProcessor:
    """Thin wrapper that delegates to SimpleSpanProcessor(ConsoleSpanExporter())."""

    def __init__(self) -> None:
        """Initialize by creating the underlying OpenTelemetry processor."""
        from opentelemetry.sdk.trace.export import (
            ConsoleSpanExporter,
            SimpleSpanProcessor,
        )

        self._processor = SimpleSpanProcessor(ConsoleSpanExporter())

    def on_start(self, span: Any, parent_context: Any = None) -> None:
        """Delegate span-start callback to the underlying processor."""
        self._processor.on_start(span, parent_context)

    def on_end(self, *args: Any, **kwargs: Any) -> None:
        """Delegate span-end callback to the underlying processor."""
        self._processor.on_end(*args, **kwargs)

    def shutdown(self, *args: Any, **kwargs: Any) -> None:
        """Delegate shutdown callback to the underlying processor."""
        self._processor.shutdown(*args, **kwargs)

    def force_flush(self, *args: Any, **kwargs: Any) -> bool:
        """Delegate force-flush callback to the underlying processor."""
        result = self._processor.force_flush(*args, **kwargs)
        return bool(result)
