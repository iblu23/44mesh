"""
runtime/agents/__init__.py
Agent system for the 31-System Mesh.

Provides 16 specialized agents organized in three categories:
- Core Agents: Engineering, Performance, Planner, RAG Knowledge, Reviewer, Parallel Engine
- Specialist Agents: Content Writer, Design, i18n, Medical, Security, UI/Figma
- Subagents: Explore, Memory, Monitor, Researcher
"""

from __future__ import annotations

from runtime.agents.base import BaseAgent, AgentConfig
from runtime.agents.registry import AgentRegistry, get_registry

# Core Agents
from runtime.agents.core.engineering import EngineeringAgent
from runtime.agents.core.performance import PerformanceAgent
from runtime.agents.core.planner import PlannerAgent
from runtime.agents.core.rag import RAGKnowledgeAgent
from runtime.agents.core.reviewer import ReviewerAgent
from runtime.agents.core.parallel import ParallelEngine

# Specialist Agents
from runtime.agents.specialists.writer import ContentWriterAgent
from runtime.agents.specialists.design import DesignAgent
from runtime.agents.specialists.i18n import I18nAgent
from runtime.agents.specialists.medical import MedicalAgent
from runtime.agents.specialists.security import SecurityAgent
from runtime.agents.specialists.figma import UIFigmaAgent

# Subagents
from runtime.agents.subagents.explore import ExploreAgent
from runtime.agents.subagents.memory import MemoryAgent
from runtime.agents.subagents.monitor import MonitorAgent
from runtime.agents.subagents.researcher import ResearcherAgent


__all__ = [
    # Base
    "BaseAgent",
    "AgentConfig",
    # Registry
    "AgentRegistry",
    "get_registry",
    # Core
    "EngineeringAgent",
    "PerformanceAgent",
    "PlannerAgent",
    "RAGKnowledgeAgent",
    "ReviewerAgent",
    "ParallelEngine",
    # Specialists
    "ContentWriterAgent",
    "DesignAgent",
    "I18nAgent",
    "MedicalAgent",
    "SecurityAgent",
    "UIFigmaAgent",
    # Subagents
    "ExploreAgent",
    "MemoryAgent",
    "MonitorAgent",
    "ResearcherAgent",
]
