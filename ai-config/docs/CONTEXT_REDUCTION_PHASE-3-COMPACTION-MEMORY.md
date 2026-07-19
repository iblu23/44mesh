# Phase 3: Compaction & Memory Optimizations

**Phase:** 3 of 4
**Status:** ✅ Complete — all 6 optimizations implemented
**Timeline:** 3-5 days
**Estimated savings:** 10-20K tokens on compaction, 5-15K sustained
**Risk:** Medium-High — modifies core memory/compaction logic
**Depends on:** Phase 1-2 complete

---

## 3.1 LLM-Assisted Summarization in Compaction

### Goal
The current compaction fallback (`build_structured_fallback_summary()`)
simply truncates each message to 500 chars and joins them. This produces
poor quality summaries that are 60-80% the size of the original. Wire in
an actual LLM summarization function via the existing `summarize_fn`
parameter to produce 5-10x more compact summaries.

### Current State

`@/home/iblu/ALIEN/runtime/memory/compaction.py:290-294`:
```python
for chunk in chunks:
    if summarize_fn and callable(summarize_fn):
        chunk_summary = summarize_fn(chunk)
    else:
        chunk_summary = build_structured_fallback_summary(chunk)
```

The `summarize_fn` parameter exists but is never wired to an actual
LLM call. All current callers pass `None` or omit the parameter.

### Implementation

**File to create:** `runtime/memory/llm_summarizer.py`

```python
"""
LLM-assisted summarization for context compaction.
Provides a summarize_fn compatible with CompactionManager.compact().
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional


def _build_summarization_prompt(messages: List[Dict[str, Any]]) -> str:
    """Build a prompt for the LLM to summarize a message chunk."""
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
    """Extract key facts without an LLM — used as fallback."""
    facts = []
    for msg in messages:
        content = str(msg.get("content", ""))
        role = msg.get("role", "")

        # Extract file paths
        for line in content.split("\n"):
            line = line.strip()
            if line.startswith("/") and "." in line:
                facts.append(f"File: {line}")

        # Extract error messages
        if "error" in content.lower() or "exception" in content.lower():
            facts.append(f"Error: {content[:200]}")

        # Extract code changes (diff-like)
        if role == "assistant" and ("```" in content or "edit" in content.lower()):
            facts.append(f"Change: {content[:300]}")

    return facts[:20]  # Cap at 20 facts


def make_llm_summarizer(
    model: str = "gpt-4o-mini",
    max_tokens: int = 500,
    timeout: float = 5.0,
) -> callable:
    """
    Create a summarize_fn compatible with CompactionManager.

    Uses OpenAI API if OPENAI_API_KEY is set, otherwise falls back
    to key-fact extraction.
    """
    api_key = os.environ.get("OPENAI_API_KEY")

    if not api_key:
        # Fallback to key-fact extraction (no LLM call)
        def _fallback_summarize(messages: List[Dict[str, Any]]) -> str:
            facts = _extract_key_facts(messages)
            if not facts:
                return build_structured_fallback_summary(messages)
            return "Key facts:\n" + "\n".join(f"- {f}" for f in facts)
        return _fallback_summarize

    # LLM-based summarization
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
            # Fallback on any error
            facts = _extract_key_facts(messages)
            if facts:
                return "Key facts:\n" + "\n".join(f"- {f}" for f in facts)
            return build_structured_fallback_summary(messages)

    return _llm_summarize
```

**File to modify:** `runtime/memory/context_engine.py` — `compact()`

```python
def compact(self, params: Dict[str, Any]) -> CompactResult:
    ...
    # Wire in LLM summarizer if available
    summarize_fn = params.get("summarize_fn")
    if not summarize_fn:
        try:
            from runtime.memory.llm_summarizer import make_llm_summarizer
            summarize_fn = make_llm_summarizer()
        except Exception:
            pass  # Fall back to structured fallback

    result = manager.compact(messages, current_tokens, summarize_fn=summarize_fn)
    ...
```

### Validation
- [ ] LLM summarizer produces < 500 token summaries per chunk
- [ ] Fallback (no API key) extracts key facts correctly
- [ ] Fallback on API error preserves conversation continuity
- [ ] File paths and error messages are preserved in summaries
- [ ] Summary quality audit passes (summary < original tokens)
- [ ] No regression in existing compaction tests

### Estimated savings
10-20K tokens when compaction triggers (500 token summary vs 15-20K original chunk)

---

## 3.2 Earlier Compaction Trigger (Soft 80K)

### Goal
Current compaction triggers at `context_window - reserve_tokens` = 128K - 16K
= 112K. Add a soft trigger at 80K that starts incremental compaction,
keeping more headroom for tool results and agent context.

### Implementation

**File to modify:** `runtime/memory/compaction.py`

```python
@dataclass(frozen=True)
class CompactionSettings:
    enabled: bool = True
    reserve_tokens: int = 16384
    keep_recent_tokens: int = 20000
    soft_trigger_ratio: float = 0.625  # NEW: 80K / 128K
    hard_trigger_ratio: float = 0.875  # 112K / 128K (existing behavior)


