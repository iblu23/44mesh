# LLM Context Reduction — Master Implementation Plan

**Created:** 2026-07-04
**Status:** ✅ All 4 phases implemented
**Owner:** ALIEN Platform Engineering
**Branch target:** `feature/context-reduction-optimizations`

---

## Executive Summary

The 31-system mesh currently consumes ~45K tokens per turn on context overhead
(pre-computation files, probe output, rules, memory, conversation history).
This plan proposes 25 optimizations across 4 phases that reduce context
consumption to ~15K tokens per turn — a **67% reduction** — without
compromising mesh functionality or medical compliance.

---

## Current State (15 Mechanisms Already Implemented)

| # | Mechanism | Location | Est. Impact |
|---|-----------|----------|-------------|
| 1 | ECC-ALIEN-MASTER-DOCS.md single-file context layer | `ECC-ALIEN-MASTER-DOCS.md` | ~12K tokens saved vs scanning both repos |
| 2 | Conditional pre-computation (task-type classification) | `ALIEN.py:7370-7416` | Infrastructure ready, currently no-skip policy |
| 3 | Probe result cache (60s TTL) | `ALIEN.py:7419-7459` | ~4K tokens saved on warm cache |
| 4 | Repo cognition scoping (6 files vs 11,457) | `ALIEN.py:7624` | 28x probe speedup |
| 5 | Cache-TTL context pruner (3-stage eviction) | `runtime/memory/context_pruner.py` | Up to ~50K tokens on long conversations |
| 6 | Multi-stage compaction manager | `runtime/memory/compaction.py` | Prevents context overflow at 128K |
| 7 | Token-budgeted context assembly | `runtime/memory/context.py:215-324` | 4K token budget enforced |
| 8 | 3-tier memory with token budgets | `runtime/memory/manager.py:385-449` | 4K recall budget |
| 9 | Session branching with token budgets | `runtime/memory/session.py` | Child sessions get smaller budgets |
| 10 | DefaultContextEngine lifecycle | `runtime/memory/context_engine.py:142-250` | Full bootstrap→dispose lifecycle |
| 11 | Sharded context registry (5 shards) | `alien-context/index.ts` | Infrastructure ready, shards empty |
| 12 | Mode-based context injection (dev/research/review) | `contexts/{dev,research,review}.md` | Mode-specific system prompts |
| 13 | Lazy heavy imports | `ALIEN.py:7550` | 0.81s → 0.14s import |
| 14 | Lazy LangChain | `ALIEN.py` `_load_langchain()` | `--task` mode skips LangChain |
| 15 | Parallelized probes (8 workers) | `ALIEN.py:7596-7642` | 28 probes in parallel |

---

## Proposed Optimizations (25 — 4 Phases)

### Phase 1: Quick Wins (High Impact, Low Effort)

**Target:** Reduce per-turn context by ~20K tokens with minimal code changes.
**Timeline:** 1-2 days.

| # | Optimization | Est. Savings | Effort | Plan File |
|---|-------------|-------------|--------|-----------|
| 16 | ECC compressed essence file | 9.5K/turn | M | `PHASE-1-QUICK-WINS.md` |
| 17 | Knowledge graph task-specific extraction | 5-8K/turn | M | `PHASE-1-QUICK-WINS.md` |
| 18 | Probe output pruning for IDE | 3.5K/turn | S | `PHASE-1-QUICK-WINS.md` |
| 19 | File read with offset/limit enforcement | 8K/turn | S | `PHASE-1-QUICK-WINS.md` |
| 20 | 31-Mesh task summary compression | 400/turn | S | `PHASE-1-QUICK-WINS.md` |
| 21 | Memory relevance filtering (>0.7 threshold) | 2-4K/turn | S | `PHASE-1-QUICK-WINS.md` |

### Phase 2: Sharded Context System Activation

**Target:** Replace full-file pre-computation reads with targeted shard loading.
**Timeline:** 2-3 days.

| # | Optimization | Est. Savings | Effort | Plan File |
|---|-------------|-------------|--------|-----------|
| 22 | Populate empty shard directories | 9K/turn | M | `PHASE-2-SHARDED-CONTEXT.md` |
| 23 | Dynamic shard generation from task type | 8-10K/turn | L | `PHASE-2-SHARDED-CONTEXT.md` |
| 24 | Progressive context loading (2-wave) | 8-15K/turn | M | `PHASE-2-SHARDED-CONTEXT.md` |
| 25 | Pre-computation content hash caching | 12K (consecutive) | M | `PHASE-2-SHARDED-CONTEXT.md` |

### Phase 3: Compaction & Memory Optimizations

**Target:** Improve compaction quality and memory efficiency for long conversations.
**Timeline:** 3-5 days.

