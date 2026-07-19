# Phase 2: Sharded Context System Activation

**Phase:** 2 of 4
**Status:** ✅ Complete — all 4 optimizations implemented
**Timeline:** 2-3 days
**Estimated savings:** ~17-34K tokens/turn
**Risk:** Medium — requires content extraction and shard population
**Depends on:** Phase 1 complete (essence file + KG extracts)

---

## 2.1 Populate Empty Shard Directories

### Goal
The `alien-context/` system has a fully built TypeScript registry
(`alien-context/index.ts`) with 5 shard definitions, keyword indexing,
dependency resolution, and token-budget bounding — but the `shards/`
and `summaries/` directories are **empty**. Populate them with actual
content extracted from the 6 pre-computation files.

### Current State

```
alien-context/
├── index.ts          ← 298 lines, fully functional shard registry
├── changelog.md      ← History
├── shards/           ← EMPTY (0 items)
└── summaries/        ← EMPTY (0 items)
```

The `getContext()` function in `index.ts:205-297` is ready to load
shards by query, system tags, domain tags, and keyword matching —
but there is no content to load.

### Implementation

#### Step 1: Create 5 shard content files

**File: `alien-context/shards/system-core-governance.md`** (~150 lines)

Extract from `ECC-ALIEN-MASTER-DOCS.md` sections 1-5 + `.AMCrules`:

```markdown
# System Core: Governance & Routing

## Stack Constraints (DO NOT CHANGE)
[Extract from ECC sections 1-2]

## Priority Hierarchy
[Extract from ECC section 2]

## 31-System Cluster Topology
[Extract from ECC section 3 — cluster table only]

## 7-Phase Pipeline
[Extract from ECC section 4 — phase table only]

## State Machine Protocol
[Extract from ECC section 5 — declaration format + output footer]

## Governance Rules
- Medical safety is non-negotiable
- DESIGN.md is canonical for visual tokens
- Security/GDPR/HIPAA compliance is mandatory
- Never use Prisma or a second ORM
- Never expand legacy Vite app
- Never add Pages Router
```

**File: `alien-context/shards/system-pipeline-contract.md`** (~120 lines)

Extract from `ai-docs/architecture.md` + `ai-docs/roadmap.md`:

```markdown
# System Pipeline & Contract

## Architecture Overview
[Extract from architecture.md sections: Stack, Layout, Flow]

## Request Flow
[Extract from architecture.md: middleware → SSR → API → server → db]

## Multi-Agent Operations
[Extract from architecture.md: agent platform flow steps 1-8]

## Analytics Platform Governance
[Extract from architecture.md: three-layer model + release gates + freeze policy]

## Codebase Roadmap (condensed)
[Extract from roadmap.md: reading order phases 1-6 only]
```

**File: `alien-context/shards/system-security-accessibility.md`** (~100 lines)

Extract from `ai-docs/architecture.md` security section + `DESIGN.md`:

```markdown
# Security & Accessibility

## Security Architecture
[Extract from architecture.md: Core Security Components table]

## Authentication Flow
[Extract from architecture.md: JWT auth, RBAC, 2FA/TOTP]

## Security Modules
[Extract from file-map.md: security files list]

## Accessibility Requirements
- WCAG AAA on forms, consent, pricing, trust panels
- Contrast ≥ 7:1 on consultation surfaces
- Visible focus, keyboard reachability, reduced-motion parity
- aria-* on all interactive elements

## PII Redaction
[Extract from file-map.md: sanitizeSensitiveData, safeErrorLog, safeLogContext]
```

**File: `alien-context/shards/system-performance-seo.md`** (~120 lines)

Extract from `ai-docs/architecture.md` SEO sections + performance targets:

```markdown
# Performance & SEO

## Core Web Vitals Targets
- LCP < 1.8s, CLS < 0.1, INP < 200ms, TTFB < 800ms
- 60fps for 3D, critical CSS, asset compression, cache strategy

## Location-Based SEO
[Extract from architecture.md: Location-Procedure intersection pages]

## Country Markets
[Extract from architecture.md: International SEO satellite pages]

## Schema.org Markup
[Extract from architecture.md: MedicalProcedure, FAQPage, LocalBusiness, speakable]

## SEO Quality System
[Extract from file-map.md: seoSentinel, seoQuality, SimHash detection]
```

**File: `alien-context/shards/system-delivery-priorities.md`** (~100 lines)

Extract from `ai-docs/NEXT_STEPS.md` + `ai-docs/roadmap.md`:

```markdown
# Delivery Priorities

## Quick Status Board
[Extract from NEXT_STEPS.md: priority table P0-P5]

## Active Priorities
[Extract from NEXT_STEPS.md: active priority table]

## Dependency Chain
P0→P1→P2→P3→P4 | P5 runs in parallel

## Completed Work
- P0 Platform reliability: ✅ Complete
- P2 Architecture stabilization: ✅ Complete

## In Progress
- P1 Security monitoring: ~45%
- P3 Feature completion: ~75%
- P4 Performance/quality: ~55%
- P5 Accessibility/compliance: ~20% 🔴

## Platform Scale
[Extract from NEXT_STEPS.md: scale metrics table]
```

#### Step 2: Create summary files

**File: `alien-context/summaries/file-map.summary.md`** (~50 lines)

Condensed file map — directory → purpose table only, no individual file listings.

**File: `alien-context/summaries/architecture.summary.md`** (~50 lines)

Condensed architecture — stack table + flow diagram + key directories only.

**File: `alien-context/summaries/roadmap.summary.md`** (~30 lines)

Condensed roadmap — reading order phases + file categories only.

**File: `alien-context/summaries/next-steps.summary.md`** (~30 lines)

Condensed priorities — status board table + dependency chain only.

#### Step 3: Verify shard loading

```typescript
// Test script: alien-context/test-shards.ts
import { getContext } from './index';

async function test() {
  const result = await getContext('security auth waf', { maxTokens: 3000 });
  console.log('Selected shards:', result.selectedShardIds);
  console.log('Total tokens:', result.totalTokens);
  // Expected: S3:compliance:security-accessibility + S1 dependency
}

test();
```

### Validation
- [ ] All 5 shard files exist in `alien-context/shards/`
- [ ] All 4 summary files exist in `alien-context/summaries/`
- [ ] `getContext('security')` returns S3 shard
- [ ] `getContext('performance lcp')` returns S4 shard
- [ ] `getContext('pipeline validation')` returns S2 shard
- [ ] Each shard is < 200 lines
- [ ] Total shard content < 600 lines (~7.5K tokens)
- [ ] Token budget bounding works (maxTokens enforced)

### Estimated savings
~9K tokens/turn (3K sharded vs 12K full pre-computation read)

---

## 2.2 Dynamic Shard Generation from Task Type

### Goal
Auto-select the optimal shard combination based on the task type
classification from `ALIEN.py:_classify_task_type()`. Instead of the
agent reading all 6 pre-computation files, it calls `getContext()`
with the task type and receives only the relevant shards.

### Implementation

**File to modify:** `.devin/workflows/use-alien.md` — Step 0

Replace the static file list with dynamic shard loading:

```markdown
0. **Pre-computation protocol — dynamic shard loading:**

   The probe classifies the prompt into a task type (bugfix, feature,
   security, design, default). Based on the classification, load
   context shards instead of full files:

   | Task Type | Shards to Load | Est. Tokens |
   |-----------|---------------|-------------|
   | bugfix | S1 (governance) + S2 (pipeline) + S5 (priorities) | ~2.5K |
   | feature | S2 (pipeline) + S4 (perf/seo) + S5 (priorities) | ~2.5K |
   | security | S1 (governance) + S3 (security/a11y) | ~2K |
   | design | S1 (governance) + S4 (perf/seo) + DESIGN.md | ~3K |
   | default | S1 (governance) + S2 (pipeline) + S5 (priorities) | ~2.5K |

   **Fallback:** If shards are unavailable, fall back to reading the
   Phase 1 essence file + KG extract + NEXT_STEPS.md.

   **Full context** is available on demand by reading the complete
   pre-computation files.
```