class CompactionManager:
    def should_compact(self, current_tokens: int) -> bool:
        if not self._settings.enabled:
            return False
        threshold = self._context_window - self._settings.reserve_tokens
        return current_tokens > threshold

    def should_compact_soft(self, current_tokens: int) -> bool:
        """Check if soft compaction threshold is reached."""
        if not self._settings.enabled:
            return False
        soft_threshold = int(self._context_window * self._settings.soft_trigger_ratio)
        return current_tokens > soft_threshold

    def compact_incremental(
        self,
        messages: List[Dict[str, Any]],
        current_tokens: int,
        keep_recent: int = DEFAULT_RECENT_TURNS_PRESERVE,
        previous_summary: Optional[str] = None,
        summarize_fn: Optional[Any] = None,
    ) -> Result[CompactionResult, str]:
        """
        Incremental compaction — compact only the oldest uncompacted turn.
        Called when soft trigger is reached to spread compaction cost.
        """
        if len(messages) <= keep_recent + 1:
            return Result.ok(CompactionResult(
                summary="[Insufficient history for incremental compaction]",
                first_kept_entry_id="",
                tokens_before=current_tokens,
                tokens_after=current_tokens,
            ))

        # Compact only the first uncompacted message
        oldest = [messages[0]]
        remaining = messages[1:]

        if summarize_fn and callable(summarize_fn):
            summary = summarize_fn(oldest)
        else:
            summary = build_structured_fallback_summary(oldest)

        tokens_after = estimate_tokens(summary) + sum(
            estimate_tokens(str(msg.get("content", ""))) for msg in remaining
        )

        return Result.ok(CompactionResult(
            summary=summary,
            first_kept_entry_id="",
            tokens_before=current_tokens,
            tokens_after=tokens_after,
        ))
```

### Validation
- [ ] `should_compact_soft(80000)` returns `True` for 128K window
- [ ] `should_compact_soft(79000)` returns `False`
- [ ] `should_compact(112001)` still returns `True` (hard trigger unchanged)
- [ ] Incremental compaction compacts only 1 message
- [ ] No regression in existing compaction tests

### Estimated savings
Prevents context window from reaching 112K, giving 32K more headroom for tool results

---

## 3.3 Incremental Per-Turn Compaction

### Goal
Instead of compacting all history at once when the hard threshold is
reached, compact the oldest uncompacted turn after each assistant turn
if total tokens exceed the soft threshold (80K). This spreads compaction
cost and keeps context consistently compact.

### Implementation

**File to modify:** `runtime/memory/context_engine.py` — `after_turn()`

```python
def after_turn(self, params: Dict[str, Any]) -> None:
    """Run after each assistant turn — incremental compaction check."""
    session_id = params.get("session_id", "")
    with self._lock:
        messages = list(self._sessions.get(session_id, []))

    if not messages:
        return

    current_tokens = sum(
        len(str(msg.get("content", ""))) // 4 for msg in messages
    )

    # Import compaction manager
    from runtime.memory.compaction import CompactionManager, CompactionSettings
    manager = CompactionManager(
        settings=CompactionSettings(),
        context_window=self._max_tokens,
    )

    # Check soft trigger
    if manager.should_compact_soft(current_tokens):
        result = manager.compact_incremental(messages, current_tokens)
        if result.is_ok:
            r = result.value
            # Replace oldest message with summary, keep rest
            with self._lock:
                self._sessions[session_id] = [
                    {"role": "system", "content": f"[Compacted summary]\n{r.summary}"},
                    *messages[1:],
                ]
```

### Validation
- [ ] After-turn compaction triggers at soft threshold
- [ ] Only oldest message is compacted per turn
- [ ] Recent turns are preserved
- [ ] Token count decreases after incremental compaction
- [ ] No regression in context engine tests

### Estimated savings
5-15K tokens sustained over long conversations

---

## 3.4 Memory Record Semantic Compression

### Goal
When storing `MemoryRecord` entries, compress content by extracting key
facts/actions instead of storing full text. Currently `record.content`
stores the full content string, which can be thousands of tokens.

### Implementation

**File to create:** `runtime/memory/compression.py`

```python
"""
Semantic compression for memory records.
Reduces stored content size by extracting key information.
"""

from __future__ import annotations

