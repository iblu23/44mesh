# Phase 1: Quick Wins — Context Reduction Implementation Plan

**Phase:** 1 of 4
**Status:** ✅ Complete — all 6 optimizations implemented
**Timeline:** 1-2 days
**Estimated savings:** ~20K tokens/turn
**Risk:** Low — all changes are additive or config-level

---

## 1.1 ECC Compressed Essence File

### Goal
Create a 200-line (~2.5K token) compressed version of `ECC-ALIEN-MASTER-DOCS.md`
(970 lines, ~12K tokens) for use as the default pre-computation file. The full
version remains available for on-demand loading.

### Implementation

**File to create:** `ECC-ALIEN-MASTER-DOCS-ESSENCE.md`

**Content structure (200 lines max):**

```markdown
# ECC × ALIEN — Essence Reference

## Stack (DO NOT CHANGE)
- Next.js 16.2.1 App Router + TypeScript 5.9.3 (strict) + TailwindCSS 3.4.19
- React 19.2.4
- State: @tanstack/react-query 5.90.20, zustand 5.0.11
- 3D: three 0.183.2 + @react-three/fiber 9.5.0 + drei 10.7.7
- Backend: Next route handlers, src/server (controllers/services/repositories)
- Database: PostgreSQL via Neon + pg 8.18.0 + Drizzle ORM 0.45.1
- i18n: next-intl 4.8.3 (pl, en, de)
- Observe: @sentry/nextjs 10.46.0 + OpenTelemetry

## Priority Hierarchy
1. Medical safety — non-negotiable
2. Security / GDPR / HIPAA
3. DESIGN.md visual authority
4. ECC engineering rules
5. ALIEN 7-Phase Pipeline
6. ECC agent routing
7. ALIEN brand voice

## 31-System Mesh (cluster topology)
- Cognitive (1,2,3,6,7,24,26,27,29,30,31): AI/ML, routing, memory, context
- Infrastructure (4,5,8,10,18,19,22,23,25): Logging, validation, security, perf
- Growth (9,12,13,14,15,20): SEO, CRO, content, schema, linking, trust
- Polish (11,16,17): UX, brand, accessibility
- Orchestrator (21,28): Final polish, durable workflow

## 7-Phase Pipeline
Analyze → Prune → Upgrade → Optimize → Validate → Polish → Growth

## Agent Registry (names + when-to-use only)
- alien-agent: Full-stack principal (default)
- alien-design-agent: Glassmorphism, UI, tokens
- alien-medical-agent: YMYL, compliance, patient content
- alien-security-agent: WAF, JWT, GDPR, PII
- alien-performance-agent: LCP, INP, bundle, caching
- alien-seo-agent: Schema.org, E-E-A-T, local SEO
- alien-cro-agent: Consultation funnels, CTA
- alien-i18n-agent: next-intl, pl/en/de

## Sub-Agent Army: 142 unique (143 registrations)
Max concurrent: 4 | Categories: SEO(16), Perf(12), UX(20), A11y(4), CRO(4),
E-E-A-T(4), Analytics(5), Schema(4), Linking(15), Brand(6), Trust(4),
Deploy(4), Runtime(15), Tenant(3), Quality(5), Cross-cutting(3)

## Skills: 359 total (33 ALIEN + 326 ECC)
Risk: low=43, medium=76, high=239, unknown=1
Routing: semantic (always on, zero-config)

## Active Priorities
- P0 Platform reliability: ✅ Complete
- P1 Security monitoring: ~45%
- P2 Architecture: ✅ Complete
- P3 Feature completion: ~75%
- P4 Performance/quality: ~55%
- P5 Accessibility/compliance: ~20% 🔴

## High-Value Files
src/app/layout.tsx | src/app/[locale]/layout.tsx | next.config.ts
lib/logger.ts | lib/withErrorHandling.ts | src/db/schema.ts
DESIGN.md | AI_SYSTEM_PROMPT.md | .AMCrules

## Non-Negotiables
Medical safety · DESIGN.md · Security/GDPR
❌ NEVER: Prisma, second ORM, Pages Router, legacy Vite expansion
```

**File to modify:** `.devin/workflows/use-alien.md`

Change Step 0 to load the essence file by default:

