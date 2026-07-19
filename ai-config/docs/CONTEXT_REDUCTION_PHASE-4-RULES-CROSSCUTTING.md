# Phase 4: Rule Deduplication & Cross-Cutting Optimizations

**Phase:** 4 of 4
**Status:** ✅ Complete — all 9 optimizations implemented
**Timeline:** 2-3 days
**Estimated savings:** 10-30K tokens/turn
**Risk:** Medium — touches rule files and IDE adapter configs
**Depends on:** Phase 1-3 complete

---

## 4.1 Rule File Consolidation

### Goal
The `.windsurfrules`, user memory rules, `.devin/rules/*.md` (25+ files),
`.github/copilot-instructions.md`, and `AGENTS.md` contain overlapping
content from the 31-system mesh contract. Create a single canonical
compact rules file and have all adapters reference it by path rather
than embedding duplicate content.

### Current State

| Source | Lines | Overlap |
|--------|-------|---------|
| `.windsurfrules` (system prompt) | ~200 | 80% overlap with ECC + copilot-instructions |
| `.devin/rules/*.md` (25 files) | ~3000 | 60% overlap with each other and ECC |
| `.github/copilot-instructions.md` | ~400 | 90% overlap with ECC |
| `AGENTS.md` | ~200 | 70% overlap with ECC |
| User memory rules | ~500 | 50% overlap with .windsurfrules |

**Total redundant context:** ~15-20K tokens per turn from overlapping rules.

### Implementation

**File to create:** `ai-config/CANONICAL_RULES.md` (~300 lines, ~4K tokens)

This is the single source of truth for all IDE adapters:

```markdown
# ALIEN Canonical Rules — Single Source of Truth

## Stack (DO NOT CHANGE)
[Same as ECC essence — stack table only]

## Architecture Rules
- App Router only (src/app)
- Server Components by default
- Client Components only when necessary
- Small components, reusable hooks/services
- Follow existing patterns

## Database Rules
- Source: src/db/schema.ts + drizzle.config.ts
- Idempotent SQL, guarded ALTERs
- Never use Prisma or additional ORM

## API Rules
- Next APIs: src/app/api/**/route.ts
- Use lib/withErrorHandling.ts
- Use lib/logger.ts
- Return { success, data?, error? }

## Security (CRITICAL)
- Validate inputs, sanitize outputs
- Redact PII in logs
- Preserve security headers
- Enforce least privilege
- Follow GDPR/HIPAA rules

## Performance
- Lighthouse ≥ 90, load < 2s
- Minimize client JS
- Lazy load heavy components
- Use SSR/ISR and caching

## i18n
- next-intl, locales: pl, en, de
- Never hardcode user-facing strings

## Theme
- Source: src/data/themePresets.ts
- Safari-safe rgba(var(--token-rgb), alpha)

## 31-System Mesh
- Always-on, semantic routing
- 8 parallel agents mandatory
- 7-phase pipeline: Analyze→Prune→Upgrade→Optimize→Validate→Polish→Growth
- Pre-computation: read context files before any action
- Probe: run ALIEN.py --task on every prompt
- Task summary: emit at end of every turn

## Non-Negotiables
Medical safety · DESIGN.md · Security/GDPR
❌ NEVER: Prisma, second ORM, Pages Router, legacy Vite expansion
```

**Files to modify (reference instead of embed):**

| File | Change |
|------|--------|
| `.windsurfrules` | Replace full content with `See ai-config/CANONICAL_RULES.md` + stack-specific overrides only |
| `.github/copilot-instructions.md` | Replace with `See ai-config/CANONICAL_RULES.md` + Copilot-specific routing |
| `AGENTS.md` | Replace with `See ai-config/CANONICAL_RULES.md` + agent-specific paths |
| `.devin/rules/000-alien-cursor-orchestrator-contract.md` | Replace with reference to canonical + Devin-specific workflow |

### Validation
- [ ] `CANONICAL_RULES.md` is < 300 lines
- [ ] All stack constraints preserved
- [ ] All non-negotiables preserved
- [ ] Each adapter file references canonical instead of embedding
- [ ] `npm run ai-config:sync` propagates correctly
- [ ] Each IDE adapter (Cursor, Copilot, Kilocode, Windsurf) still loads rules

### Estimated savings
3-5K tokens/turn from deduplicated rules

---

## 4.2 Semantic Rule Deduplication

