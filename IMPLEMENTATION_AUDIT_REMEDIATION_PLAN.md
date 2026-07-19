# ALIEN Implementation Audit — Remediation Plan

**Audit Date:** 2026-06-27
**Auditor:** 31-System Mesh (Cascade + ALIEN.py probe)
**Branch:** main
**Total Findings:** 26 (3 Critical, 6 High, 10 Medium, 7 Low)

---

## Executive Summary

A full implementation audit was performed across all 31 subsystems of the ALIEN platform.
Every feature was traced from entry point through execution paths — no assumption was
made from file existence alone. The audit uncovered 3 critical security/correctness
issues, 6 high-severity gaps in production paths, 10 medium-severity placeholder
implementations, and 7 low-severity silent-failure patterns.

This document provides a prioritised, actionable remediation plan for every finding.

---

## Remediation Priority Matrix

| Priority | Finding | Severity | Effort | Sprint |
|----------|---------|----------|--------|--------|
| 1 | C-2 | Critical | Small | S1 |
| 2 | C-3 | Critical | Small | S1 |
| 3 | C-1 | Critical | Medium | S1 |
| 4 | H-2 | High | Medium | S1 |
| 5 | H-1 | High | Medium | S2 |
| 6 | H-6 | High | Small | S1 |
| 7 | H-3 | High | Small | S2 |
| 8 | H-5 | High | Medium | S2 |
| 9 | H-4 | High | Medium | S3 |
| 10 | M-1 through M-10 | Medium | Varies | S3–S4 |
| 11 | L-1 through L-7 | Low | Small | S4+ |

---

## Sprint 1 — Critical Security & Correctness (Week 1)

### C-2: Add authentication to admin cache revalidation endpoint

| Field | Value |
|-------|-------|
| **Severity** | Critical |
| **File** | `src/app/api/admin/cache/revalidate/route.ts` |
| **Function** | `POSTHandler` (line 22) |
| **Problem** | No auth check — any unauthenticated user can invalidate cached data |
| **Current Code** | `// TODO: Add admin auth check here` (line 23) |
| **Effort** | Small (1–2 hours) |

**Implementation Plan:**

1. Read existing admin auth pattern from `src/app/api/admin/` routes that already
   enforce authentication (e.g., `src/server/auth/` or `src/server/middleware/`).
2. Import the admin session verification utility.
3. Add auth guard at the top of `POSTHandler`:
   ```typescript
   const session = await verifyAdminSession(request);
   if (!session) {
       return NextResponse.json(
           { success: false, error: 'Unauthorized' },
           { status: 401 }
       );
   }
   ```
4. Remove the `// TODO` comment.
5. Add a test in `tests/` that verifies 401 response without credentials.

**Acceptance Criteria:**
- [ ] Unauthenticated POST returns 401
- [ ] Authenticated POST with valid tags returns 200
- [ ] No `// TODO` comment remains
- [ ] Test coverage added

---

### C-3: Remove hardcoded encryption key fallback in alien-memory

| Field | Value |
|-------|-------|
| **Severity** | Critical |
| **File** | `alien-memory/src/crypto.ts` |
| **Function** | `resolveKey` (line 3) |
| **Problem** | Hardcoded fallback key `'alien-memory-default-dev-key-32-bytes!'` is visible in source |
| **Effort** | Small (1 hour) |

**Implementation Plan:**

1. Remove the hardcoded fallback string.
2. Throw an explicit error when `ALIEN_MEMORY_ENCRYPTION_KEY` is unset:
   ```typescript
   function resolveKey(): Buffer {
       const raw = process.env.ALIEN_MEMORY_ENCRYPTION_KEY;
       if (!raw) {
           throw new Error(
               'ALIEN_MEMORY_ENCRYPTION_KEY is required in production. ' +
               'Set it to a 32+ byte string.'
           );
       }
       const key = Buffer.from(raw, 'utf8');
       if (key.length < 32) {
           throw new Error(
               `ALIEN_MEMORY_ENCRYPTION_KEY must be at least 32 bytes (got ${key.length})`
           );
       }
       return key.subarray(0, 32);
   }
   ```