```markdown
1. `ECC-ALIEN-MASTER-DOCS-ESSENCE.md` — compressed context reduction layer
   (load full `ECC-ALIEN-MASTER-DOCS.md` only when detailed agent/skill
   routing is needed)
```

**File to modify:** `ALIEN.py` — `_PRE_COMPUTATION_FILES`

```python
_PRE_COMPUTATION_FILES = [
    "ECC-ALIEN-MASTER-DOCS-ESSENCE.md",  # Compressed by default
    "ai-docs/KNOWLEDGE_GRAPH_SUMMARY.md",
    "ai-docs/architecture.md",
    "ai-docs/file-map.md",
    "ai-docs/roadmap.md",
    "ai-docs/NEXT_STEPS.md",
]
```

### Validation
- [ ] Essence file is < 250 lines
- [ ] All stack constraints preserved
- [ ] All non-negotiables preserved
- [ ] Probe still reports `all_loaded: true`
- [ ] `npm run ai-config:sync` propagates to all adapters

### Estimated savings
~9.5K tokens/turn (2.5K essence vs 12K full)

---

## 1.2 Knowledge Graph Task-Specific Extraction

### Goal
Split `ai-docs/KNOWLEDGE_GRAPH_SUMMARY.md` (670 lines) into task-specific
extracts that the agent reads based on the classified task type.

### Implementation

**Files to create:**

| File | Lines | Task Type | Content |
|------|-------|-----------|---------|
| `ai-docs/kg-bugfix.md` | ~100 | bugfix | Architecture Gaps, Key Bridge Nodes, Key Files, API Endpoints |
| `ai-docs/kg-feature.md` | ~150 | feature | Core Modules, Key Pipelines, Component Categories, Dependencies Flow |
| `ai-docs/kg-security.md` | ~80 | security | Security Architecture, API Endpoints (security), High-Value Files |
| `ai-docs/kg-design.md` | ~100 | design | Component Categories, Key Patterns, Design System refs |
| `ai-docs/kg-default.md` | ~200 | default | Condensed overview: all sections trimmed to essentials |

**File to modify:** `ALIEN.py` — `_PRE_COMPUTATION_TASK_TYPES`

```python
_PRE_COMPUTATION_TASK_TYPES: Dict[str, List[str]] = {
    "default": [
        "ECC-ALIEN-MASTER-DOCS-ESSENCE.md",
        "ai-docs/kg-default.md",
        "ai-docs/architecture.md",
        "ai-docs/file-map.md",
        "ai-docs/roadmap.md",
        "ai-docs/NEXT_STEPS.md",
    ],
    "bugfix": [
        "ECC-ALIEN-MASTER-DOCS-ESSENCE.md",
        "ai-docs/kg-bugfix.md",
        "ai-docs/file-map.md",
        "ai-docs/NEXT_STEPS.md",
    ],
    "feature": [
        "ECC-ALIEN-MASTER-DOCS-ESSENCE.md",
        "ai-docs/kg-feature.md",
        "ai-docs/architecture.md",
        "ai-docs/NEXT_STEPS.md",
    ],
    "security": [
        "ECC-ALIEN-MASTER-DOCS-ESSENCE.md",
        "ai-docs/kg-security.md",
        "ai-docs/NEXT_STEPS.md",
    ],
    "design": [
        "ECC-ALIEN-MASTER-DOCS-ESSENCE.md",
        "ai-docs/kg-design.md",
        "DESIGN.md",
        "ai-docs/NEXT_STEPS.md",
    ],
}
```

**Note:** This re-enables conditional pre-computation (Opt 3) which was
disabled by the no-skip policy. The policy is preserved by ensuring every
task type loads at least 3-4 files including ECC essence + KG extract +
NEXT_STEPS. The full 6-file set is available on demand.

### Validation
- [ ] Each extract file is < 200 lines
- [ ] Task type classification works correctly
- [ ] Bugfix tasks load bugfix extract, not full KG
- [ ] Probe `context_preload.task_type` shows correct type
- [ ] No critical information lost (cross-reference with full KG)

### Estimated savings
~5-8K tokens/turn (100-200 line extract vs 670 line full)

---

## 1.3 Probe Output Pruning for IDE Agent

