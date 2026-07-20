"""
runtime/bridge/skill_agent_map.py
JSON-backed skill_id -> agent_name map, loaded by ALIEN.py in place of
the inline _EXTRA_SKILL_AGENT_MAP dict.

The JSON file lives at runtime/bridge/skill_agent_map.json and contains
both the legacy 46 entries (preserved verbatim) and the new ~140
agency-agents entries (skill_id -> "<Division>DivisionAgent").

ALIEN.py calls load_skill_agent_map() once at import time and assigns
the result to _EXTRA_SKILL_AGENT_MAP, preserving backward compatibility.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Dict

logger = logging.getLogger("alien.bridge.skill_agent_map")

_DEFAULT_PATH = Path(__file__).resolve().parent / "skill_agent_map.json"

# Legacy inline map (preserved verbatim from ALIEN.py before the bridge
# extraction). Used as a fallback if the JSON file is missing or corrupt.
_LEGACY_MAP: Dict[str, str] = {
    "brand_consistency_engine": "DesignAgent",
    "code-generation": "EngineeringAgent",
    "code-refactoring": "EngineeringAgent",
    "code-review": "ReviewerAgent",
    "code-review-quality": "ReviewerAgent",
    "content-writing": "ContentWriter",
    "design-system": "DesignAgent",
    "figma-to-code": "UIFigmaAgent",
    "i18n-localisation": "I18nAgent",
    "internal_linking_optimizer": "InternalLinkPlanner",
    "knowledge-retrieval": "RAGKnowledgeAgent",
    "medical-content-review": "MedicalAgent",
    "parallel-execution": "AntigravityOrchestrator",
    "performance-analysis": "PerformanceAgent",
    "repository-exploration": "Explore",
    "security-audit": "SecurityAgent",
    "structured_data_engine": "ContentOptimizer",
    "system-monitoring": "MonitorAgent",
    "task-planning": "PlannerAgent",
    "operation_logging": "LoggingAgent",
    "log_file_analysis": "LoggingAgent",
    "system_monitoring": "LoggingAgent",
    "rum_analysis": "LoggingAgent",
    "web_vitals_telemetry": "LoggingAgent",
    "field_data_correlation": "LoggingAgent",
    "performance_monitoring": "LoggingAgent",
    "prompt_templating": "PromptTemplateAgent",
    "content_writing": "PromptTemplateAgent",
    "headline_generator": "PromptTemplateAgent",
    "faq_generator": "PromptTemplateAgent",
    "cta_optimizer": "PromptTemplateAgent",
    "microcopy_tuning": "PromptTemplateAgent",
    "empty_state_copy": "PromptTemplateAgent",
    "error_message_design": "PromptTemplateAgent",
    "tone_calibration": "PromptTemplateAgent",
    "value_prop_refinement": "PromptTemplateAgent",
    "conversion_copy_optimization": "PromptTemplateAgent",
    "persistent_memory": "MemoryAgent",
    "knowledge_retrieval": "MemoryAgent",
    "repository_exploration": "MemoryAgent",
    "knowledge_graph_intelligence": "MemoryAgent",
    "repository_cognition_engine": "MemoryAgent",
    "continuous_learning": "MemoryAgent",
    "strategic_compact": "MemoryAgent",
    "session_lifecycle_hooks": "MemoryAgent",
}


def load_skill_agent_map(path: Path = _DEFAULT_PATH) -> Dict[str, str]:
    """Load the skill_id -> agent_name map from JSON.

    Falls back to the legacy inline map if the JSON file is missing or
    cannot be parsed. Never raises — the SubAgentRegistry must always
    have a usable map.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("entries"), dict):
            entries = data["entries"]
            if all(isinstance(k, str) and isinstance(v, str) for k, v in entries.items()):
                return dict(entries)
        logger.warning(
            "skill_agent_map.json at %s has unexpected schema; falling back to legacy",
            path,
        )
    except FileNotFoundError:
        logger.info(
            "skill_agent_map.json not found at %s; using legacy inline map",
            path,
        )
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning(
            "Failed to load skill_agent_map.json at %s: %s; using legacy inline map",
            path, exc,
        )
    return dict(_LEGACY_MAP)


__all__ = ["load_skill_agent_map", "skill_agent_map_path"]

skill_agent_map_path = _DEFAULT_PATH
