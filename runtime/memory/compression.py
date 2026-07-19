"""
Semantic compression for memory records.
Reduces stored content size by extracting key information.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List


def compress_content(content: str, max_chars: int = 500) -> str:
    """
    Compress memory content to key facts.

    Strategy:
    1. Extract file paths (lines starting with /)
    2. Extract error messages
    3. Extract decisions (lines with 'decided', 'chose', 'selected')
    4. Extract action items (lines with 'todo', 'must', 'should', 'need')
    5. Fallback: first + last 200 chars with middle truncation
    """
    if len(content) <= max_chars:
        return content

    facts: List[str] = []

    for match in re.finditer(r'(/[\w./-]+\.\w+)', content):
        facts.append(f"file:{match.group(1)}")

    for match in re.finditer(r'(?:error|exception|failed|failure)[:]\s*[^\n]+', content, re.I):
        facts.append(match.group(0)[:200])

    for match in re.finditer(r'(?:decided|chose|selected|using|adopted)\s+[^\n]+', content, re.I):
        facts.append(match.group(0)[:200])

    for match in re.finditer(r'(?:todo|must|should|need to|requires?)\s+[^\n]+', content, re.I):
        facts.append(match.group(0)[:200])

    if facts:
        result = "\n".join(f"- {f}" for f in facts[:15])
        if len(result) > max_chars:
            result = result[:max_chars] + "..."
        return result

    head = content[:max_chars // 2]
    tail = content[-(max_chars // 2):]
    return f"{head}\n[...compressed...]\n{tail}"


def compress_record_metadata(metadata: Dict[str, Any]) -> Dict[str, Any]:
    """Compress metadata by removing redundant fields."""
    keep_keys = {
        "session_id", "correlation_id", "outcome",
        "content_type", "importance", "tags",
        "read_files", "modified_files",
    }
    return {k: v for k, v in metadata.items() if k in keep_keys}
