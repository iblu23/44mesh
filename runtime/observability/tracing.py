"""
runtime/observability/tracing.py
OpenTelemetry distributed tracing for the ALIEN platform.
"""

from __future__ import annotations

import contextvars
import logging
import os
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Dict, Generator, List, Optional, Callable
from functools import wraps

# OpenTelemetry imports (optional)
try:
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter as HTTPOTLPSpanExporter
    from opentelemetry.exporter.jaeger.thrift import JaegerExporter
    from opentelemetry.exporter.zipkin import ZipkinExporter
    from opentelemetry.instrumentation.aiohttp_client import AioHttpClientInstrumentor
    from opentelemetry.instrumentation.asyncio import AsyncioInstrumentor
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
    from opentelemetry.instrumentation.logging import LoggingInstrumentor
    from opentelemetry.instrumentation.psycopg2 import Psycopg2Instrumentor
    from opentelemetry.instrumentation.redis import RedisInstrumentor
    from opentelemetry.instrumentation.requests import RequestsInstrumentor
    from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
    from opentelemetry.propagate import set_global_textmap
    from opentelemetry.propagators.b3 import B3MultiFormat
    from opentelemetry.propagators.composite import CompositePropagator
    from opentelemetry.propagators.jaeger import JaegerPropagator
    from opentelemetry.sdk.resources import Resource, SERVICE_NAME, SERVICE_VERSION, DEPLOYMENT_ENVIRONMENT
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter, SimpleSpanProcessor
    from opentelemetry.sdk.trace.sampling import TraceIdRatioBased, ParentBased
    from opentelemetry.trace import SpanKind, Status, StatusCode
    from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
    from opentelemetry.propagate import inject, extract
    OTEL_AVAILABLE = True
except ImportError:
    OTEL_AVAILABLE = False

# Fallback types when OpenTelemetry not available
if not OTEL_AVAILABLE:
    class SpanKind:
        INTERNAL = "internal"
        SERVER = "server"
        CLIENT = "client"
        PRODUCER = "producer"
        CONSUMER = "consumer"
    
    class StatusCode:
        OK = "ok"
        ERROR = "error"
    
    class Status:
        def __init__(self, status_code: str, description: Optional[str] = None):
            self.status_code = status_code
            self.description = description
    
    class TraceContextTextMapPropagator:
        def inject(self, carrier: Dict[str, str]) -> None:
            pass
        def extract(self, carrier: Dict[str, str]) -> Any:
            return None
    
    def inject(carrier: Dict[str, str], propagator=None) -> None:
        pass
    
    def extract(carrier: Dict[str, str], propagator=None) -> Any:
        return None

logger = logging.getLogger(__name__)


# Context variable for current span
_current_span: contextvars.ContextVar[Optional[Any]] = contextvars.ContextVar("_current_span", default=None)
_tracer_provider: Optional[Any] = None
_tracer: Optional[Any] = None


@dataclass
class TracingConfig:
    """Configuration for distributed tracing."""

    service_name: str = "alien-platform"
    service_version: str = "1.0.0"
    environment: str = "development"
    enabled: bool = True
    exporter_type: str = "console"  # console, otlp, jaeger, zipkin
    exporter_endpoint: Optional[str] = None
    exporter_headers: Dict[str, str] = field(default_factory=dict)
    sample_rate: float = 1.0
    instrumentations: List[str] = field(default_factory=lambda: [
        "fastapi", "httpx", "requests", "sqlalchemy", "redis", "logging"
    ])
    propagators: List[str] = field(default_factory=lambda: [
        "tracecontext", "b3", "jaeger"
    ])
    resource_attributes: Dict[str, str] = field(default_factory=dict)


def initialize_tracing(config: Optional[TracingConfig] = None) -> bool:
    """
    Initialize OpenTelemetry tracing.

    Args:
        config: Tracing configuration

    Returns:
        True if initialization successful
    """
    global _tracer_provider, _tracer

    if not OTEL_AVAILABLE:
        logger.warning("OpenTelemetry not available. Tracing disabled.")
        return False

    if config is None:
        config = TracingConfig()

    if not config.enabled:
        logger.info("Tracing disabled by configuration")
        return False

    try:
        # Create resource
        resource = Resource.create({
            SERVICE_NAME: config.service_name,
            SERVICE_VERSION: config.service_version,
            DEPLOYMENT_ENVIRONMENT: config.environment,
            **config.resource_attributes,
        })

        # Create tracer provider
        _tracer_provider = TracerProvider(resource=resource)

        # Configure exporter
        exporter = _create_exporter(config)
        if exporter:
            processor = BatchSpanProcessor(exporter)
            _tracer_provider.add_span_processor(processor)

        # Set global tracer provider
        trace.set_tracer_provider(_tracer_provider)

        # Configure propagators
        _configure_propagators(config.propagators)

        # Enable instrumentations
        _enable_instrumentations(config.instrumentations)

        # Get tracer
        _tracer = trace.get_tracer(__name__)

        logger.info(f"Tracing initialized: {config.service_name} ({config.environment})")
        return True

    except Exception as e:
        logger.error(f"Failed to initialize tracing: {e}")
        return False


