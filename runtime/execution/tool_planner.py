"""
runtime/execution/tool_planner.py
Descriptor-based tool planning with availability evaluation.

Derived from OpenClaw's tool planner (tools/planner.ts).
Adapted to AMC31's SafeToolRegistry and execution engine.

Integrates with System 1 (Secure Tool Action Wrapping) as an enhancement
that sorts tools, evaluates availability, and produces visible/hidden tool
plans with diagnostics.

Key concepts:
- Deterministic sorting for cache friendliness
- Availability evaluation with diagnostics (not errors)
- Visible/hidden tool plan separation
- Duplicate name detection
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from runtime.interfaces import Result


@dataclass(frozen=True)
class ToolDescriptor:
    name: str
    description: str = ""
    sort_key: Optional[str] = None
    executor: Optional[str] = None
    category: str = ""
    risk_level: str = "low"
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ToolAvailabilityContext:
    available_tools: Set[str] = field(default_factory=set)
    agent_permissions: Set[str] = field(default_factory=set)
    sandbox_active: bool = False
    network_allowed: bool = True


@dataclass(frozen=True)
class ToolPlanEntry:
    descriptor: ToolDescriptor
    executor: str


@dataclass(frozen=True)
class HiddenToolPlanEntry:
    descriptor: ToolDescriptor
    diagnostics: List[str]


@dataclass(frozen=True)
class ToolPlan:
    visible: List[ToolPlanEntry]
    hidden: List[HiddenToolPlanEntry]


class ToolPlanContractError(Exception):
    def __init__(self, code: str, tool_name: str, message: str) -> None:
        self.code = code
        self.tool_name = tool_name
        super().__init__(message)


def evaluate_tool_availability(
    descriptor: ToolDescriptor,
    context: ToolAvailabilityContext,
) -> List[str]:
    diagnostics: List[str] = []
    if not descriptor.enabled:
        diagnostics.append("Tool is disabled")
    if context.available_tools and descriptor.name not in context.available_tools:
        diagnostics.append(f"Tool '{descriptor.name}' not in available tools set")
    if descriptor.risk_level == "critical" and "critical_tools" not in context.agent_permissions:
        diagnostics.append("Critical risk level requires 'critical_tools' permission")
    if descriptor.category == "network" and not context.network_allowed:
        diagnostics.append("Network tools not allowed in current sandbox")
    return diagnostics


def compare_descriptors(left: ToolDescriptor, right: ToolDescriptor) -> int:
    return (
        (left.sort_key or left.name).localeCompare(right.sort_key or right.name)
        if hasattr((left.sort_key or left.name), "localeCompare")
        else cmp_str(left.sort_key or left.name, right.sort_key or right.name)
        or cmp_str(left.name, right.name)
    )


def cmp_str(a: str, b: str) -> int:
    if a < b:
        return -1
    if a > b:
        return 1
    return 0


def assert_unique_names(descriptors: List[ToolDescriptor]) -> None:
    seen: Set[str] = set()
    for d in descriptors:
        if d.name in seen:
            raise ToolPlanContractError(
                code="duplicate-tool-name",
                tool_name=d.name,
                message=f"Duplicate tool descriptor name: {d.name}",
            )
        seen.add(d.name)


def build_tool_plan(
    descriptors: List[ToolDescriptor],
    availability: ToolAvailabilityContext,
) -> Result[ToolPlan, str]:
    try:
        sorted_descs = sorted(descriptors, key=lambda d: (d.sort_key or d.name, d.name))
        assert_unique_names(sorted_descs)

        visible: List[ToolPlanEntry] = []
        hidden: List[HiddenToolPlanEntry] = []

        for descriptor in sorted_descs:
            diagnostics = evaluate_tool_availability(descriptor, availability)
            if diagnostics:
                hidden.append(HiddenToolPlanEntry(descriptor=descriptor, diagnostics=diagnostics))
                continue
            if not descriptor.executor:
                raise ToolPlanContractError(
                    code="missing-executor",
                    tool_name=descriptor.name,
                    message=f"Visible tool descriptor has no executor ref: {descriptor.name}",
                )
            visible.append(ToolPlanEntry(descriptor=descriptor, executor=descriptor.executor))

        return Result.ok(ToolPlan(visible=visible, hidden=hidden))
    except ToolPlanContractError as e:
        return Result.err(str(e))


class ToolPlanner:
    """
    Descriptor-based tool planner (System 1 extension).

    Plans usable tools from descriptors, availability, and request constraints.
    Produces a visible/hidden tool plan with diagnostics for unavailable tools.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._descriptors: Dict[str, ToolDescriptor] = {}

    def register(self, descriptor: ToolDescriptor) -> None:
        with self._lock:
            self._descriptors[descriptor.name] = descriptor

    def unregister(self, name: str) -> None:
        with self._lock:
            self._descriptors.pop(name, None)

    def plan(
        self,
        availability: ToolAvailabilityContext,
        tool_names: Optional[Set[str]] = None,
    ) -> Result[ToolPlan, str]:
        with self._lock:
            if tool_names:
                descriptors = [d for n, d in self._descriptors.items() if n in tool_names]
            else:
                descriptors = list(self._descriptors.values())
        return build_tool_plan(descriptors, availability)

    @property
    def descriptor_count(self) -> int:
        with self._lock:
            return len(self._descriptors)