3. Add `ALIEN_MEMORY_ENCRYPTION_KEY` to `.env.example` with a comment.
4. Update deployment docs (`docs/DEPLOYMENT_GUIDE.md`) to require this env var.

**Acceptance Criteria:**
- [ ] No hardcoded key in source
- [ ] Missing env var throws a clear error
- [ ] Short key throws a clear error
- [ ] `.env.example` updated
- [ ] Existing tests updated to set the env var in test setup

---

### C-1: Remove duplicate class definitions in runtime/evolution/skills.py

| Field | Value |
|-------|-------|
| **Severity** | Critical |
| **File** | `runtime/evolution/skills.py` |
| **Function** | Module-level (lines 478–527) |
| **Problem** | Second `SkillVersion`, `SkillEvolution`, and `SkillRegistry` class definitions override the canonical ones, making the entire evolution subsystem non-functional |
| **Effort** | Medium (3–4 hours) |

**Implementation Plan:**

1. **Read** `runtime/evolution/skills.py` fully (527 lines).
2. **Identify** all code that depends on the simplified types from lines 478–527:
   - Search for `SkillVersion(` constructor calls that use `major, minor, patch` fields.
   - Search for `SkillEvolution(` constructor calls that use the simplified schema.
   - Search for `SkillRegistry()` from the override (vs canonical `SkillRegistry` from `runtime/orchestration/skill_registry.py`).
3. **Check** `tests/unit/test_evolution.py` — 65 tests. Determine which tests use the
   simplified types and which use the canonical types.
4. **Remove** lines 478–527 (the override block).
5. **Adapt** any tests that relied on the simplified `SkillVersion` to use the canonical
   definition with `version_number`, `skill_id`, etc.
6. **Adapt** any tests that relied on the simplified `SkillRegistry` to use the canonical
   `SkillRegistry` from `runtime/orchestration/skill_registry.py`.
7. **Remove** the `try/except: pass` wrapper in `runtime/registration/registrar.py:74-75`
   that was masking this bug.
8. **Run** `python -m pytest tests/unit/test_evolution.py -v` to verify.
9. **Run** `python -m pytest tests/unit/test_phase4.py -v` to verify no regressions.
10. **Run** `python -m pytest tests/ -v` for full suite.

**Acceptance Criteria:**
- [ ] Lines 478–527 removed
- [ ] No duplicate `SkillVersion` or `SkillEvolution` classes in the codebase
- [ ] `SkillEvolutionTracker.register_skill()` no longer wrapped in try/except/pass
- [ ] All 65 evolution tests pass
- [ ] All 59 phase4 tests pass
- [ ] Full test suite passes
- [ ] Mesh smoke test passes (`npm run orchestrator:smoke`)

---

### H-2: Implement rate limiting for telemetry ingest endpoint

| Field | Value |
|-------|-------|
| **Severity** | High |
| **File** | `src/app/api/telemetry/ingest/route.ts` |
| **Function** | `checkSessionRateLimit` (line 175) |
| **Problem** | Always returns `true` — no rate limiting on telemetry ingestion |
| **Effort** | Medium (2–3 hours) |

**Implementation Plan:**

1. Read `src/middleware/rateLimiting.ts` to understand existing rate limiting patterns.
2. Read `src/server/utils/rateLimit.ts` for `getClientIp` and sliding window utilities.
3. Implement session-based rate limiting using the existing `slidingWindowStore` pattern
   from `src/server/security/waf.ts`:
   ```typescript
   const TELEMETRY_RATE_LIMIT = 120; // events per minute per session
   const TELEMETRY_WINDOW_MS = 60_000;

   async function checkSessionRateLimit(sessionId: string | undefined): Promise<boolean> {
       if (!sessionId) return true;
       const key = `telemetry:${sessionId}`;
       const now = Date.now();
       const windows = globalThis.__amcTelemetryWindows ?? new Map();
       globalThis.__amcTelemetryWindows = windows;
       const timestamps = (windows.get(key) ?? []).filter(t => now - t < TELEMETRY_WINDOW_MS);
       if (timestamps.length >= TELEMETRY_RATE_LIMIT) return false;
       timestamps.push(now);
       windows.set(key, timestamps);
       return true;
   }
   ```