| # | Optimization | Est. Savings | Effort | Plan File |
|---|-------------|-------------|--------|-----------|
| 26 | LLM-assisted summarization in compaction | 10-20K on compaction | L | `PHASE-3-COMPACTION-MEMORY.md` |
| 27 | Earlier compaction trigger (soft 80K) | Prevents overflow | S | `PHASE-3-COMPACTION-MEMORY.md` |
| 28 | Incremental per-turn compaction | 5-15K sustained | L | `PHASE-3-COMPACTION-MEMORY.md` |
| 29 | Memory record semantic compression | 50% recall reduction | M | `PHASE-3-COMPACTION-MEMORY.md` |
| 30 | Episodic memory TTL eviction | Faster recall | M | `PHASE-3-COMPACTION-MEMORY.md` |
| 31 | Context budget partitioning (128K split) | Prevents overflow | L | `PHASE-3-COMPACTION-MEMORY.md` |

### Phase 4: Rule Deduplication & Cross-Cutting

**Target:** Eliminate redundant context from overlapping rule sources and tool results.
**Timeline:** 2-3 days.

| # | Optimization | Est. Savings | Effort | Plan File |
|---|-------------|-------------|--------|-----------|
| 32 | Rule file consolidation (single canonical) | 3-5K/turn | M | `PHASE-4-RULES-CROSSCUTTING.md` |
| 33 | Semantic rule deduplication | 5-10K/turn | M | `PHASE-4-RULES-CROSSCUTTING.md` |
| 34 | Context budget tracker (real-time) | Prevents overflow | M | `PHASE-4-RULES-CROSSCUTTING.md` |
| 35 | Tool result deduplication | 2-10K/turn | S | `PHASE-4-RULES-CROSSCUTTING.md` |
| 36 | Context-aware file search (paths only) | 5-15K/search | M | `PHASE-4-RULES-CROSSCUTTING.md` |
| 37 | Conversation history pruning (status turns) | 2-5K/long convos | S | `PHASE-4-RULES-CROSSCUTTING.md` |
| 38 | Agent delegation context isolation | 4-8K/delegation | M | `PHASE-4-RULES-CROSSCUTTING.md` |
| 39 | Pre-computation file merging (indexed) | 3-5K/turn | M | `PHASE-4-RULES-CROSSCUTTING.md` |
| 40 | Probe output diff mode | 3K/consecutive | M | `PHASE-4-RULES-CROSSCUTTING.md` |

---

## Combined Impact Projection

| Scenario | Current | Phase 1 Only | Phases 1-2 | Phases 1-4 |
|----------|---------|-------------|------------|------------|
| First turn (cold) | ~45K | ~25K | ~15K | ~12K |
| Consecutive turn (warm) | ~45K | ~20K | ~10K | ~8K |
| Long conversation (20+) | ~100K+ | ~60K | ~40K | ~25K |
| Post-compaction | ~40K | ~25K | ~18K | ~12K |

---

## Implementation Order

```
Phase 1 (Quick Wins)          ← Days 1-2
  ↓
Phase 2 (Sharded Context)     ← Days 3-5
  ↓
Phase 3 (Compaction/Memory)   ← Days 6-10
  ↓
Phase 4 (Rules/Cross-Cutting) ← Days 11-13
```

Each phase is independently deployable. Phase 1 delivers the highest
ROI with the least risk.

---

## Risk Assessment

| Risk | Mitigation |
|------|-----------|
| Compressed context misses critical info | Keep full versions accessible; compressed is default, full is on-demand |
| Shard content drifts from source files | Add hash-based drift detection; regenerate shards on file change |
| LLM summarization adds latency | Run async; fallback to structured truncation if timeout |
| Rule consolidation breaks IDE adapters | Test each adapter (Cursor, Copilot, Kilocode, Windsurf) independently |
| Context budget partitioning too rigid | Make budgets configurable via env vars with sensible defaults |

---

## Validation Gates

After each phase:

```bash
npm run typecheck && npm run lint && npm run build
python3 ALIEN.py /home/iblu/ALIEN --task "post-phase validation — all systems active"
```

After Phase 3 (memory changes):

```bash
npm run test && npm run integration-test
```

---

## Files to Create/Modify

### New Files
- `ECC-ALIEN-MASTER-DOCS-ESSENCE.md` — Compressed 200-line version
- `alien-context/shards/*.md` — 5 shard content files
- `alien-context/summaries/*.md` — Summary files for shards
- `ai-config/docs/CONTEXT_REDUCTION_*.md` — This plan series (4 phase files + master)

