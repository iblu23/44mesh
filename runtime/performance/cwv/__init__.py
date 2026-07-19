"""System 10: Core Web Vitals measurement and optimization."""

from runtime.performance.cwv.lcp import LCPAnalyzer
from runtime.performance.cwv.cls import CLSAnalyzer
from runtime.performance.cwv.ttfb import TTFBAnalyzer
from runtime.performance.cwv.inp import INPAnalyzer, LongTask, InteractionEvent
from runtime.performance.cwv.optimizer import WebVitalsOptimizer
from runtime.performance.resource_hints import (
    ResourceHintOrchestrator,
    ResourceHintConfig,
    SpeculationRule,
    SpeculationEagerness,
    ResourceHintType,
    NavigationTracker,
    create_resource_hint_orchestrator,
    get_alien_default_config,
)

__all__ = [
    "LCPAnalyzer",
    "CLSAnalyzer",
    "TTFBAnalyzer",
    "INPAnalyzer",
    "LongTask",
    "InteractionEvent",
    "WebVitalsOptimizer",
    "ResourceHintOrchestrator",
    "ResourceHintConfig",
    "SpeculationRule",
    "SpeculationEagerness",
    "ResourceHintType",
    "NavigationTracker",
    "create_resource_hint_orchestrator",
    "get_alien_default_config",
]