4. In the POST handler, return 429 when rate limit is exceeded.
5. Remove the `// TODO` comment.
6. Add a test that verifies 429 after exceeding the limit.

**Acceptance Criteria:**
- [ ] Rate limit enforced at 120 events/minute per session
- [ ] 429 response with `Retry-After` header when exceeded
- [ ] No `// TODO` comment remains
- [ ] Test coverage added

---

### H-6: Add thread safety to CacheManager

| Field | Value |
|-------|-------|
| **Severity** | High |
| **File** | `runtime/cache/manager.py` |
| **Function** | `CacheManager` class (line 31) |
| **Problem** | No synchronization — concurrent access causes race conditions |
| **Effort** | Small (1–2 hours) |

**Implementation Plan:**

1. Add `import threading` at the top of the file.
2. Add `self._lock = threading.RLock()` in `__init__`.
3. Wrap `get`, `set`, `delete`, `_evict_lru`, `clear`, `stats` methods with `with self._lock:`.
4. Add a test in `tests/unit/test_cache.py` that spawns multiple threads and verifies
   consistency of hit/miss counts.

**Acceptance Criteria:**
- [ ] All public methods use `self._lock`
- [ ] Multi-threaded test passes without race conditions
- [ ] No performance degradation (RLock is reentrant)

---

## Sprint 2 — Production Data & Reliability (Week 2)

### H-1: Replace mock prices with real database lookups

| Field | Value |
|-------|-------|
| **Severity** | High |
| **File** | `src/app/api/prices/[entityId]/multi-currency/route.ts` |
| **Function** | `GETHandler` (line 97), `POSTHandler` (line 160) |
| **Problem** | Hardcoded `mockBasePrice = 499` instead of database lookup |
| **Effort** | Medium (3–4 hours) |

**Implementation Plan:**

1. Read `src/server/services/proceduresService.ts` and
   `src/server/services/priceManagementService.ts` to find the method that retrieves
   a procedure's base PLN price by ID.
2. Create a helper function:
   ```typescript
   async function getBasePricePln(entityId: string): Promise<number | null> {
       const procedure = await getProcedureById(entityId);
       if (!procedure || !procedure.pricePln) return null;
       return procedure.pricePln;
   }
   ```
3. Replace `const mockBasePrice = 499;` with `const basePrice = await getBasePricePln(entityId);`.
4. Handle `null` return with a 404 response.
5. Replace the batch mock (`499 + entityId.length`) with a batch query.
6. Remove both `// TODO` comments.
7. Add tests that verify correct prices are returned for known entity IDs.

**Acceptance Criteria:**
- [ ] GET endpoint returns real prices from database
- [ ] POST batch endpoint returns real prices
- [ ] 404 returned for non-existent entity IDs
- [ ] No `// TODO` comments remain
- [ ] ETag/Cache-Control headers preserved

---

### H-3: Fix dead code and private attribute access in ToolSynthesisEngine

| Field | Value |
|-------|-------|
| **Severity** | High |
| **File** | `runtime/synthesis/engine.py` |
| **Function** | `synthesize` (line 60) |
| **Problem** | Dead `for eid in ...: pass` loop, private attribute access `self._consolidation._analyzer`, inline import |
| **Effort** | Small (1–2 hours) |

**Implementation Plan:**

1. Add a public method to `ConsolidationEngine`:
   ```python
   def get_candidates(self, since=None, tags=None) -> List[PatternCandidate]:
       return self._analyzer.analyze(since=since, tags=tags)
   ```
