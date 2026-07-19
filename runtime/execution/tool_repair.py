"""
runtime/execution/tool_repair.py
Tool-call repair utilities for model-emitted plain-text tool calls.

Derived from OpenClaw's tool-call-repair package (payload.ts, promote.ts).
Adapted to AMC31's execution pipeline.

Integrates with System 1 (Secure Tool Action Wrapping) as a pre-processing
step that attempts to recover tool calls that models emit as plain text
instead of structured tool-call blocks.

Key concepts:
- Parse plain-text tool call blocks from assistant messages
- Promote to structured tool calls
- Stream normalization for provider-specific formats
- Over-capacity tool call scrubbing
"""

from __future__ import annotations

import json
import re
import threading
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from runtime.interfaces import Result


TOOL_CALL_BLOCK_PATTERN = re.compile(
    r'<tool_call\s+name="([^"]+)"\s+args="(.+?)"\s*/>',
    re.DOTALL,
)

TOOL_CALL_BLOCK_NO_ARGS_PATTERN = re.compile(
    r'<tool_call\s+name="([^"]+)"\s*/>',
    re.DOTALL,
)

TOOL_CALL_OPEN_PATTERN = re.compile(
    r'<tool_call\s+name="([^"]+)"\s*>',
    re.DOTALL,
)

JSON_TOOL_CALL_PATTERN = re.compile(
    r'```(?:json)?\s*\n(\{[^`]*?"(?:tool|function|name)"\s*:\s*"([^"]+)"[^`]*?\})\s*\n```',
    re.DOTALL,
)

INLINE_TOOL_CALL_PATTERN = re.compile(
    r'(?:I\'ll use|Let me call|Using)\s+(?:the\s+)?(?:tool\s+)?["\']?([\w_]+)["\']?(?:\s+tool)?\s+(?:with|using)\s+(?:args|parameters)\s*:?\s*(\{[^}]+\})',
    re.IGNORECASE,
)

MAX_TOOL_CALLS_PER_MESSAGE = 32


@dataclass(frozen=True)
class PlainTextToolCallBlock:
    tool_name: str
    args: Dict[str, Any]
    raw_text: str
    start_pos: int
    end_pos: int


def parse_plain_text_tool_call_blocks(text: str) -> List[PlainTextToolCallBlock]:
    if not text:
        return []

    blocks: List[PlainTextToolCallBlock] = []

    for match in TOOL_CALL_BLOCK_PATTERN.finditer(text):
        tool_name = match.group(1)
        args_str = match.group(2) or "{}"
        if not args_str.strip():
            args = {}
        else:
            try:
                args = json.loads(args_str)
            except json.JSONDecodeError:
                try:
                    unescaped = args_str.replace('\\"', '"').replace("\\'", "'")
                    args = json.loads(unescaped)
                except json.JSONDecodeError:
                    args = {"_raw": args_str}
        blocks.append(PlainTextToolCallBlock(
            tool_name=tool_name,
            args=args,
            raw_text=match.group(0),
            start_pos=match.start(),
            end_pos=match.end(),
        ))

    for match in TOOL_CALL_BLOCK_NO_ARGS_PATTERN.finditer(text):
        tool_name = match.group(1)
        if any(b.start_pos == match.start() for b in blocks):
            continue
        blocks.append(PlainTextToolCallBlock(
            tool_name=tool_name,
            args={},
            raw_text=match.group(0),
            start_pos=match.start(),
            end_pos=match.end(),
        ))

    for match in JSON_TOOL_CALL_PATTERN.finditer(text):
        json_str = match.group(1)
        tool_name = match.group(2)
        try:
            parsed = json.loads(json_str)
            args = parsed.get("args") or parsed.get("arguments") or parsed.get("parameters") or {}
            if not isinstance(args, dict):
                args = {"_value": args}
        except json.JSONDecodeError:
            args = {"_raw": json_str}
        blocks.append(PlainTextToolCallBlock(
            tool_name=tool_name,
            args=args,
            raw_text=match.group(0),
            start_pos=match.start(),
            end_pos=match.end(),
        ))

    for match in INLINE_TOOL_CALL_PATTERN.finditer(text):
        tool_name = match.group(1)
        args_str = match.group(2)
        try:
            args = json.loads(args_str)
        except json.JSONDecodeError:
            args = {"_raw": args_str}
        blocks.append(PlainTextToolCallBlock(
            tool_name=tool_name,
            args=args,
            raw_text=match.group(0),
            start_pos=match.start(),
            end_pos=match.end(),
        ))

    return blocks[:MAX_TOOL_CALLS_PER_MESSAGE]


def strip_plain_text_tool_call_blocks(text: str) -> str:
    if not text:
        return text
    result = TOOL_CALL_BLOCK_PATTERN.sub("", text)
    result = TOOL_CALL_BLOCK_NO_ARGS_PATTERN.sub("", result)
    result = JSON_TOOL_CALL_PATTERN.sub("", result)
    result = INLINE_TOOL_CALL_PATTERN.sub("", result)
    return result.strip()


def promote_plain_text_tool_calls(
    message: Dict[str, Any],
    available_tools: Optional[set[str]] = None,
) -> Tuple[Dict[str, Any], List[PlainTextToolCallBlock]]:
    content = str(message.get("content", ""))
    blocks = parse_plain_text_tool_call_blocks(content)

    if not blocks:
        return message, []

    promoted_blocks: List[PlainTextToolCallBlock] = []
    if available_tools:
        promoted_blocks = [b for b in blocks if b.tool_name in available_tools]
    else:
        promoted_blocks = blocks

    if not promoted_blocks:
        return message, []

    stripped = strip_plain_text_tool_call_blocks(content)
    new_content = stripped if stripped else ""

    tool_calls = []
    for block in promoted_blocks:
        tool_calls.append({
            "id": f"repaired_{block.start_pos}_{block.tool_name}",
            "name": block.tool_name,
            "args": block.args,
        })

    new_message = {
        **message,
        "content": new_content,
        "tool_calls": tool_calls,
        "_repaired": True,
    }

    return new_message, promoted_blocks


def scrub_over_cap_tool_calls(
    tool_calls: List[Dict[str, Any]],
    max_calls: int = MAX_TOOL_CALLS_PER_MESSAGE,
) -> List[Dict[str, Any]]:
    if len(tool_calls) <= max_calls:
        return tool_calls
    return tool_calls[:max_calls]


class ToolCallRepair:
    """
    Tool-call repair utility (System 1 extension).

    Provides methods to detect, parse, and promote plain-text tool calls
    that models sometimes emit instead of structured tool-call blocks.
    """

    def __init__(self, available_tools: Optional[set[str]] = None) -> None:
        self._available_tools = available_tools
        self._lock = threading.RLock()
        self._repaired_count = 0

    @property
    def stats(self) -> Dict[str, int]:
        with self._lock:
            return {"repaired_count": self._repaired_count}

    def repair(self, message: Dict[str, Any]) -> Result[Dict[str, Any], str]:
        if not message or message.get("role") != "assistant":
            return Result.ok(message)

        if message.get("tool_calls"):
            return Result.ok(message)

        repaired, blocks = promote_plain_text_tool_calls(
            message,
            self._available_tools,
        )

        if blocks:
            with self._lock:
                self._repaired_count += len(blocks)

        return Result.ok(repaired)

    def set_available_tools(self, tools: set[str]) -> None:
        with self._lock:
            self._available_tools = tools
