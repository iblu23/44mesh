"""
runtime/hermes/__init__.py
Hermes Enhancement Cluster (S32-S37) — Python runtime integration.

Replaces TypeScript-only probes with Python-native modules that wrap
existing runtime subsystems (self_evolution, memory, plugins, workflow).
"""

from runtime.hermes.skill_evolution import SkillEvolutionEngine
from runtime.hermes.persistent_memory import PersistentMemoryStore
from runtime.hermes.plugin_system import PluginSystemManager
from runtime.hermes.mcp_integration import MCPIntegrationHub
from runtime.hermes.cron_scheduler import CronSchedulerEngine
from runtime.hermes.messaging_gateway import MessagingGateway

__all__ = [
    "SkillEvolutionEngine",
    "PersistentMemoryStore",
    "PluginSystemManager",
    "MCPIntegrationHub",
    "CronSchedulerEngine",
    "MessagingGateway",
]