2. Replace lines 64–71 in `synthesize()` with:
   ```python
   if candidates is None:
       await self._consolidation.consolidate()
       candidates = self._consolidation.get_candidates()
   ```
3. Remove the dead `for eid in ...: pass` loop.
4. Remove the inline `from runtime.consolidation.analyzer import EpisodeAnalyzer` import.
5. Run `python -m pytest tests/unit/test_phase4.py -v` to verify.

**Acceptance Criteria:**
- [ ] No dead code loop
- [ ] No private attribute access (`._analyzer`)
- [ ] No inline imports
- [ ] `get_candidates()` is a public method on `ConsolidationEngine`
- [ ] All phase4 tests pass

---

### H-5: Implement retry logic in PlaybookExecutor

| Field | Value |
|-------|-------|
| **Severity** | High |
| **File** | `runtime/playbooks/executor.py` |
| **Function** | `PlaybookExecutor.execute` (line 42) |
| **Problem** | `retries` is always 0 — `PlaybookRetryPolicy` is defined but never used |
| **Effort** | Medium (3–4 hours) |

**Implementation Plan:**

1. Read `runtime/playbooks/types.py` to understand `PlaybookRetryPolicy` fields
   (`max_retries`, `backoff_seconds`, `retry_on_error_types`).
2. Read `runtime/orchestration/planner.py` to understand `ExecutionDAG` and
   `ExecutionNode` structure for re-scheduling failed nodes.
3. After the initial `schedule()` call, identify failed tasks:
   ```python
   failed = [r for r in results if not r.success]
   ```
4. For each failed task, check the playbook step's retry policy:
   ```python
   for failed_result in failed:
       step = playbook.get_step(failed_result.task_id)
       if step and step.retry_policy:
           for attempt in range(step.retry_policy.max_retries):
               await asyncio.sleep(step.retry_policy.backoff_seconds * (attempt + 1))
               retry_result = await self._scheduler.schedule_single(failed_result.task_id, dag)
               if retry_result.success:
                   break
               retries += 1
   ```
5. Add `schedule_single` method to `ParallelScheduler` if it doesn't exist
   (or use `schedule` with a single-node DAG).
6. Update `PlaybookExecutionResult.retries` to reflect actual retry count.
7. Add a test in `tests/unit/test_phase4.py` that verifies retry behavior.

**Acceptance Criteria:**
- [ ] Failed steps are retried up to `max_retries`
- [ ] Backoff is applied between retries
- [ ] `retries` field in result reflects actual retry count
- [ ] Test covers retry-then-succeed and retry-then-fail scenarios

---

## Sprint 3 — Placeholder Elimination (Week 3)

### H-4: Implement or disable test execution stage

| Field | Value |
|-------|-------|
| **Severity** | High |
| **File** | `runtime/validation/pipeline.py` |
| **Function** | `TestExecutionStage.execute` (line 307) |
| **Problem** | Always returns `PASSED` with 0 tests run |
| **Effort** | Medium (3–4 hours) |

**Implementation Plan:**

1. Read the existing `ValidationPipeline` to understand stage interface and context.
2. Implement test execution via subprocess:
   ```python
   import subprocess

   def execute(self, context: Dict[str, Any]) -> StageResult:
       start = time.time()
       try:
           result = subprocess.run(
               ["python", "-m", "pytest", "--tb=short", "-q"],
               capture_output=True,
               text=True,
               timeout=300,
               cwd=context.get("workspace_root", "."),
           )
           duration = (time.time() - start) * 1000
           passed = result.returncode == 0
           return StageResult(
               stage_id=self.stage_id,
               stage_name=self.name,
               status=StageStatus.PASSED if passed else StageStatus.FAILED,
               duration_ms=duration,
               findings=[],
               metadata={
                   "tests_run": ...,
                   "passed": ...,
                   "failed": ...,
                   "stdout": result.stdout[-2000:],
                   "stderr": result.stderr[-2000:],
               },
           )
       except subprocess.TimeoutExpired:
           return StageResult(
               stage_id=self.stage_id,
               stage_name=self.name,
               status=StageStatus.FAILED,
               duration_ms=(time.time() - start) * 1000,
               findings=[{"type": "timeout", "message": "Test execution timed out (300s)"}],
               metadata={},
           )
   ```
