"""
runtime/execution/hooks.py
Agent loop hook registry for mid-execution interception.

Derived from OpenClaw's agent loop hook system (agent-core/types.ts).
Adapted to AMC31's execution engine and Result type.

Integrates with System 3 (Sub-Agent Orchestration) and System 1 (Secure Tool
Action Wrapping) as an extension that allows intercepting tool calls, steering
mid-run, and adapting between turns.

Key hooks (matching OpenClaw's AgentLoopConfig):
- before_tool_call: Block or modify tool calls before execution
- after_tool_call: Override tool results after execution
- should_stop_after_turn: Graceful stop after current turn
- prepare_next_turn: Modify context/model/thinking between turns
- get_steering_messages: Inject messages mid-run
- get_follow_up_messages: Continue after agent would stop
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class BeforeToolCallContext:
    tool_call_id: str
    tool_name: str
    args: Any
    agent_id: str
    context: Dict[str, Any]


@dataclass
class BeforeToolCallResult:
    block: bool = False
    reason: Optional[str] = None


@dataclass
class AfterToolCallContext:
    tool_call_id: str
    tool_name: str
    args: Any
    result: Any
    is_error: bool
    agent_id: str
    context: Dict[str, Any]


@dataclass
class AfterToolCallResult:
    content: Optional[str] = None
    details: Optional[Any] = None
    is_error: Optional[bool] = None
    terminate: Optional[bool] = None


@dataclass
class ShouldStopAfterTurnContext:
    message: Dict[str, Any]
    tool_results: List[Dict[str, Any]]
    agent_id: str
    context: Dict[str, Any]


@dataclass
class PrepareNextTurnContext:
    message: Dict[str, Any]
    tool_results: List[Dict[str, Any]]
    agent_id: str
    context: Dict[str, Any]


@dataclass
class AgentLoopTurnUpdate:
    context: Optional[Dict[str, Any]] = None
    model: Optional[str] = None
    thinking_level: Optional[str] = None


BeforeToolCallHook = Callable[[BeforeToolCallContext], Optional[BeforeToolCallResult]]
AfterToolCallHook = Callable[[AfterToolCallContext], Optional[AfterToolCallResult]]
ShouldStopAfterTurnHook = Callable[[ShouldStopAfterTurnContext], bool]
PrepareNextTurnHook = Callable[[PrepareNextTurnContext], Optional[AgentLoopTurnUpdate]]
SteeringMessagesHook = Callable[[], List[Dict[str, Any]]]
FollowUpMessagesHook = Callable[[], List[Dict[str, Any]]]


class HookRegistry:
    """
    Registry for agent loop hooks (System 3 extension).

    Hooks are registered per-agent and invoked during the execution loop.
    All hooks are optional — unregistered hooks are no-ops.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._before_tool_call: Dict[str, List[BeforeToolCallHook]] = {}
        self._after_tool_call: Dict[str, List[AfterToolCallHook]] = {}
        self._should_stop: Dict[str, List[ShouldStopAfterTurnHook]] = {}
        self._prepare_next_turn: Dict[str, List[PrepareNextTurnHook]] = {}
        self._steering: Dict[str, List[SteeringMessagesHook]] = {}
        self._follow_up: Dict[str, List[FollowUpMessagesHook]] = {}

    def register_before_tool_call(self, agent_id: str, hook: BeforeToolCallHook) -> None:
        with self._lock:
            self._before_tool_call.setdefault(agent_id, []).append(hook)

    def register_after_tool_call(self, agent_id: str, hook: AfterToolCallHook) -> None:
        with self._lock:
            self._after_tool_call.setdefault(agent_id, []).append(hook)

    def register_should_stop(self, agent_id: str, hook: ShouldStopAfterTurnHook) -> None:
        with self._lock:
            self._should_stop.setdefault(agent_id, []).append(hook)

    def register_prepare_next_turn(self, agent_id: str, hook: PrepareNextTurnHook) -> None:
        with self._lock:
            self._prepare_next_turn.setdefault(agent_id, []).append(hook)

    def register_steering(self, agent_id: str, hook: SteeringMessagesHook) -> None:
        with self._lock:
            self._steering.setdefault(agent_id, []).append(hook)

    def register_follow_up(self, agent_id: str, hook: FollowUpMessagesHook) -> None:
        with self._lock:
            self._follow_up.setdefault(agent_id, []).append(hook)

    def invoke_before_tool_call(self, ctx: BeforeToolCallContext) -> Optional[BeforeToolCallResult]:
        with self._lock:
            hooks = list(self._before_tool_call.get(ctx.agent_id, []))
        for hook in hooks:
            try:
                result = hook(ctx)
                if result and result.block:
                    return result
            except Exception:
                pass
        return None

    def invoke_after_tool_call(self, ctx: AfterToolCallContext) -> Optional[AfterToolCallResult]:
        with self._lock:
            hooks = list(self._after_tool_call.get(ctx.agent_id, []))
        merged = AfterToolCallResult()
        for hook in hooks:
            try:
                result = hook(ctx)
                if result:
                    if result.content is not None:
                        merged.content = result.content
                    if result.details is not None:
                        merged.details = result.details
                    if result.is_error is not None:
                        merged.is_error = result.is_error
                    if result.terminate is not None:
                        merged.terminate = result.terminate
            except Exception:
                pass
        has_overrides = (
            merged.content is not None
            or merged.details is not None
            or merged.is_error is not None
            or merged.terminate is not None
        )
        return merged if has_overrides else None

    def invoke_should_stop(self, ctx: ShouldStopAfterTurnContext) -> bool:
        with self._lock:
            hooks = list(self._should_stop.get(ctx.agent_id, []))
        for hook in hooks:
            try:
                if hook(ctx):
                    return True
            except Exception:
                pass
        return False

    def invoke_prepare_next_turn(self, ctx: PrepareNextTurnContext) -> Optional[AgentLoopTurnUpdate]:
        with self._lock:
            hooks = list(self._prepare_next_turn.get(ctx.agent_id, []))
        for hook in hooks:
            try:
                result = hook(ctx)
                if result:
                    return result
            except Exception:
                pass
        return None

    def invoke_steering(self, agent_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            hooks = list(self._steering.get(agent_id, []))
        messages: List[Dict[str, Any]] = []
        for hook in hooks:
            try:
                messages.extend(hook())
            except Exception:
                pass
        return messages

    def invoke_follow_up(self, agent_id: str) -> List[Dict[str, Any]]:
        with self._lock:
            hooks = list(self._follow_up.get(agent_id, []))
        messages: List[Dict[str, Any]] = []
        for hook in hooks:
            try:
                messages.extend(hook())
            except Exception:
                pass
        return messages

    def clear(self, agent_id: Optional[str] = None) -> None:
        with self._lock:
            if agent_id is None:
                self._before_tool_call.clear()
                self._after_tool_call.clear()
                self._should_stop.clear()
                self._prepare_next_turn.clear()
                self._steering.clear()
                self._follow_up.clear()
            else:
                self._before_tool_call.pop(agent_id, None)
                self._after_tool_call.pop(agent_id, None)
                self._should_stop.pop(agent_id, None)
                self._prepare_next_turn.pop(agent_id, None)
                self._steering.pop(agent_id, None)
                self._follow_up.pop(agent_id, None)


_default_registry: Optional[HookRegistry] = None


def get_default_hook_registry() -> HookRegistry:
    global _default_registry
    if _default_registry is None:
        _default_registry = HookRegistry()
    return _default_registry