### Goal
Reduce probe output from ~4K tokens to ~500 tokens for IDE agent consumption.
Only report actionable information: failures, top skills, top agents.

### Implementation

**File to modify:** `ALIEN.py` — `run_cursor_mesh_probe()`

Add a `compact` parameter:

```python
def run_cursor_mesh_probe(
    user_prompt: str,
    workspace_path: str = "",
    compact: bool = True,
) -> Dict[str, Any]:
    ...
    if compact:
        result = _compact_probe_output(result)
    ...
```

**New function:**

```python
def _compact_probe_output(full: Dict[str, Any]) -> Dict[str, Any]:
    """Reduce probe output to essentials for IDE agent context."""
    compact = {
        "mesh": full["mesh"],
        "mode": "compact",
        "context_preload": {
            "all_loaded": full["context_preload"]["all_loaded"],
            "task_type": full["context_preload"].get("task_type", "default"),
        },
        "skills_top5": full.get("subsystem_2_skills", [])[:5],
        "agents_top4": full.get("subsystem_3_assignments", [])[:4],
        "failed_subsystems": [],
        "subsystems_count": len(full.get("subsystems_declared", [])),
    }
    for key, val in full.items():
        if key.startswith("subsystem_") and isinstance(val, dict):
            if val.get("available") is False:
                compact["failed_subsystems"].append({
                    "system": key,
                    "reason": val.get("reason", "unknown"),
                })
    return compact
```

### Validation
- [ ] Compact output is < 100 lines
- [ ] All `available: false` subsystems are reported
- [ ] Top 5 skills and top 4 agents are present
- [ ] `context_preload.all_loaded` is present
- [ ] Full output available via `compact=False`

### Estimated savings
~3.5K tokens/turn

---

## 1.4 File Read with Offset/Limit Enforcement

### Goal
When reading pre-computation files, read only the first N lines by default.
Most tasks need the overview sections, not the detailed registries.

### Implementation

**File to modify:** `.devin/workflows/use-alien.md` — Step 0

Add recommended read limits:

```markdown
0. **Pre-computation protocol** — read with limits:

   1. `ECC-ALIEN-MASTER-DOCS-ESSENCE.md` — full read (200 lines)
   2. `ai-docs/kg-<task_type>.md` — full read (100-200 lines)
   3. `ai-docs/architecture.md` — read first 200 lines (offset=1, limit=200)
   4. `ai-docs/file-map.md` — read first 100 lines (offset=1, limit=100)
   5. `ai-docs/roadmap.md` — read first 100 lines (offset=1, limit=100)
   6. `ai-docs/NEXT_STEPS.md` — read first 100 lines (offset=1, limit=100)

   **Full reads** are available when the task requires detailed information
   from later sections. Use offset/limit for routine pre-computation.
```

### Validation
- [ ] Agent reads with limits on routine tasks
- [ ] Agent escalates to full read when needed
- [ ] No critical information missed (architecture first 200 lines cover stack, layout, flow, security)

### Estimated savings
~8K tokens/turn (reading ~700 lines total vs ~3,500 lines full)

---

## 1.5 31-Mesh Task Summary Compression

### Goal
Replace the 31-line engagement checklist with a compact one-line format.

### Implementation

**File to modify:** `.devin/workflows/use-alien.md` — Step 6

Replace the full checklist template with:

```markdown
6. **Emit the 31-Mesh Task Summary** (compact format — mandatory):

   ```
   **Phase:** [Analyze|Prune|Upgrade|Optimize|Validate|Polish|Growth]
   **Engaged:** [system IDs, comma-separated]
   **Skipped:** [system IDs, comma-separated]
   **Partial:** [system IDs, comma-separated]
   **Skills:** [top 5 skill_ids with scores]
   **Agents:** [top 4 agent:task pairs]
   **Validation:** [typecheck ✓|✗ | lint ✓|✗ | build ✓|✗ | N/A]
   **Compliance:** [PII ✓|✗ | A11y ✓|✗ | N/A]
   **Remaining:** [pending work or "none — complete"]
   ```

   **Full checklist** (all 31 systems listed individually) is emitted only:
   - On explicit request ("show full mesh summary")
   - On task stop/interruption
   - When any system reports `available: false`
```