3. Alternatively, if test execution is not needed in the Python validation pipeline
   (since `npm run test` covers the TS side), mark the stage as `SKIPPED` with a
   clear message instead of `PASSED`.

**Acceptance Criteria:**
- [ ] Stage no longer returns `PASSED` with 0 tests
- [ ] Either runs tests via subprocess or returns `SKIPPED` with explanation
- [ ] No `# placeholder` comment remains

---

### M-1: Wire or disable EngineeringAgent._generate_code

| Field | Value |
|-------|-------|
| **Severity** | Medium |
| **File** | `runtime/agents/core/engineering.py` |
| **Function** | `_generate_code` (line 126) |
| **Problem** | Returns placeholder `# Generated {language} code` as output |
| **Effort** | Medium (defer to Sprint 3 or later) |

**Implementation Plan:**

1. If LLM integration is planned, wire to the provider adapter stack in
   `mesh/provider_adapters.py`.
2. If not ready, return `success=False` with error `"Code generation not implemented"`:
   ```python
   return self._create_result(
       success=False,
       output={},
       error_message="Code generation not implemented — wire to LLM provider",
       duration_ms=0,
   )
   ```
3. Remove the `# In a real implementation` comment.

**Acceptance Criteria:**
- [ ] No placeholder output returned as success
- [ ] Either real generation or explicit "not implemented" error

---

### M-2: Wire or disable EngineeringAgent._review_code

| Field | Value |
|-------|-------|
| **Severity** | Medium |
| **File** | `runtime/agents/core/engineering.py` |
| **Function** | `_review_code` (line 147) |
| **Problem** | Returns generic placeholder findings |
| **Effort** | Medium |

**Implementation Plan:**

Same pattern as M-1. Either wire to LLM/static analysis or return
`success=False` with `"Code review not implemented"`.

**Acceptance Criteria:**
- [ ] No placeholder findings returned as success
- [ ] `# Placeholder review` comment removed

---

### M-3: Implement or remove RepositoryIndexer.index_file

| Field | Value |
|-------|-------|
| **Severity** | Medium |
| **File** | `runtime/repository/indexer.py` |
| **Function** | `index_file` (line 253) |
| **Problem** | `pass` — no-op placeholder |
| **Effort** | Medium (4–6 hours for AST integration) |

**Implementation Plan:**

1. If repository indexing is needed, integrate with `ast` module for Python files
   and a TS parser for TypeScript files.
2. If not needed, remove the method and add a `NotImplementedError` stub:
   ```python
   def index_file(self, file_path: Path, parse_result: Any) -> None:
       raise NotImplementedError("AST indexing not yet implemented")
   ```
3. Remove the `# placeholder implementation` comment.

**Acceptance Criteria:**
- [ ] Either functional indexing or explicit `NotImplementedError`
- [ ] No silent `pass`

---

### M-4: Implement or remove KnowledgeGraphBuilder.infer_dependencies

| Field | Value |
|-------|-------|
| **Severity** | Medium |
| **File** | `runtime/memory/graph.py` |
| **Function** | `infer_dependencies` (line 583) |
| **Problem** | `pass` — no-op |
| **Effort** | Medium |

**Implementation Plan:**

1. If dependency inference is needed, implement import statement parsing
   (regex-based for Python `import` / `from ... import`, TypeScript `import`).
2. If not needed, raise `NotImplementedError`.

**Acceptance Criteria:**
- [ ] Either functional inference or explicit `NotImplementedError`
- [ ] No silent `pass`

