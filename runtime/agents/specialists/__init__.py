"""Specialist agents for the 31-System Mesh."""

from runtime.agents.specialists.writer import ContentWriterAgent
from runtime.agents.specialists.design import DesignAgent
from runtime.agents.specialists.i18n import I18nAgent
from runtime.agents.specialists.medical import MedicalAgent
from runtime.agents.specialists.security import SecurityAgent
from runtime.agents.specialists.figma import UIFigmaAgent

__all__ = [
    "ContentWriterAgent",
    "DesignAgent",
    "I18nAgent",
    "MedicalAgent",
    "SecurityAgent",
    "UIFigmaAgent",
]