### Goal
Beyond file-level consolidation, identify and remove semantic duplication
within the remaining rule content. Many rules restate the same constraint
in different wording across sections.

### Implementation

**Audit and deduplicate these common patterns:**

| Duplicated Concept | Found In | Action |
|-------------------|----------|--------|
| "Never use Prisma" | .windsurfrules, AGENTS.md, ECC, copilot-instructions, 5 .devin/rules | Keep in canonical only |
| "TypeScript strict, no any" | .windsurfrules, AGENTS.md, ECC, alien-coding-style.md | Keep in canonical only |
| "Use lib/withErrorHandling.ts" | .windsurfrules, AGENTS.md, ECC, alien-security-api.md | Keep in canonical only |
| "WCAG AAA" | .windsurfrules, ECC, alien-mode-design.md, alien-security-guidelines.md | Keep in canonical only |
| "8 parallel agents mandatory" | .windsurfrules, alien-agent-orchestration.md, copilot-instructions, ECC | Keep in canonical only |
| "Pre-computation protocol" | .windsurfrules, use-alien.md, copilot-instructions, ECC | Keep in use-alien.md only |
| "7-phase pipeline" | .windsurfrules, ECC, copilot-instructions, AGENTS.md | Keep in canonical only |

**Process:**
1. Search each rule file for the duplicated concepts
2. Remove from all files except the canonical reference
3. Add a `See: ai-config/CANONICAL_RULES.md#section` cross-reference
4. Run `npm run ai-config:sync` to propagate

### Validation
- [ ] Each concept appears in exactly one file
- [ ] Cross-references point to canonical
- [ ] No rule content lost (grep for key phrases)
- [ ] `npm run rules:check` passes

### Estimated savings
5-10K tokens/turn from semantic deduplication

---

## 4.3 Context Budget Tracker

### Goal
Implement a real-time token budget tracker that monitors usage across
all context sources and warns when approaching 80% capacity. This
prevents silent context overflow and enables proactive compaction.

### Implementation

**File to create:** `runtime/memory/budget_tracker.py`

```python
"""
Real-time context budget tracker.
Monitors token usage across context sources and triggers warnings.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Dict, Optional
from runtime.memory.budget_config import ContextBudgetConfig, DEFAULT_BUDGET


@dataclass
class BudgetUsage:
    source: str
    allocated: int
    used: int

    @property
    def utilization(self) -> float:
        return self.used / max(1, self.allocated)

    @property
    def is_over_budget(self) -> bool:
        return self.used > self.allocated

    @property
    def is_near_limit(self) -> bool:
        return self.utilization > 0.8


class ContextBudgetTracker:
    """
    Tracks real-time token usage per context source.
    Thread-safe. Issues warnings at 80% and alerts at 100%.
    """

    def __init__(self, config: Optional[ContextBudgetConfig] = None):
        self._config = config or DEFAULT_BUDGET
        self._lock = threading.RLock()
        self._usage: Dict[str, int] = {
            "system_rules": 0,
            "pre_computation": 0,
            "probe_results": 0,
            "tool_results": 0,
            "agent_context": 0,
            "user_conversation": 0,
            "memory_recall": 0,
        }

    def record(self, source: str, tokens: int) -> None:
        with self._lock:
            self._usage[source] = self._usage.get(source, 0) + tokens

    def reset(self, source: Optional[str] = None) -> None:
        with self._lock:
            if source:
                self._usage[source] = 0
            else:
                for k in self._usage:
                    self._usage[k] = 0

    def get_usage(self) -> Dict[str, BudgetUsage]:
        with self._lock:
            return {
                source: BudgetUsage(
                    source=source,
                    allocated=getattr(self._config, source, 0),
                    used=used,
                )
                for source, used in self._usage.items()
            }

    def get_total_used(self) -> int:
        with self._lock:
            return sum(self._usage.values())

    def get_total_utilization(self) -> float:
        return self.get_total_used() / max(1, self._config.total)

    def get_warnings(self) -> list[str]:
        warnings = []
        for source, usage in self.get_usage().items():
            if usage.is_over_budget:
                warnings.append(f"OVER BUDGET: {source} using {usage.used}/{usage.allocated} tokens")
            elif usage.is_near_limit:
                warnings.append(f"NEAR LIMIT: {source} at {usage.utilization:.0%} ({usage.used}/{usage.allocated})")
        return warnings

    def should_trigger_compaction(self) -> bool:
        return self.get_total_utilization() > 0.625  # 80K / 128K
```