---

### M-5: Remove HashiCorp Vault placeholder claim

| Field | Value |
|-------|-------|
| **Severity** | Medium |
| **File** | `runtime/config/production.py` |
| **Function** | `SecretManager` class docstring (line 172) |
| **Problem** | Claims Vault support that doesn't exist |
| **Effort** | Small (15 min) |

**Implementation Plan:**

1. Remove `- HashiCorp Vault (placeholder)` from the docstring.
2. Or implement a `VaultSecretProvider` class if Vault integration is on the roadmap.

**Acceptance Criteria:**
- [ ] Docstring does not claim unimplemented features

---

### M-6: Fix PII regex statefulness in alien-memory

| Field | Value |
|-------|-------|
| **Severity** | Medium |
| **File** | `alien-memory/src/pii.ts` |
| **Function** | `detectPii`, `redactPii` |
| **Problem** | `/g` flag regexes with `.test()` have stateful `lastIndex` |
| **Effort** | Small (30 min) |

**Implementation Plan:**

1. Reset `lastIndex = 0` at the start of `redactPii` as well:
   ```typescript
   export function redactPii(content: string): string {
       EMAIL_PATTERN.lastIndex = 0;
       PHONE_PATTERN.lastIndex = 0;
       PESEL_PATTERN.lastIndex = 0;
       return content
           .replace(EMAIL_PATTERN, '[REDACTED_EMAIL]')
           .replace(PHONE_PATTERN, '[REDACTED_PHONE]')
           .replace(PESEL_PATTERN, '[REDACTED_NATIONAL_ID]');
   }
   ```
2. Alternatively, remove the `/g` flag and use `String.prototype.replaceAll()`
   with string patterns, or define fresh regex instances inside each function.

**Acceptance Criteria:**
- [ ] Repeated calls to `detectPii` and `redactPii` produce consistent results
- [ ] Test added that calls both functions in sequence on the same input

---

### M-7: Remove TODO from FigmaAgent generated code

| Field | Value |
|-------|-------|
| **Severity** | Medium |
| **File** | `runtime/agents/specialists/figma.py` |
| **Function** | `_generate_react_component` (line 122) |
| **Problem** | Generated code contains `// TODO: Add props based on design` |
| **Effort** | Small (30 min) |

**Implementation Plan:**

1. Generate props from the `design` dictionary:
   ```python
   props_lines = "\n".join(
       f"  {k}: {type(v).__name__};"
       for k, v in design.get("props", {}).items()
   )
   ```
2. If no props in design, omit the interface entirely or use `Record<string, unknown>`.

**Acceptance Criteria:**
- [ ] No `// TODO` in generated code
- [ ] Props generated from design dictionary when available

---

### M-8: Implement or disable SeoQualityScoringDashboard modals

| Field | Value |
|-------|-------|
| **Severity** | Medium |
| **File** | `src/components/admin/SeoQualityScoringDashboard.tsx` |
| **Function** | onClick handlers (lines 519, 539) |
| **Problem** | `alert('... to be implemented')` |
| **Effort** | Medium (2–3 hours) |

**Implementation Plan:**

1. If modals are needed, implement them using the existing design-system
   primitives (`src/design-system/primitives/`).
2. If not needed now, disable the buttons:
   ```tsx
   <button disabled title="URL input modal — coming soon">
   ```
3. Remove `// TODO` comments and `alert()` calls.

**Acceptance Criteria:**
- [ ] No `alert()` calls
- [ ] No `// TODO` comments
- [ ] Buttons either functional or disabled with tooltip

---

### M-9: Wire shadowMode.ts alert sending

| Field | Value |
|-------|-------|
| **Severity** | Medium |
| **File** | `src/domains/seo/monitoring/shadowMode.ts` |
| **Function** | Alert function (line 131) |
| **Problem** | `// TODO: Send to monitoring service` — only console.error |
| **Effort** | Medium (1–2 hours) |