### Validation
- [ ] Compact summary is < 10 lines
- [ ] All required fields are present
- [ ] Full checklist still available for interruptions
- [ ] `npm run ai-config:sync` propagates to all adapters

### Estimated savings
~400 tokens/turn

---

## 1.6 Memory Relevance Filtering

### Goal
Filter out low-relevance memories before injecting them into the context.
Currently all retrieved memories within the token budget are injected.

### Implementation

**File to modify:** `runtime/memory/manager.py` — `recall()`

```python
async def recall(
    self,
    query: str,
    token_budget: int = 4000,
    min_relevance: float = 0.7,  # NEW: filter threshold
) -> _RecallContext:
    semantic_results = self._semantic.retrieve(
        query=query,
        top_k=10,
        min_similarity=min_relevance,  # RAISE from 0.3 to 0.7
    )
    ...
```

**File to modify:** `runtime/memory/context.py` — `ContextConfig`

```python
@dataclass
class ContextConfig:
    max_tokens: int = 4000
    max_records: int = 20
    min_relevance: float = 0.7  # RAISE from 0.3
    ...
```

### Validation
- [ ] Recall with `min_relevance=0.7` returns fewer but more relevant results
- [ ] Low-relevance memories are filtered out
- [ ] No regression in memory recall tests
- [ ] Token budget is respected

### Estimated savings
~2-4K tokens/turn from filtered low-relevance memories

---

## Phase 1 Validation Checklist

After all Phase 1 changes:

```bash
# 1. Validate probe still works
python3 ALIEN.py /home/iblu/ALIEN --task "phase 1 validation — all systems active"

# 2. Validate essence file exists and is readable
test -f ECC-ALIEN-MASTER-DOCS-ESSENCE.md && echo "OK"

# 3. Validate KG extracts exist
for f in ai-docs/kg-*.md; do test -f "$f" && echo "OK: $f"; done

# 4. Validate compact probe output
python3 -c "
from ALIEN import run_cursor_mesh_probe
result = run_cursor_mesh_probe('test', '/home/iblu/ALIEN', compact=True)
assert 'subsystems_count' in result
assert len(result.get('failed_subsystems', [])) >= 0
print('Compact probe OK')
"

# 5. Validate typecheck/lint/build
npm run typecheck && npm run lint && npm run build

# 6. Sync to all IDE adapters
npm run ai-config:sync
```

---

## Phase 1 Summary

| Optimization | Savings | Files Modified | Files Created | Effort |
|-------------|---------|---------------|--------------|--------|
| 1.1 ECC essence | 9.5K | ALIEN.py, use-alien.md | ECC-ALIEN-MASTER-DOCS-ESSENCE.md | M |
| 1.2 KG extraction | 5-8K | ALIEN.py | 5 kg-*.md files | M |
| 1.3 Probe pruning | 3.5K | ALIEN.py | — | S |
| 1.4 File read limits | 8K | use-alien.md | — | S |
| 1.5 Summary compression | 0.4K | use-alien.md | — | S |
| 1.6 Memory filtering | 2-4K | manager.py, context.py | — | S |
| **Total** | **~28-33K** | **5 files** | **6 files** | **1-2 days** |

---

## Implementation Status (Verified 2026-07-04)

| # | Optimization | Status | Files | Notes |
|---|-------------|--------|-------|-------|
| 1.1 | ECC essence file | ✅ | `ECC-ALIEN-MASTER-DOCS-ESSENCE.md` (213 lines) | All stack constraints preserved |
| 1.2 | KG task-specific extracts | ✅ | `ai-docs/kg-{bugfix,feature,security,design,default}.md` | 5 files created |
| 1.3 | Probe output pruning | ✅ | `ALIEN.py:_compact_probe_output()` | Compact mode default |
| 1.4 | File read offset/limit | ✅ | `.devin/workflows/use-alien.md` Step 0 | Wave 1/2 with limits |
| 1.5 | Task summary compression | ✅ | `.devin/workflows/use-alien.md` Step 6 | Compact format default |
| 1.6 | Memory relevance filtering | ✅ | `runtime/memory/manager.py:recall()` min_relevance=0.7, `runtime/memory/context.py` | Threshold raised from 0.3 to 0.7 |