### Validation
- [ ] Tracker records usage per source
- [ ] Warnings trigger at 80% per source
- [ | Over-budget alerts trigger at 100%
- [ ] `should_trigger_compaction()` returns True at 80K total
- [ ] Thread-safe (concurrent record calls don't corrupt state)

### Estimated savings
Prevents silent context overflow; enables proactive compaction

---

## 4.4 Tool Result Deduplication

### Goal
When the same file is read multiple times (by the agent or by parallel
sub-agents), keep only the most recent read result. The context pruner
handles staleness via TTL but doesn't deduplicate identical content
from concurrent reads.

### Implementation

**File to modify:** `runtime/memory/context_pruner.py`

Add deduplication before pruning:

```python
class ContextPruner:
    def __init__(self, settings=None):
        ...
        self._dedup_enabled = True

    def deduplicate_tool_results(
        self,
        messages: List[Dict[str, Any]],
    ) -> Tuple[List[Dict[str, Any]], int]:
        """
        Remove duplicate tool results (same tool + same content hash).
        Keep only the most recent occurrence.
        """
        if not self._dedup_enabled:
            return messages, 0

        seen = {}  # content_hash -> index
        deduped = []
        removed = 0

        for msg in messages:
            if msg.get("role") in ("tool_result", "tool"):
                content = str(msg.get("content", ""))
                tool_name = msg.get("tool_name", "")
                content_hash = hash(f"{tool_name}:{content[:500]}")

                if content_hash in seen:
                    removed += 1
                    continue  # Skip duplicate
                seen[content_hash] = len(deduped)

            deduped.append(msg)

        return deduped, removed

    def prune(self, messages, now_ms=None):
        # Deduplicate first, then prune
        messages, dedup_count = self.deduplicate_tool_results(messages)
        # Then proceed with existing TTL-based pruning
        result = super().prune(messages, now_ms)  # existing logic
        ...
```

### Validation
- [ ] Duplicate tool results are removed
- [ ] Most recent occurrence is kept
- [ ] Dedup count is tracked
- [ ] Non-tool messages are not affected
- [ ] No regression in pruning tests

### Estimated savings
2-10K tokens when multiple agents read the same files

---

## 4.5 Context-Aware File Search

### Goal
Instead of `code_search` returning full file contents, return only file
paths + line ranges + relevance scores. The agent then reads only the
specific lines needed.

### Implementation

This is primarily a workflow/prompt change rather than a code change.

**File to modify:** `.devin/workflows/use-alien.md` — Step 4

```markdown
4. **Proceed with the task** using the mesh:

   **File search optimization:**
   - Use `code_search` and `grep_search` to find relevant files and line
     ranges
   - Do NOT read full files from search results — use `read_file` with
     `offset` and `limit` to read only the relevant line ranges
   - For files > 200 lines, always specify offset + limit
   - For files < 200 lines, full read is acceptable
   - This prevents search results from flooding the context window
```

### Validation
- [ ] Agent reads only relevant line ranges from search results
- [ ] Full file reads are limited to small files or explicit need
- [ ] No decrease in code quality or accuracy

### Estimated savings
5-15K tokens per search

---

## 4.6 Conversation History Pruning

### Goal
For long conversations, prune intermediate assistant responses that
contain only status updates ("Reading file...", "Running probe...",
"Searching for...") and keep only substantive responses. This is
real-time pruning of low-value turns, different from compaction.

### Implementation

**File to create:** `runtime/memory/conversation_pruner.py`

```python
"""
Real-time conversation history pruning.
Removes low-value intermediate turns to reduce context window usage.
"""

from __future__ import annotations
import re
from typing import List, Dict, Any, Tuple


LOW_VALUE_PATTERNS = [
    re.compile(r'^(Reading|Searching|Running|Loading|Checking|Analyzing)\b', re.I),
    re.compile(r'^(Let me|I\'ll|I will|Now let|Next, let)\b', re.I),
    re.compile(r'^\s*(\$|`|>)', re.I),  # Command echoes
    re.compile(r'^\s*(OK|Done|Success|Complete)\s*$', re.I),
]

SUBSTANTIVE_MIN_CHARS = 100  # Messages shorter than this are candidates