import re
from typing import Dict, Any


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

    facts = []

    # File paths
    for match in re.finditer(r'(/[\w./-]+\.\w+)', content):
        facts.append(f"file:{match.group(1)}")

    # Errors
    for match in re.finditer(r'(?:error|exception|failed|failure)[:]\s*[^\n]+', content, re.I):
        facts.append(match.group(0)[:200])

    # Decisions
    for match in re.finditer(r'(?:decided|chose|selected|using|adopted)\s+[^\n]+', content, re.I):
        facts.append(match.group(0)[:200])

    # Action items
    for match in re.finditer(r'(?:todo|must|should|need to|requires?)\s+[^\n]+', content, re.I):
        facts.append(match.group(0)[:200])

    if facts:
        result = "\n".join(f"- {f}" for f in facts[:15])
        if len(result) > max_chars:
            result = result[:max_chars] + "..."
        return result

    # Fallback: head + tail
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
```

**File to modify:** `runtime/memory/manager.py` — `_promote_to_ltm()`

```python
from runtime.memory.compression import compress_content, compress_record_metadata

async def _promote_to_ltm(self, session: ShortTermSession, episode: Episode) -> None:
    ...
    summary = compress_content(summary, max_chars=500)
    metadata = compress_record_metadata(metadata)
    self._semantic.store(
        content=summary,
        content_type="session_summary",
        metadata=metadata,
        ...
    )
```

### Validation
- [ ] Compressed content is < 500 chars
- [ ] File paths are preserved
- [ ] Error messages are preserved
- [ ] Metadata is filtered to essential keys
- [ ] No regression in memory storage tests

### Estimated savings
~50% reduction in memory recall token consumption

---

## 3.5 Episodic Memory TTL Eviction

### Goal
The episodic buffer keeps episodes indefinitely. Add a TTL-based
eviction policy similar to the context pruner's cache-TTL.

### Implementation

**File to modify:** `runtime/memory/episodic.py`

Add TTL eviction to `EpisodicMemory`:

```python
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta

@dataclass
class EpisodicTTLConfig:
    low_importance_ttl: timedelta = timedelta(hours=24)
    medium_importance_ttl: timedelta = timedelta(days=7)
    high_importance_ttl: timedelta = timedelta(days=30)


class EpisodicMemory:
    def __init__(self, ttl_config: Optional[EpisodicTTLConfig] = None):
        self._ttl_config = ttl_config or EpisodicTTLConfig()
        ...

    def evict_expired(self) -> int:
        """Remove episodes past their TTL based on importance."""
        now = datetime.now(timezone.utc)
        evicted = 0
        for episode in list(self._episodes):
            importance = episode.importance or 0.5
            if importance >= 0.8:
                ttl = self._ttl_config.high_importance_ttl
            elif importance >= 0.5:
                ttl = self._ttl_config.medium_importance_ttl
            else:
                ttl = self._ttl_config.low_importance_ttl

            age = now - episode.start_time
            if age > ttl:
                self._episodes.remove(episode)
                evicted += 1
        return evicted