### Modified Files
- `ALIEN.py` — Probe output pruning, hash caching, diff mode
- `runtime/memory/compaction.py` — Soft trigger, incremental compaction
- `runtime/memory/context.py` — Relevance threshold, budget partitioning
- `runtime/memory/manager.py` — Memory compression, TTL eviction
- `runtime/memory/context_pruner.py` — Tool result dedup, conversation pruning
- `alien-context/index.ts` — Dynamic shard generation, progressive loading
- `.devin/workflows/use-alien.md` — Task summary compression, progressive loading
- `ai-config/ide/devin/workflows/use-alien.md` — Synced copy

---

## Dependencies

- No new npm packages required
- No new Python packages required
- No database schema changes
- No API route changes
- All changes are backward compatible

---

## Implementation Status (Verified 2026-07-04)

All 25 optimizations across 4 phases are **fully implemented**.

### Phase 1: Quick Wins (6/6 ✅)
- ECC essence file (213 lines) — `ECC-ALIEN-MASTER-DOCS-ESSENCE.md`
- 5 KG task-specific extracts — `ai-docs/kg-{bugfix,feature,security,design,default}.md`
- Compact probe output — `ALIEN.py:_compact_probe_output()`
- File read offset/limit — `use-alien.md` Wave 1/2
- Compact task summary — `use-alien.md` Step 6
- Memory relevance filtering (0.7 threshold) — `runtime/memory/manager.py`, `context.py`

### Phase 2: Sharded Context (4/4 ✅)
- 5 shard files + 4 summary files — `alien-context/shards/`, `alien-context/summaries/`
- Dynamic shard selection — `ALIEN.py:_TASK_TYPE_SHARD_MAP`
- Progressive 2-wave loading — `use-alien.md` Step 0
- Content hash caching — `ALIEN.py:_compute_file_hash()`

### Phase 3: Compaction & Memory (6/6 ✅)
- LLM summarizer — `runtime/memory/llm_summarizer.py`
- Soft compaction trigger (80K) — `runtime/memory/compaction.py`
- Incremental per-turn compaction — `runtime/memory/context_engine.py:after_turn()`
- Memory record compression — `runtime/memory/compression.py`
- Episodic TTL eviction — `runtime/memory/episodic.py:evict_expired()`
- Context budget partitioning — `runtime/memory/budget_config.py`

### Phase 4: Rules & Cross-Cutting (9/9 ✅)
- Canonical rules file — `ai-config/CANONICAL_RULES.md` (144 lines)
- Semantic rule deduplication — concepts in canonical only
- Context budget tracker — `runtime/memory/budget_tracker.py`
- Tool result deduplication — `runtime/memory/context_pruner.py`
- Context-aware file search — `use-alien.md` Step 4
- Conversation history pruning — `runtime/memory/conversation_pruner.py`
- Agent delegation isolation — `ALIEN.py:WorkItem.context_budget`, `_filter_context_for_delegation()`
- Pre-computation indexed file — `ai-config/PRE_COMPUTATION_INDEXED.md` (163 lines)
- Probe output diff mode — `ALIEN.py:_diff_probe_output()`

### Files Created (15 new files)
1. `ECC-ALIEN-MASTER-DOCS-ESSENCE.md`
2. `ai-docs/kg-bugfix.md`
3. `ai-docs/kg-feature.md`
4. `ai-docs/kg-security.md`
5. `ai-docs/kg-design.md`
6. `ai-docs/kg-default.md`
7. `alien-context/shards/system-core-governance.md`
8. `alien-context/shards/system-pipeline-contract.md`
9. `alien-context/shards/system-security-accessibility.md`
10. `alien-context/shards/system-performance-seo.md`
11. `alien-context/shards/system-delivery-priorities.md`
12. `alien-context/summaries/{architecture,file-map,roadmap,next-steps}.summary.md`
13. `runtime/memory/llm_summarizer.py`
14. `runtime/memory/compression.py`
15. `runtime/memory/budget_config.py`
16. `runtime/memory/budget_tracker.py`
17. `runtime/memory/conversation_pruner.py`
18. `ai-config/CANONICAL_RULES.md`
19. `ai-config/PRE_COMPUTATION_INDEXED.md`

### Files Modified
- `ALIEN.py` — compact probe, shard map, hash caching, diff mode, WorkItem delegation
- `runtime/memory/compaction.py` — soft trigger, incremental compaction
- `runtime/memory/context_engine.py` — LLM summarizer wiring, after_turn, budget
- `runtime/memory/manager.py` — compression, min_relevance=0.7
- `runtime/memory/context.py` — min_relevance=0.7
- `runtime/memory/episodic.py` — TTL eviction
- `runtime/memory/context_pruner.py` — tool result deduplication
- `.devin/workflows/use-alien.md` — progressive loading, file search, compact summary, indexed pre-computation
- `ai-config/ide/devin/workflows/use-alien.md` — synced copy
- `AGENTS.md` — canonical rules reference
- `ai-config/copilot-instructions.md` — canonical rules reference