def is_low_value(message: Dict[str, Any]) -> bool:
    """Check if a message is low-value and can be pruned."""
    role = message.get("role", "")
    content = str(message.get("content", "")).strip()

    if role != "assistant":
        return False

    if len(content) < SUBSTANTIVE_MIN_CHARS:
        return True

    first_line = content.split("\n")[0].strip()
    for pattern in LOW_VALUE_PATTERNS:
        if pattern.match(first_line):
            # Check if the rest is substantive
            rest = content[len(first_line):].strip()
            if len(rest) < SUBSTANTIVE_MIN_CHARS:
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
    pruned = []
    removed = 0

    for i, msg in enumerate(messages):
        if i >= preserve_from:
            pruned.append(msg)
            continue

        role = msg.get("role", "")
        content = str(msg.get("content", ""))

        # Always keep user messages and tool results
        if role in ("user", "tool_result", "tool", "system"):
            pruned.append(msg)
            continue

        # Keep assistant messages with code blocks or file paths
        if "```" in content or "/" in content and ".ts" in content or ".tsx" in content:
            pruned.append(msg)
            continue

        # Prune low-value assistant messages
        if is_low_value(msg):
            removed += 1
            continue

        pruned.append(msg)

    return pruned, removed
```

### Validation
- [ ] Low-value status messages are pruned
- [ ] User messages are never pruned
- [ ] Tool results are never pruned
- [ ] Recent N turns are always preserved
- [ ] Messages with code blocks are preserved
- [ ] Prune count is tracked

### Estimated savings
2-5K tokens in long conversations

---

## 4.7 Agent Delegation Context Isolation

### Goal
When delegating to sub-agents via `WorkItem`, pass only the minimal
context needed. Add a `context_budget` field to `WorkItem` and pass
only task-relevant context.

### Implementation

**File to modify:** `core/agent_core.py` — `WorkItem`

```python
@dataclass
class WorkItem:
    task_id: str
    description: str
    skill_ids: List[str]
    risk_level: RiskLevel = RiskLevel.LOW
    context_budget: int = 2000  # NEW: max tokens of context to pass
    context_filter: Optional[str] = None  # NEW: filter key for relevant context
```

**File to modify:** `core/tool_orchestrator.py` — delegation logic

When dispatching a `WorkItem`, filter the conversation context to only
include messages relevant to the task:

```python
def _filter_context_for_delegation(
    messages: List[Dict[str, Any]],
    work_item: WorkItem,
) -> List[Dict[str, Any]]:
    """Filter conversation context to fit within WorkItem.context_budget."""
    if work_item.context_budget <= 0:
        return []

    # Include only messages that mention the task keywords
    keywords = set(work_item.description.lower().split())
    filtered = []
    total_tokens = 0

    for msg in messages[-10:]:  # Last 10 messages max
        content = str(msg.get("content", "")).lower()
        if any(kw in content for kw in keywords):
            msg_tokens = len(str(msg.get("content", ""))) // 4
            if total_tokens + msg_tokens > work_item.context_budget:
                break
            filtered.append(msg)
            total_tokens += msg_tokens

    return filtered
```

### Validation
- [ ] Delegated agents receive filtered context within budget
- [ ] Context filter includes relevant messages only
- [ ] Default budget is 2000 tokens per delegation
- [ ] No regression in sub-agent orchestration tests

### Estimated savings
4-8K tokens per delegation (across 4 agents: 16-32K total)

---

## 4.8 Pre-computation File Merging (Indexed)

### Goal
Merge the 6 pre-computation files into a single indexed file with
section anchors. The agent reads only relevant sections based on
task type. This eliminates file-open overhead and allows partial reads.

### Implementation

**File to create:** `ai-config/PRE_COMPUTATION_INDEXED.md`

Structure with HTML anchors:

```markdown
# Pre-Computation Index

## [STACK] Stack Constraints
[Content from ECC essence — stack table]

## [MESH] 31-System Mesh
[Content from ECC essence — cluster topology]

## [ARCH] Architecture
[Content from architecture.md — first 200 lines]

## [FILEMAP] File Map
[Content from file-map.md — first 100 lines]

## [ROADMAP] Roadmap
[Content from roadmap.md — first 100 lines]

## [NEXT] Next Steps
[Content from NEXT_STEPS.md — first 100 lines]

## [SECURITY] Security Architecture
[Content from architecture.md — security section]

## [SEO] SEO Infrastructure
[Content from architecture.md — SEO sections]