**Implementation Plan:**

1. Import the alert infrastructure from `runtime/monitoring/alerts.py`
   or use a server-side API route to forward alerts.
2. Alternatively, use the existing Sentry integration (if configured via
   `SENTRY_DSN`) to capture critical SEO alerts.
3. Remove the `// TODO` comment.

**Acceptance Criteria:**
- [ ] Critical alerts sent to monitoring service (not just console)
- [ ] No `// TODO` comment

---

### M-10: Re-enable or remove redirectAudit.ts DB import

| Field | Value |
|-------|-------|
| **Severity** | Medium |
| **File** | `src/lib/redirectAudit.ts` |
| **Function** | Module-level (line 6) |
| **Problem** | Commented-out DB import with `// TODO` |
| **Effort** | Small (30 min) |

**Implementation Plan:**

1. If redirect rules are stored in DB, re-enable the import and query.
2. If not, remove the commented import line.

**Acceptance Criteria:**
- [ ] No commented-out import with `// TODO`

---

## Sprint 4 — Silent Failure Cleanup (Week 4+)

### L-1: Log watcher callback exceptions in BlackboardSlot

| Field | Value |
|-------|-------|
| **Severity** | Low |
| **File** | `runtime/collaboration/blackboard.py` |
| **Function** | `BlackboardSlot.write` (line 56) |
| **Problem** | `except Exception: pass` — watcher errors invisible |
| **Effort** | Small (15 min) |

**Implementation Plan:**

```python
except Exception as exc:
    import logging
    logging.getLogger("alien.blackboard").warning(
        "Watcher %s failed for slot %s key %s: %s",
        watcher.watcher_id, self.slot_id, key, exc
    )
```

**Acceptance Criteria:**
- [ ] Watcher exceptions logged at WARNING level
- [ ] Include watcher ID, slot ID, and key in log message

---

### L-2: Log evolution tracking failures in SkillRegistrar

| Field | Value |
|-------|-------|
| **Severity** | Low |
| **File** | `runtime/registration/registrar.py` |
| **Function** | `register_new_tools` (line 74) |
| **Problem** | `except Exception: pass` masks C-1 bug |
| **Effort** | Small (15 min) |

**Implementation Plan:**

1. **Depends on C-1 being fixed first.**
2. After C-1 fix, replace `except Exception: pass` with:
   ```python
   except Exception as exc:
       self._logger.warning(
           "Evolution tracking failed for skill %s: %s",
           registration.skill_id, exc
       )
   ```
3. Add `self._logger = logging.getLogger("alien.registrar")` in `__init__`.

**Acceptance Criteria:**
- [ ] Evolution failures logged at WARNING level
- [ ] Include skill ID and exception detail

---

### L-3: Log agent auto-discovery failures

| Field | Value |
|-------|-------|
| **Severity** | Low |
| **File** | `runtime/agents/registry.py` |
| **Function** | Auto-discovery block (lines 223–230) |
| **Problem** | Three nested `try/except: pass` |
| **Effort** | Small (20 min) |

**Implementation Plan:**

Add `logging.getLogger("alien.agent_registry").warning(...)` in each except block
with the module/agent name that failed.

**Acceptance Criteria:**
- [ ] All three except blocks log at WARNING level
- [ ] Include the failed module/agent identifier

---

### L-4: Log skill scoring evolution boost failures

| Field | Value |
|-------|-------|
| **Severity** | Low |
| **File** | `runtime/orchestration/skill_registry.py` |
| **Function** | `select_skills` (line 509) |
| **Problem** | `except Exception: pass` |
| **Effort** | Small (10 min) |

**Implementation Plan:**

Add `logger.debug(...)` in the except block with the skill ID that failed scoring.

**Acceptance Criteria:**
- [ ] Debug-level log with skill ID

---

### L-5: Add logging to monitoring alert send failures