def _create_exporter(config: TracingConfig):
    """Create span exporter based on configuration."""
    if config.exporter_type == "console":
        return ConsoleSpanExporter()
    elif config.exporter_type == "otlp":
        endpoint = config.exporter_endpoint or os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
        if endpoint.startswith("http://") or endpoint.startswith("https://"):
            return HTTPOTLPSpanExporter(
                endpoint=endpoint,
                headers=config.exporter_headers,
            )
        else:
            return OTLPSpanExporter(
                endpoint=endpoint,
                headers=config.exporter_headers,
            )
    elif config.exporter_type == "jaeger":
        endpoint = config.exporter_endpoint or os.getenv("JAEGER_ENDPOINT", "http://localhost:14268/api/traces")
        return JaegerExporter(
            agent_host_name=os.getenv("JAEGER_AGENT_HOST", "localhost"),
            agent_port=int(os.getenv("JAEGER_AGENT_PORT", "6831")),
        )
    elif config.exporter_type == "zipkin":
        endpoint = config.exporter_endpoint or os.getenv("ZIPKIN_ENDPOINT", "http://localhost:9411/api/v2/spans")
        return ZipkinExporter(endpoint=endpoint)
    return None


def _configure_propagators(propagator_names: List[str]) -> None:
    """Configure context propagators."""
    propagators = []

    if "tracecontext" in propagator_names:
        propagators.append(TraceContextTextMapPropagator())

    if "b3" in propagator_names:
        propagators.append(B3MultiFormat())

    if "jaeger" in propagator_names:
        propagators.append(JaegerPropagator())

    if propagators:
        if len(propagators) == 1:
            set_global_textmap(propagators[0])
        else:
            set_global_textmap(CompositePropagator(propagators))


def _enable_instrumentations(instrumentation_names: List[str]) -> None:
    """Enable automatic instrumentations."""
    instrumentation_map = {
        "fastapi": lambda: FastAPIInstrumentor().instrument(),
        "httpx": lambda: HTTPXClientInstrumentor().instrument(),
        "requests": lambda: RequestsInstrumentor().instrument(),
        "sqlalchemy": lambda: SQLAlchemyInstrumentor().instrument(),
        "redis": lambda: RedisInstrumentor().instrument(),
        "psycopg2": lambda: Psycopg2Instrumentor().instrument(),
        "aiohttp": lambda: AioHttpClientInstrumentor().instrument(),
        "asyncio": lambda: AsyncioInstrumentor().instrument(),
        "logging": lambda: LoggingInstrumentor().instrument(set_logging_format=True),
    }

    for name in instrumentation_names:
        if name in instrumentation_map:
            try:
                instrumentation_map[name]()
                logger.debug(f"Enabled instrumentation: {name}")
            except Exception as e:
                logger.warning(f"Failed to enable instrumentation {name}: {e}")


def get_tracer(name: Optional[str] = None):
    """Get a tracer instance."""
    if _tracer is None:
        if OTEL_AVAILABLE:
            return trace.get_tracer(name or __name__)
        return None
    return _tracer


def get_current_span() -> Optional[Any]:
    """Get the currently active span."""
    if OTEL_AVAILABLE:
        return trace.get_current_span()
    return _current_span.get()


@contextmanager
def start_span(
    name: str,
    kind: "SpanKind" = SpanKind.INTERNAL,
    attributes: Optional[Dict[str, Any]] = None,
    links: Optional[List[Any]] = None,
) -> Generator[Optional[Any], None, None]:
    """
    Start a new span as context manager.

    Args:
        name: Span name
        kind: Span kind (SERVER, CLIENT, PRODUCER, CONSUMER, INTERNAL)
        attributes: Initial attributes
        links: Span links

    Yields:
        The created span or None if tracing not available
    """
    if not OTEL_AVAILABLE:
        yield None
        return

    tracer = get_tracer()
    if tracer is None:
        yield None
        return

    with tracer.start_as_current_span(name, kind=kind, attributes=attributes, links=links) as span:
        _current_span.set(span)
        try:
            yield span
        except Exception as e:
            span.set_status(Status(StatusCode.ERROR, str(e)))
            span.record_exception(e)
            raise
        finally:
            _current_span.set(None)


