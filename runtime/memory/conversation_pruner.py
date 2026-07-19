"""
Real-time conversation history pruning.
Removes low-value intermediate turns to reduce context window usage.

Phase 4.6 — Conversation History Pruning.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple


_LOW_VALUE_PATTERNS = [
    re.compile(r'^(Reading|Searching|Running|Loading|Checking|Analyzing)\b', re.I),
    re.compile(r"^(Let me|I'll|I will|Now let|Next, let)\b", re.I),
    re.compile(r'^\s*(\$|`|>)', re.I),
    re.compile(r'^\s*(OK|Done|Success|Complete)\s*$', re.I),
]

_SUBSTANTIVE_MIN_CHARS = 100


def is_low_value(message: Dict[str, Any]) -> bool:
    """Check if a message is low-value and can be pruned."""
    role = message.get("role", "")
    content = str(message.get("content", "")).strip()

    if role != "assistant":
        return False

    if len(content) < _SUBSTANTIVE_MIN_CHARS:
        return True

    first_line = content.split("\n")[0].strip()
    for pattern in _LOW_VALUE_PATTERNS:
        if pattern.match(first_line):
            rest = content[len(first_line):].strip()
            if len(rest) < _SUBSTANTIVE_MIN_CHARS:
                return True

    return False


def prune_conversation(
    messages: List[Dict[str, Any]],
    keep_recent: int = 6,
) -> Tuple[List[Dict[str, Any]], int]:
    """
    Prune low-value intermediate messages from conversation history.
    Preserves: user messages, tool results, last N assistant turns,
    and any assistant message with code blocks or file paths.
    """
    if len(messages) <= keep_recent * 2:
        return messages, 0

    preserve_from = max(0, len(messages) - keep_recent)
    pruned: List[Dict[str, Any]] = []
    removed = 0

    for i, msg in enumerate(messages):
        if i >= preserve_from:
            pruned.append(msg)
            continue

        role = msg.get("role", "")
        content = str(msg.get("content", ""))

        if role in ("user", "tool_result", "tool", "system"):
            pruned.append(msg)
            continue

        if "```" in content or ("/" in content and (".ts" in content or ".tsx" in content)):
            pruned.append(msg)
            continue

        if is_low_value(msg):
            removed += 1
            continue

        pruned.append(msg)

    return pruned, removed