**File to modify:** `ALIEN.py` — Add shard selection to probe output

```python
_TASK_TYPE_SHARD_MAP = {
    "bugfix": ["S1:core:governance-routing", "S2:core:pipeline-and-contract", "S5:platform:delivery-priorities"],
    "feature": ["S2:core:pipeline-and-contract", "S4:platform:performance-seo", "S5:platform:delivery-priorities"],
    "security": ["S1:core:governance-routing", "S3:compliance:security-accessibility"],
    "design": ["S1:core:governance-routing", "S4:platform:performance-seo"],
    "default": ["S1:core:governance-routing", "S2:core:pipeline-and-contract", "S5:platform:delivery-priorities"],
}

def _get_recommended_shards(task_type: str) -> List[str]:
    return _TASK_TYPE_SHARD_MAP.get(task_type, _TASK_TYPE_SHARD_MAP["default"])
```

Add `recommended_shards` to the probe result:

```python
result["recommended_shards"] = _get_recommended_shards(task_type)
```

### Validation
- [ ] Probe output includes `recommended_shards` field
- [ ] Each task type maps to 2-3 shards
- [ ] Shard combination stays within 3K token budget
- [ ] Fallback to full files works when shards are unavailable
- [ ] `npm run ai-config:sync` propagates to all adapters

### Estimated savings
~8-10K tokens/turn (2-3K sharded vs 10-12K full file reads)

---

## 2.3 Progressive Context Loading (2-Wave)

### Goal
Replace the all-or-nothing pre-computation protocol with a 2-wave
loading strategy. Wave 1 loads minimal context for all tasks. Wave 2
loads additional context only for tasks that involve code changes.

### Implementation

**File to modify:** `.devin/workflows/use-alien.md` — Step 0

```markdown
0. **Pre-computation protocol — progressive loading:**

   **Wave 1 (always — ~2.5K tokens):**
   1. `ECC-ALIEN-MASTER-DOCS-ESSENCE.md` — compressed context layer
   2. `ai-docs/kg-<task_type>.md` — task-specific KG extract
   3. `ai-docs/NEXT_STEPS.md` — first 100 lines (priorities + status)

   **Wave 2 (on demand — ~5-8K tokens, only for code changes):**
   4. `ai-docs/architecture.md` — first 200 lines (if editing architecture)
   5. `ai-docs/file-map.md` — first 100 lines (if searching for files)
   6. `ai-docs/roadmap.md` — first 100 lines (if planning or roadmap task)

   **Wave 2 triggers:**
   - Task involves code changes (edit, create, modify, fix, implement)
   - Task involves architecture decisions
   - Task involves file search or exploration
   - User explicitly requests full context

   **Wave 2 skips:**
   - Questions about status, priorities, or roadmap
   - Reviews and audits (unless code review)
   - Planning sessions without immediate code changes
```

### Validation
- [ ] Wave 1 loads in < 2.5K tokens
- [ ] Wave 2 loads only when triggered
- [ ] Non-code tasks skip Wave 2
- [ ] Code tasks include Wave 2
- [ ] No critical context missed in Wave 1-only tasks

### Estimated savings
~8-15K tokens for non-code tasks (questions, status, reviews)

---

## 2.4 Pre-computation Content Hash Caching

### Goal
Cache the content hash of each pre-computation file in the probe result.
On consecutive turns, if the hash hasn't changed, the agent can skip
re-reading the file and reference the cached content from the previous
turn's context.

### Implementation

**File to modify:** `ALIEN.py` — `_verify_context_preload()`