def trace_function(
    name: Optional[str] = None,
    kind: "SpanKind" = SpanKind.INTERNAL,
    attributes: Optional[Dict[str, Any]] = None,
    record_exception: bool = True,
):
    """
    Decorator to trace a function.

    Args:
        name: Span name (defaults to function name)
        kind: Span kind
        attributes: Additional attributes
        record_exception: Whether to record exceptions
    """
    def decorator(func: Callable) -> Callable:
        span_name = name or f"{func.__module__}.{func.__qualname__}"

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            if not OTEL_AVAILABLE:
                return func(*args, **kwargs)

            tracer = get_tracer()
            if tracer is None:
                return func(*args, **kwargs)

            with tracer.start_as_current_span(span_name, kind=kind, attributes=attributes) as span:
                try:
                    result = func(*args, **kwargs)
                    return result
                except Exception as e:
                    if record_exception:
                        span.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    raise

        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            if not OTEL_AVAILABLE:
                return await func(*args, **kwargs)

            tracer = get_tracer()
            if tracer is None:
                return await func(*args, **kwargs)

            with tracer.start_as_current_span(span_name, kind=kind, attributes=attributes) as span:
                try:
                    result = await func(*args, **kwargs)
                    return result
                except Exception as e:
                    if record_exception:
                        span.record_exception(e)
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    raise

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


def add_span_attributes(attributes: Dict[str, Any]) -> None:
    """Add attributes to the current span."""
    span = get_current_span()
    if span and span.is_recording():
        for key, value in attributes.items():
            span.set_attribute(key, value)


def add_medical_context(
    patient_id: Optional[str] = None,
    procedure_id: Optional[str] = None,
    clinic_id: Optional[str] = None,
    consent_given: Optional[bool] = None,
) -> None:
    """Add medical context to current span for HIPAA/GDPR audit trails."""
    attrs = {}
    if patient_id:
        attrs["medical.patient_id_hash"] = hash(patient_id) % 1000000  # Hashed for privacy
    if procedure_id:
        attrs["medical.procedure_id"] = procedure_id
    if clinic_id:
        attrs["medical.clinic_id"] = clinic_id
    if consent_given is not None:
        attrs["medical.consent_given"] = consent_given
    add_span_attributes(attrs)


def set_span_status(status: "StatusCode", description: Optional[str] = None) -> None:
    """Set status on current span."""
    span = get_current_span()
    if span and span.is_recording():
        span.set_status(Status(status, description))


def record_exception(exception: Exception, attributes: Optional[Dict[str, Any]] = None) -> None:
    """Record an exception on the current span."""
    span = get_current_span()
    if span and span.is_recording():
        span.record_exception(exception, attributes=attributes)


def inject_context(carrier: Dict[str, str]) -> None:
    """Inject trace context into carrier for propagation."""
    if OTEL_AVAILABLE:
        trace.propagate.inject(carrier)


def extract_context(carrier: Dict[str, str]) -> Any:
    """Extract trace context from carrier."""
    if OTEL_AVAILABLE:
        return trace.propagate.extract(carrier)
    return None


@contextmanager
def trace_operation(
    name: str,
    attributes: Optional[Dict[str, Any]] = None,
    kind: "SpanKind" = SpanKind.INTERNAL,
) -> Generator[Optional[Any], None, None]:
    """
    Context manager for tracing an operation.

    Usage:
        with trace_operation("database.query") as span:
            span.set_attribute("db.table", "users")
            # do work
    """
    with start_span(name, kind=kind, attributes=attributes) as span:
        yield span


def get_tracing_health() -> Dict[str, Any]:
    """Get tracing system health status."""
    return {
        "enabled": OTEL_AVAILABLE and _tracer_provider is not None,
        "otel_available": OTEL_AVAILABLE,
        "provider_configured": _tracer_provider is not None,
        "tracer_available": _tracer is not None,
    }


def shutdown_tracing() -> None:
    """Shutdown tracing and flush spans."""
    global _tracer_provider, _tracer
    if _tracer_provider:
        try:
            _tracer_provider.shutdown()
            logger.info("Tracing shutdown complete")
        except Exception as e:
            logger.error(f"Error during tracing shutdown: {e}")
        _tracer_provider = None
        _tracer = None


# Import asyncio at module level for decorator
import asyncio


# Export trace_function decorator
__all__ = [
    "TracingConfig",
    "initialize_tracing",
    "get_tracer",
    "get_current_span",
    "start_span",
    "trace_function",
    "add_span_attributes",
    "add_medical_context",
    "set_span_status",
    "record_exception",
    "inject_context",
    "extract_context",
    "trace_operation",
    "get_tracing_health",
    "shutdown_tracing",
    "OTEL_AVAILABLE",
]