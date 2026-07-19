"""
runtime/observability/__init__.py
Unified observability exports for Phase 4 (P4) monitoring subsystems.
"""

from runtime.observability.tracing import (
    TracingConfig,
    initialize_tracing,
    get_tracer,
    get_current_span,
    start_span,
    add_span_attributes,
    inject_context,
    extract_context,
    trace_function,
    add_medical_context,
    get_tracing_health,
    shutdown_tracing,
)

from runtime.observability.chaos import (
    ChaosExperimentType,
    ChaosTargetType,
    ExperimentStatus,
    ChaosExperimentConfig,
    ChaosExperimentResult,
    ChaosInjector,
    LatencyInjector,
    ErrorInjector,
    ResourceExhaustionInjector,
    ChaosMesh,
    get_chaos_mesh,
    initialize_chaos_engineering,
    with_chaos,
    chaos_context,
    HTTPClientChaosWrapper,
    DatabaseChaosWrapper,
    create_standard_experiments,
)

__all__ = [
    # Tracing
    "TracingConfig",
    "initialize_tracing",
    "get_tracer",
    "get_current_span",
    "start_span",
    "add_span_attributes",
    "inject_context",
    "extract_context",
    "trace_function",
    "add_medical_context",
    "ASGITraceMiddleware",
    "get_tracing_health",
    "shutdown_tracing",
    # Chaos Engineering
    "ChaosExperimentType",
    "ChaosTargetType",
    "ExperimentStatus",
    "ChaosExperimentConfig",
    "ChaosExperimentResult",
    "ChaosInjector",
    "LatencyInjector",
    "ErrorInjector",
    "ResourceExhaustionInjector",
    "ChaosMesh",
    "get_chaos_mesh",
    "initialize_chaos_engineering",
    "with_chaos",
    "chaos_context",
    "HTTPClientChaosWrapper",
    "DatabaseChaosWrapper",
    "create_standard_experiments",
]

__version__ = "2026.07.10"