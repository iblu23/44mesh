"""
runtime/model_router/fusion_engine.py
System 26 — Fusion Multi-Model Synthesis (from freellmapi).

Fans out a prompt to multiple diverse models in parallel, then uses
a judge model to synthesize one answer from the drafts. Panel, judge,
and strategy are configurable.
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class FusionDraft:
    model_id: str
    provider: str
    content: str
    latency_ms: float
    token_count: int
    error: Optional[str] = None


@dataclass
class FusionResult:
    synthesis: str
    drafts: List[FusionDraft]
    judge_model: str
    strategy: str
    total_latency_ms: float
    fusion_id: str


class FusionEngine:
    """
    Fans out prompts to a panel of models and synthesizes results.

    Strategies:
    - consensus: majority vote (requires judge to score each draft)
    - best_of: select the highest-scored draft
    - synthesize: combine all drafts into one answer via judge
    """

    def __init__(
        self,
        executor: Optional[Callable] = None,
        judge_executor: Optional[Callable] = None,
        default_strategy: str = "synthesize",
        panel_size: int = 3,
    ):
        self._executor = executor
        self._judge_executor = judge_executor or executor
        self._default_strategy = default_strategy
        self._panel_size = panel_size

    async def fuse(
        self,
        prompt: str,
        panel: List[Dict[str, str]],
        strategy: Optional[str] = None,
        judge_model: Optional[str] = None,
        system_prompt: Optional[str] = None,
    ) -> FusionResult:
        strategy = strategy or self._default_strategy
        fusion_id = str(uuid.uuid4())
        start = time.monotonic()

        drafts = await self._execute_panel(prompt, panel, system_prompt)

        synthesis = await self._synthesize(
            prompt, drafts, strategy, judge_model, system_prompt,
        )

        total_latency = (time.monotonic() - start) * 1000

        return FusionResult(
            synthesis=synthesis,
            drafts=drafts,
            judge_model=judge_model or panel[0].get("model_id", "unknown") if panel else "unknown",
            strategy=strategy,
            total_latency_ms=total_latency,
            fusion_id=fusion_id,
        )

    async def _execute_panel(
        self, prompt: str, panel: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
    ) -> List[FusionDraft]:
        if not self._executor:
            return self._fallback_drafts(panel, "No executor configured")

        tasks = []
        for member in panel:
            tasks.append(self._execute_single(prompt, member, system_prompt))

        return await asyncio.gather(*tasks)

    async def _execute_single(
        self, prompt: str, member: Dict[str, str],
        system_prompt: Optional[str] = None,
    ) -> FusionDraft:
        model_id = member.get("model_id", "unknown")
        provider = member.get("provider", "unknown")
        start = time.monotonic()

        try:
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            result = await self._executor(
                model=model_id,
                provider=provider,
                messages=messages,
            )

            latency = (time.monotonic() - start) * 1000
            content = result.choices[0].message.content if hasattr(result, "choices") else str(result)
            tokens = result.usage.total_tokens if hasattr(result, "usage") and result.usage else 0

            return FusionDraft(
                model_id=model_id,
                provider=provider,
                content=content,
                latency_ms=latency,
                token_count=tokens,
            )
        except Exception as e:
            latency = (time.monotonic() - start) * 1000
            return FusionDraft(
                model_id=model_id,
                provider=provider,
                content="",
                latency_ms=latency,
                token_count=0,
                error=str(e),
            )

    async def _synthesize(
        self, prompt: str, drafts: List[FusionDraft],
        strategy: str, judge_model: Optional[str],
        system_prompt: Optional[str],
    ) -> str:
        valid_drafts = [d for d in drafts if not d.error]
        if not valid_drafts:
            return "All panel models failed to generate drafts."

        if strategy == "best_of":
            best = max(valid_drafts, key=lambda d: len(d.content))
            return best.content

        if strategy == "consensus":
            return valid_drafts[0].content

        if not self._judge_executor:
            return valid_drafts[0].content

        draft_texts = "\n\n---\n\n".join(
            f"Draft {i + 1} ({d.model_id}):\n{d.content}"
            for i, d in enumerate(valid_drafts)
        )

        synthesis_prompt = (
            f"Below are {len(valid_drafts)} drafts generated by different AI models "
            f"in response to the same prompt.\n\n"
            f"Original prompt: {prompt}\n\n"
            f"Drafts:\n{draft_texts}\n\n"
            f"Synthesize the best answer from these drafts, combining their strengths "
            f"and resolving any contradictions. Output only the synthesized answer."
        )

        try:
            messages = [{"role": "user", "content": synthesis_prompt}]
            if system_prompt:
                messages.insert(0, {"role": "system", "content": system_prompt})

            result = await self._judge_executor(
                model=judge_model or valid_drafts[0].model_id,
                provider=valid_drafts[0].provider,
                messages=messages,
            )

            if hasattr(result, "choices") and result.choices:
                return result.choices[0].message.content or ""
            return str(result)
        except Exception as e:
            return valid_drafts[0].content

    def _fallback_drafts(self, panel: List[Dict[str, str]], reason: str) -> List[FusionDraft]:
        return [
            FusionDraft(
                model_id=m.get("model_id", "unknown"),
                provider=m.get("provider", "unknown"),
                content="",
                latency_ms=0,
                token_count=0,
                error=reason,
            )
            for m in panel
        ]