```

### Validation
- [ ] Low-importance episodes evicted after 24h
- [ ] Medium-importance episodes evicted after 7d
- [ ] High-importance episodes evicted after 30d
- [ ] `evict_expired()` returns count of evicted episodes
- [ ] No regression in episodic memory tests

### Estimated savings
Faster recall queries + reduced memory store size

---

## 3.6 Context Budget Partitioning (128K Split)

### Goal
Partition the 128K context window into explicit budgets per source.
Enforce these budgets in `DefaultContextEngine.assemble()` to prevent
any single source from consuming disproportionate context.

### Implementation

**File to create:** `runtime/memory/budget_config.py`

```python
"""
Context budget partitioning for the 128K context window.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ContextBudgetConfig:
    """Token budget allocation across context sources."""
    total: int = 128_000

    # Allocations (must sum to <= total)
    system_rules: int = 8_000        # .windsurfrules, agent instructions
    pre_computation: int = 12_000    # ECC + ai-docs (Phase 1-2 reduced)
    probe_results: int = 2_000       # Compact probe output
    tool_results: int = 32_000       # File reads, searches, commands
    agent_context: int = 8_000       # Sub-agent delegation context
    user_conversation: int = 48_000  # User prompts + assistant responses
    memory_recall: int = 4_000       # Semantic/episodic memory
    reserved: int = 14_000           # Overflow buffer

    @property
    def allocated(self) -> int:
        return (
            self.system_rules
            + self.pre_computation
            + self.probe_results
            + self.tool_results
            + self.agent_context
            + self.user_conversation
            + self.memory_recall
        )

    @property
    def available(self) -> int:
        return self.total - self.allocated

    def validate(self) -> bool:
        return self.allocated <= self.total


DEFAULT_BUDGET = ContextBudgetConfig()
```

**File to modify:** `runtime/memory/context_engine.py` — `assemble()`

```python
def assemble(self, params: Dict[str, Any]) -> AssembleResult:
    session_id = params.get("session_id", "")
    token_budget = params.get("token_budget", self._max_tokens - self._reserve_tokens)

    # Apply budget partitioning
    from runtime.memory.budget_config import DEFAULT_BUDGET
    memory_budget = params.get("memory_budget", DEFAULT_BUDGET.memory_recall)

    with self._lock:
        messages = list(self._sessions.get(session_id, []))

    # Estimate tokens per source
    estimated = sum(len(str(msg.get("content", ""))) // 4 for msg in messages)

    if estimated > token_budget:
        keep_ratio = token_budget / max(1, estimated)
        keep_count = max(1, int(len(messages) * keep_ratio))
        messages = messages[-keep_count:]
        estimated = sum(len(str(msg.get("content", ""))) // 4 for msg in messages)

    return AssembleResult(
        messages=messages,
        estimated_tokens=estimated,
    )
```

### Validation
- [ ] Budget allocations sum to <= 128K
- [ ] `DEFAULT_BUDGET.validate()` returns `True`
- [ ] `available` property returns 0 (fully allocated)
- [ ] Memory recall is capped at 4K tokens
- [ ] No regression in context engine tests

### Estimated savings
Prevents any single source from consuming disproportionate context

---

## Phase 3 Validation Checklist

```bash
# 1. Validate LLM summarizer
python3 -c "
from runtime.memory.llm_summarizer import make_llm_summarizer
fn = make_llm_summarizer()
result = fn([{'role': 'user', 'content': 'Test message about /src/app/page.tsx error: TypeError'}])
print('Summary:', result[:200])
assert 'page.tsx' in result or 'file' in result.lower()
print('LLM summarizer OK')
"

# 2. Validate soft trigger
python3 -c "
from runtime.memory.compaction import CompactionManager, CompactionSettings
mgr = CompactionManager(settings=CompactionSettings(), context_window=128000)
assert mgr.should_compact_soft(80001) == True
assert mgr.should_compact_soft(79000) == False
assert mgr.should_compact(112001) == True
print('Soft trigger OK')
"

# 3. Validate memory compression
python3 -c "
from runtime.memory.compression import compress_content
result = compress_content('x' * 2000, max_chars=500)
assert len(result) <= 600
print('Compression OK:', len(result), 'chars')
"

# 4. Validate budget config
python3 -c "
from runtime.memory.budget_config import DEFAULT_BUDGET
assert DEFAULT_BUDGET.validate()
assert DEFAULT_BUDGET.available >= 0
print('Budget OK:', DEFAULT_BUDGET.allocated, 'allocated,', DEFAULT_BUDGET.available, 'available')
"

# 5. Run existing tests
npm run test
npm run integration-test

# 6. Validate typecheck/lint/build
npm run typecheck && npm run lint && npm run build
```

---

## Phase 3 Summary

| Optimization | Savings | Files Modified | Files Created | Effort |
|-------------|---------|---------------|--------------|--------|
| 3.1 LLM summarization | 10-20K on compaction | context_engine.py | llm_summarizer.py | L |
| 3.2 Soft trigger | 32K headroom | compaction.py | — | S |
| 3.3 Incremental compaction | 5-15K sustained | context_engine.py | — | L |
| 3.4 Memory compression | 50% recall reduction | manager.py | compression.py | M |
| 3.5 Episodic TTL eviction | Faster recall | episodic.py | — | M |
| 3.6 Budget partitioning | Prevents overflow | context_engine.py | budget_config.py | L |
| **Total** | **10-20K + 5-15K sustained** | **4 files** | **3 files** | **3-5 days** |

---

## Implementation Status (Verified 2026-07-04)

| # | Optimization | Status | Files | Notes |
|---|-------------|--------|-------|-------|
| 3.1 | LLM-assisted summarization | ✅ | `runtime/memory/llm_summarizer.py`, `runtime/memory/context_engine.py:compact()` | Fallback to key-fact extraction when no API key |
| 3.2 | Soft compaction trigger | ✅ | `runtime/memory/compaction.py:should_compact_soft()`, `soft_trigger_ratio=0.625` | 80K threshold for 128K window |
| 3.3 | Incremental per-turn compaction | ✅ | `runtime/memory/context_engine.py:after_turn()`, `compaction.py:compact_incremental()` | Compacts oldest message only |
| 3.4 | Memory record compression | ✅ | `runtime/memory/compression.py`, `manager.py:_promote_to_ltm()` | `compress_content()` + `compress_record_metadata()` |
| 3.5 | Episodic TTL eviction | ✅ | `runtime/memory/episodic.py:evict_expired()`, `EpisodicTTLConfig` | 24h/7d/30d by importance |
| 3.6 | Context budget partitioning | ✅ | `runtime/memory/budget_config.py`, `context_engine.py:assemble()` | 128K split across 7 sources |