```python
import hashlib

def _compute_file_hash(fpath: Path) -> str:
    """Compute SHA-256 hash of file content."""
    h = hashlib.sha256()
    with open(fpath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()[:16]

def _verify_context_preload(workspace_path: str, task_type: str = "default") -> Dict[str, Any]:
    ...
    for fname in files_to_check:
        fpath = root / fname
        ...
        file_status[fname] = {
            "exists": True,
            "readable": readable,
            "size_bytes": size,
            "content_hash": _compute_file_hash(fpath) if readable else None,
        }
    ...
```

**File to modify:** `.devin/workflows/use-alien.md` — Step 0

```markdown
   **Hash-based skip:** The probe output includes `content_hash` for
   each pre-computation file. If the hash matches the previous turn's
   hash for the same file, the agent may skip re-reading that file
   and reference the previously loaded content. This saves ~12K tokens
   on consecutive turns where no files have changed.

   To force a full re-read, set `ALIEN_PRECOMPUTATION_FORCE_READ=1` in
   the environment.
```

### Validation
- [ ] Probe output includes `content_hash` for each file
- [ ] Hash is stable for unchanged files
- [ ] Hash changes when file is modified
- [ ] Agent skips re-read on matching hash
- [ ] `ALIEN_PRECOMPUTATION_FORCE_READ=1` forces full read

### Estimated savings
~12K tokens on consecutive turns (all 6 files unchanged)

---

## Phase 2 Validation Checklist

```bash
# 1. Validate shard files exist
for f in alien-context/shards/*.md; do test -f "$f" && echo "OK: $f"; done
for f in alien-context/summaries/*.md; do test -f "$f" && echo "OK: $f"; done

# 2. Validate shard loading
npx tsx -e "
import { getContext } from './alien-context/index';
const r = await getContext('security auth waf', { maxTokens: 3000 });
console.log('Shards:', r.selectedShardIds);
console.log('Tokens:', r.totalTokens);
"

# 3. Validate probe includes recommended_shards
python3 ALIEN.py /home/iblu/ALIEN --task "security audit test" 2>&1 | \
  python3 -c "import sys,json; d=json.load(sys.stdin); print('Shards:', d.get('recommended_shards'))"

# 4. Validate hash caching
python3 ALIEN.py /home/iblu/ALIEN --task "hash test" 2>&1 | \
  python3 -c "import sys,json; d=json.load(sys.stdin); print('Hashes:', {k:v.get('content_hash','N/A') for k,v in d.get('context_preload',{}).get('file_status',{}).items()})"

# 5. Validate typecheck/lint/build
npm run typecheck && npm run lint && npm run build

# 6. Sync to all IDE adapters
npm run ai-config:sync
```

---

## Phase 2 Summary

| Optimization | Savings | Files Modified | Files Created | Effort |
|-------------|---------|---------------|--------------|--------|
| 2.1 Populate shards | 9K | — | 5 shards + 4 summaries | M |
| 2.2 Dynamic shard gen | 8-10K | ALIEN.py, use-alien.md | — | M |
| 2.3 Progressive loading | 8-15K (non-code) | use-alien.md | — | M |
| 2.4 Hash caching | 12K (consecutive) | ALIEN.py, use-alien.md | — | M |
| **Total** | **~17-34K** | **3 files** | **9 files** | **2-3 days** |

---

## Implementation Status (Verified 2026-07-04)

| # | Optimization | Status | Files | Notes |
|---|-------------|--------|-------|-------|
| 2.1 | Populate shard directories | ✅ | 5 shards in `alien-context/shards/`, 4 summaries in `alien-context/summaries/` | All populated with extracted content |
| 2.2 | Dynamic shard generation | ✅ | `ALIEN.py:_TASK_TYPE_SHARD_MAP`, `_get_recommended_shards()` | Probe outputs `recommended_shards` |
| 2.3 | Progressive context loading | ✅ | `.devin/workflows/use-alien.md` Step 0 | 2-wave strategy with triggers |
| 2.4 | Content hash caching | ✅ | `ALIEN.py:_compute_file_hash()`, `content_hash` in probe output | SHA-256 first 16 hex chars |
