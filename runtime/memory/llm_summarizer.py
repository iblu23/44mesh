"""
LLM-assisted summarization for context compaction.
Provides a summarize_fn compatible with CompactionManager.compact().
"""

from __future__ import annotations

import os
from typing import Any, Callable, Dict, List


def _build_summarization_prompt(messages: List[Dict[str, Any]]) -> str:
    conversation = []
    for msg in messages:
        role = msg.get("role", "unknown")
        content = str(msg.get("content", ""))[:2000]
        conversation.append(f"[{role}] {content}")

    return (
        "Summarize the following conversation chunk concisely. "
        "Preserve: file paths, code decisions, error messages, "
        "and action items. Remove: pleasantries, status updates, "
        "and redundant context.\n\n"
        + "\n".join(conversation)
    )


def _extract_key_facts(messages: List[Dict[str, Any]]) -> List[str]:
    facts: List[str] = []
    for msg in messages:
        content = str(msg.get("content", ""))
        role = msg.get("role", "")

        for line in content.split("\n"):
            line = line.strip()
            if line.startswith("/") and "." in line:
                facts.append(f"File: {line}")

        if "error" in content.lower() or "exception" in content.lower():
            facts.append(f"Error: {content[:200]}")

        if role == "assistant" and ("```" in content or "edit" in content.lower()):
            facts.append(f"Change: {content[:300]}")

    return facts[:20]


def make_llm_summarizer(
    model: str = "gpt-4o-mini",
    max_tokens: int = 500,
    timeout: float = 5.0,
) -> Callable[[List[Dict[str, Any]]], str]:
    """
    Create a summarize_fn compatible with CompactionManager.

    Uses OpenAI API if OPENAI_API_KEY is set, otherwise falls back
    to key-fact extraction.
    """
    from runtime.memory.compaction import build_structured_fallback_summary

    api_key = os.environ.get("OPENAI_API_KEY")

    if not api_key:
        def _fallback_summarize(messages: List[Dict[str, Any]]) -> str:
            facts = _extract_key_facts(messages)
            if not facts:
                return build_structured_fallback_summary(messages)
            return "Key facts:\n" + "\n".join(f"- {f}" for f in facts)
        return _fallback_summarize

    import openai

    client = openai.OpenAI(api_key=api_key)

    def _llm_summarize(messages: List[Dict[str, Any]]) -> str:
        prompt = _build_summarization_prompt(messages)
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                timeout=timeout,
            )
            return response.choices[0].message.content or ""
        except Exception:
            facts = _extract_key_facts(messages)
            if facts:
                return "Key facts:\n" + "\n".join(f"- {f}" for f in facts)
            return build_structured_fallback_summary(messages)

    return _llm_summarize
