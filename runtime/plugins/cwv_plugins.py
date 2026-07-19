"""
runtime/plugins/cwv_plugins.py
Core Web Vitals analysis plugins.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from runtime.plugins.plugin_base import PluginType, CWVPlugin, PluginMetadata, register_plugin
from runtime.interfaces import Result


class CoreCWVPlugin(CWVPlugin):
    """Core CWV analysis plugin with LCP, CLS, INP, TTFB analyzers."""

    def _get_metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name="core_cwv_analyzer",
            version="1.0.0",
            plugin_type=PluginType.CWV,
            description="Core Web Vitals analyzers for LCP, CLS, INP, TTFB",
            author="ALIEN",
            dependencies=[],
            config_schema={
                "budgets": {
                    "type": "object",
                    "required": False,
                    "properties": {
                        "lcp_ms": {"type": "number", "default": 2500},
                        "cls": {"type": "number", "default": 0.1},
                        "inp_ms": {"type": "number", "default": 200},
                        "ttfb_ms": {"type": "number", "default": 800},
                    },
                },
            },
        )

    def initialize(self) -> bool:
        return True

    def shutdown(self) -> None:
        pass

    def get_analyzers(self) -> Dict[str, Callable]:
        from runtime.performance.cwv.lcp import LCPAnalyzer
        from runtime.performance.cwv.cls import CLSAnalyzer
        from runtime.performance.cwv.inp import INPAnalyzer
        from runtime.performance.cwv.ttfb import TTFBAnalyzer

        return {
            "lcp": LCPAnalyzer().analyze,
            "cls": CLSAnalyzer().analyze,
            "inp": INPAnalyzer().analyze,
            "ttfb": TTFBAnalyzer().analyze,
        }

    def get_budget_defaults(self) -> Dict[str, float]:
        return {
            "lcp_ms": 2500,
            "cls": 0.1,
            "inp_ms": 200,
            "ttfb_ms": 800,
        }

    def get_dependencies(self) -> List[str]:
        return []


class ResourceHintsCWVPlugin(CWVPlugin):
    """Resource hints optimization plugin for CWV."""

    def _get_metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name="resource_hints_cwv",
            version="1.0.0",
            plugin_type=PluginType.CWV,
            description="Resource hints (preload, preconnect, prefetch) optimization",
            author="ALIEN",
            dependencies=["core_cwv_analyzer"],
            config_schema={
                "enable_preload": {"type": "boolean", "required": False, "default": True},
                "enable_preconnect": {"type": "boolean", "required": False, "default": True},
                "enable_prefetch": {"type": "boolean", "required": False, "default": True},
            },
        )

    def initialize(self) -> bool:
        return True

    def shutdown(self) -> None:
        pass

    def get_analyzers(self) -> Dict[str, Callable]:
        return {}

    def get_budget_defaults(self) -> Dict[str, float]:
        return {}

    def get_dependencies(self) -> List[str]:
        return ["core_cwv_analyzer"]


class SpeculationRulesCWVPlugin(CWVPlugin):
    """Speculation Rules API plugin for prerender/prefetch."""

    def _get_metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name="speculation_rules_cwv",
            version="1.0.0",
            plugin_type=PluginType.CWV,
            description="Speculation Rules API for navigation prediction",
            author="ALIEN",
            dependencies=["core_cwv_analyzer"],
            config_schema={
                "eagerness": {"type": "string", "required": False, "default": "moderate"},
                "enabled": {"type": "boolean", "required": False, "default": True},
            },
        )

    def initialize(self) -> bool:
        return True

    def shutdown(self) -> None:
        pass

    def get_analyzers(self) -> Dict[str, Callable]:
        return {}

    def get_budget_defaults(self) -> Dict[str, float]:
        return {}

    def get_dependencies(self) -> List[str]:
        return ["core_cwv_analyzer"]


class MobileCWVPlugin(CWVPlugin):
    """Mobile-specific CWV analysis plugin."""

    def _get_metadata(self) -> PluginMetadata:
        return PluginMetadata(
            name="mobile_cwv_analyzer",
            version="1.0.0",
            plugin_type=PluginType.CWV,
            description="Mobile-specific Core Web Vitals analysis",
            author="ALIEN",
            dependencies=["core_cwv_analyzer"],
            config_schema={
                "mobile_budget_factor": {"type": "number", "required": False, "default": 1.5},
                "check_touch_targets": {"type": "boolean", "required": False, "default": True},
            },
        )

    def initialize(self) -> bool:
        return True

    def shutdown(self) -> None:
        pass

    def get_analyzers(self) -> Dict[str, Callable]:
        def analyze_mobile_lcp(metrics: Dict[str, Any], **kwargs) -> Result[Dict, Exception]:
            """Mobile-specific LCP analysis with adjusted thresholds."""
            from runtime.performance.cwv.lcp import LCPAnalyzer

            analyzer = LCPAnalyzer()
            # Mobile has 1.5x budget multiplier
            result = analyzer.analyze(metrics.get("lcp", {}), metrics.get("resource_timings"))
            return result

        def analyze_mobile_inp(metrics: Dict[str, Any], **kwargs) -> Result[Dict, Exception]:
            """Mobile-specific INP analysis."""
            from runtime.performance.cwv.inp import INPAnalyzer

            analyzer = INPAnalyzer()
            return analyzer.analyze(
                metrics.get("inp", {}),
                metrics.get("long_tasks"),
                metrics.get("interactions"),
            )

        return {
            "mobile_lcp": analyze_mobile_lcp,
            "mobile_inp": analyze_mobile_inp,
        }

    def get_budget_defaults(self) -> Dict[str, float]:
        return {
            "mobile_lcp_ms": 3750,  # 2500 * 1.5
            "mobile_inp_ms": 300,   # 200 * 1.5
        }

    def get_dependencies(self) -> List[str]:
        return ["core_cwv_analyzer"]


# Registration functions
def register_cwv_plugins(registry) -> int:
    """Register all CWV plugins."""
    count = 0
    for plugin_class in [CoreCWVPlugin, ResourceHintsCWVPlugin, SpeculationRulesCWVPlugin, MobileCWVPlugin]:
        if registry.register(plugin_class):
            count += 1
    return count


# Auto-register
register_plugin(CoreCWVPlugin)
register_plugin(ResourceHintsCWVPlugin)
register_plugin(SpeculationRulesCWVPlugin)
register_plugin(MobileCWVPlugin)