| Field | Value |
|-------|-------|
| **Severity** | Low |
| **File** | `runtime/monitoring/alerts.py` |
| **Function** | `_send_alerts` (line 193) |
| **Problem** | Comment says "Log but don't fail" but no logging occurs |
| **Effort** | Small (10 min) |

**Implementation Plan:**

Add `logging.getLogger("alien.monitoring").error(...)` in the except block.

**Acceptance Criteria:**
- [ ] ERROR-level log with alert ID and channel type

---

### L-6: Add logging to memory persistence load failures

| Field | Value |
|-------|-------|
| **Severity** | Low |
| **Files** | `runtime/memory/episodic.py:429`, `runtime/memory/semantic.py:388`, `runtime/memory/graph.py:461`, `runtime/memory/templates.py:241` |
| **Problem** | All silently swallow exceptions during disk I/O |
| **Effort** | Small (30 min total) |

**Implementation Plan:**

Add `logging.getLogger("alien.memory").error(...)` in each except block with:
- File path being loaded
- Exception detail

**Acceptance Criteria:**
- [ ] All four files log at ERROR level on persistence failures
- [ ] Include file path and exception message

---

### L-7: Remove or wire the ALIEN.py Todo tool stub

| Field | Value |
|-------|-------|
| **Severity** | Low |
| **File** | `ALIEN.py` |
| **Function** | LangChain Tool definition (line 4663) |
| **Problem** | `func=lambda t: f"Created TODO: {t}"` — does nothing |
| **Effort** | Small (10 min) |

**Implementation Plan:**

1. If task tracking is needed, wire to a real task store.
2. If not, remove the Tool definition entirely.

**Acceptance Criteria:**
- [ ] No no-op tool stubs in the LangChain tool list

---

## Validation Protocol

After each sprint, run the full validation pipeline:

```bash
# Python tests
python -m pytest tests/ -v

# Mesh smoke test
npm run orchestrator:smoke

# TypeScript validation
npm run typecheck
npm run lint
npm run build
```

All four must pass before merging any remediation PR.

---

## Dependency Graph

```
C-1 ──► L-2 (must fix C-1 first)
C-2    (independent)
C-3    (independent)
H-1    (independent)
H-2    (independent)
H-3    (independent)
H-4    (independent)
H-5    (independent)
H-6    (independent)
M-1    (independent)
M-2    (independent)
M-3    (independent)
M-4    (independent)
M-5    (independent)
M-6    (independent)
M-7    (independent)
M-8    (independent)
M-9    (independent)
M-10   (independent)
L-1    (independent)
L-2    (depends on C-1)
L-3    (independent)
L-4    (independent)
L-5    (independent)
L-6    (independent)
L-7    (independent)
```

---

## Estimated Timeline

| Sprint | Duration | Findings | Total Effort |
|--------|----------|----------|--------------|
| S1 | Week 1 | C-1, C-2, C-3, H-2, H-6 | ~10 hours |
| S2 | Week 2 | H-1, H-3, H-5 | ~8 hours |
| S3 | Week 3 | H-4, M-1 through M-10 | ~16 hours |
| S4 | Week 4+ | L-1 through L-7 | ~2 hours |
| **Total** | **4 weeks** | **26 findings** | **~36 hours** |

---

## Appendix: Audit Methodology

- **Tracing:** Every subsystem was traced from entry point (`ALIEN.py`, `main.py`,
  `runtime/bootstrap.py`, `src/middleware.ts`) through execution paths.
- **Verification:** Files were read, imports verified, call sites checked via grep.
- **No assumptions:** File existence was not treated as implementation proof.
- **Scope:** All 31 subsystems, Phase 4 autonomous learning, TypeScript platform
  (`alien-agents/`, `alien-infrastructure/`, `alien-memory/`), and the Next.js application
  (`src/`).
- **Test coverage:** 531 Python unit tests, 48 integration tests, 18 e2e tests,
  24+ Playwright specs assessed for coverage gaps.