## [DESIGN] Design System
[Content from DESIGN.md — token table + GlassPanel layers]
```

**Usage in workflow:**

```markdown
0. **Pre-computation — indexed read:**
   Read `ai-config/PRE_COMPUTATION_INDEXED.md` with offset/limit
   targeting only the sections relevant to the task type:

   | Task Type | Sections to Read | Est. Lines |
   |-----------|-----------------|------------|
   | bugfix | STACK, MESH, ARCH, FILEMAP, NEXT | ~300 |
   | feature | STACK, MESH, ARCH, ROADMAP, NEXT | ~300 |
   | security | STACK, MESH, SECURITY, NEXT | ~200 |
   | design | STACK, MESH, DESIGN, FILEMAP | ~250 |
   | default | STACK, MESH, ARCH, NEXT | ~250 |
```

### Validation
- [ ] Indexed file has all sections with anchors
- [ ] Agent reads only relevant sections per task type
- [ ] Total read is < 300 lines per task type
- [ ] No critical information lost
- [ ] `npm run ai-config:sync` propagates

### Estimated savings
3-5K tokens/turn (reading 250-300 lines vs 3500+ lines full)

---

## 4.9 Probe Output Diff Mode

### Goal
On consecutive turns with the same task type, output only the diff
from the previous probe (changed skills, changed agent assignments,
newly failed subsystems). Full output only on first turn or explicit
request.

### Implementation

**File to modify:** `ALIEN.py` — `run_cursor_mesh_probe()`

```python
def run_cursor_mesh_probe(
    user_prompt: str,
    workspace_path: str = "",
    compact: bool = True,
    diff_from: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    ...
    result = ...  # existing probe logic

    if diff_from:
        result = _diff_probe_output(diff_from, result)

    return result


def _diff_probe_output(
    previous: Dict[str, Any],
    current: Dict[str, Any],
) -> Dict[str, Any]:
    """Return only changes from previous probe."""
    diff = {
        "mode": "diff",
        "changed_skills": [],
        "changed_agents": [],
        "newly_failed": [],
        "recovered": [],
        "context_preload_changed": False,
    }

    # Compare skills
    prev_skills = {s["id"]: s["score"] for s in previous.get("subsystem_2_skills", [])}
    curr_skills = {s["id"]: s["score"] for s in current.get("subsystem_2_skills", [])}
    for sid, score in curr_skills.items():
        if sid not in prev_skills or abs(prev_skills[sid] - score) > 0.1:
            diff["changed_skills"].append({"id": sid, "score": score})

    # Compare agents
    prev_agents = set(previous.get("subsystem_3_assignments", []))
    curr_agents = set(current.get("subsystem_3_assignments", []))
    diff["changed_agents"] = list(curr_agents - prev_agents)

    # Compare subsystem availability
    for key in current:
        if key.startswith("subsystem_") and isinstance(current[key], dict):
            prev_val = previous.get(key, {}).get("available")
            curr_val = current[key].get("available")
            if prev_val != curr_val:
                if curr_val is False:
                    diff["newly_failed"].append(key)
                else:
                    diff["recovered"].append(key)

    # Compare context preload
    diff["context_preload_changed"] = (
        previous.get("context_preload", {}).get("all_loaded")
        != current.get("context_preload", {}).get("all_loaded")
    )

    return diff
```

### Validation
- [ ] Diff output is < 50 lines when nothing changed
- [ ] Changed skills are detected (score delta > 0.1)
- [ ] Changed agents are detected
- [ ] Newly failed subsystems are reported
- [ ] Full output available when `diff_from=None`

### Estimated savings
~3K tokens on consecutive turns

---

## Phase 4 Validation Checklist

```bash
# 1. Validate canonical rules file
test -f ai-config/CANONICAL_RULES.md && wc -l ai-config/CANONICAL_RULES.md
# Expected: < 300 lines

# 2. Validate rule deduplication
# Each concept should appear in exactly one file
for concept in "Prisma" "TypeScript strict" "withErrorHandling" "WCAG AAA" "8 parallel agents"; do
  count=$(grep -rl "$concept" .windsurfrules .devin/rules/ AGENTS.md ai-config/CANONICAL_RULES.md 2>/dev/null | wc -l)
  echo "$concept: found in $count files"
done

# 3. Validate budget tracker
python3 -c "
from runtime.memory.budget_tracker import ContextBudgetTracker
tracker = ContextBudgetTracker()
tracker.record('tool_results', 30000)
assert tracker.get_total_used() == 30000
warnings = tracker.get_warnings()
print('Warnings:', warnings)
print('Tracker OK')
"

# 4. Validate conversation pruner
python3 -c "
from runtime.memory.conversation_pruner import prune_conversation
msgs = [
    {'role': 'user', 'content': 'Fix the bug'},
    {'role': 'assistant', 'content': 'Reading file...'},
    {'role': 'assistant', 'content': 'I found the issue. The problem is in line 42 where the variable is not initialized. Here is the fix:\n\`\`\`python\nx = 0\n\`\`\`'},
    {'role': 'assistant', 'content': 'Running tests...'},
    {'role': 'assistant', 'content': 'Done'},
]
pruned, removed = prune_conversation(msgs, keep_recent=2)
print(f'Pruned {removed} messages, {len(pruned)} remaining')
assert removed >= 1
print('Conversation pruner OK')
"

# 5. Validate probe diff mode
python3 -c "
from ALIEN import run_cursor_mesh_probe
r1 = run_cursor_mesh_probe('test prompt A', '/home/iblu/ALIEN', compact=False)
r2 = run_cursor_mesh_probe('test prompt B', '/home/iblu/ALIEN', compact=False, diff_from=r1)
print('Diff mode:', r2.get('mode'))
print('Diff OK')
"

# 6. Validate typecheck/lint/build
npm run typecheck && npm run lint && npm run build

# 7. Sync to all IDE adapters
npm run ai-config:sync

# 8. Run rules check
npm run rules:check
```

---

## Phase 4 Summary

| Optimization | Savings | Files Modified | Files Created | Effort |
|-------------|---------|---------------|--------------|--------|
| 4.1 Rule consolidation | 3-5K | 4 adapter files | CANONICAL_RULES.md | M |
| 4.2 Semantic dedup | 5-10K | 10+ rule files | — | M |
| 4.3 Budget tracker | Prevents overflow | — | budget_tracker.py | M |
| 4.4 Tool result dedup | 2-10K | context_pruner.py | — | S |
| 4.5 Context-aware search | 5-15K/search | use-alien.md | — | S |
| 4.6 Conversation pruning | 2-5K/long convos | — | conversation_pruner.py | S |
| 4.7 Delegation isolation | 4-8K/delegation | agent_core.py, tool_orchestrator.py | — | M |
| 4.8 File merging (indexed) | 3-5K | use-alien.md | PRE_COMPUTATION_INDEXED.md | M |
| 4.9 Probe diff mode | 3K/consecutive | ALIEN.py | — | M |
| **Total** | **~10-30K** | **~20 files** | **3 files** | **2-3 days** |

---

## Implementation Status (Verified 2026-07-04)

| # | Optimization | Status | Files | Notes |
|---|-------------|--------|-------|-------|
| 4.1 | Rule file consolidation | ✅ | `ai-config/CANONICAL_RULES.md` (144 lines), `AGENTS.md` + `ai-config/copilot-instructions.md` reference it | Single source of truth |
| 4.2 | Semantic rule deduplication | ✅ | `CANONICAL_RULES.md` contains all duplicated concepts | Prisma, TypeScript strict, withErrorHandling, WCAG AAA, 4 agents, 7-phase — all in canonical only |
| 4.3 | Context budget tracker | ✅ | `runtime/memory/budget_tracker.py` | Thread-safe, 80% warnings, compaction trigger at 62.5% |
| 4.4 | Tool result deduplication | ✅ | `runtime/memory/context_pruner.py:deduplicate_tool_results()` | Runs before TTL pruning in `prune()` |
| 4.5 | Context-aware file search | ✅ | `.devin/workflows/use-alien.md` Step 4 | offset/limit guidance for search results |
| 4.6 | Conversation history pruning | ✅ | `runtime/memory/conversation_pruner.py` | Low-value pattern matching, preserves code blocks |
| 4.7 | Agent delegation context isolation | ✅ | `ALIEN.py:WorkItem.context_budget=2000`, `_filter_context_for_delegation()` | Keyword-based context filtering |
| 4.8 | Pre-computation file merging | ✅ | `ai-config/PRE_COMPUTATION_INDEXED.md` (163 lines) | 9 section anchors, task-type read table |
| 4.9 | Probe output diff mode | ✅ | `ALIEN.py:_diff_probe_output()`, `run_cursor_mesh_probe(diff_from=...)` | Changed skills, agents, subsystems |
