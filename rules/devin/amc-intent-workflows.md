---
trigger: model_decision
description: Intent-driven workflow procedures for the ALIEN 31 Mesh — no separate commands required
---

# Intent-Driven Workflows

All workflow procedures are triggered by user intent through the mesh's semantic
routing (Subsystem 2) and automatic agent assignment (Subsystem 3). No separate
slash commands are required. The mesh detects intent from the user's natural
language and automatically applies the appropriate procedure.

## Intent → Procedure Mapping

### Intent: "write tests" / "test this" / "TDD" / "test-driven"
**Skill routed:** `tdd_workflow`
**Procedure:** Red-Green-Refactor cycle
1. Scaffold interfaces (types, signatures, no implementation)
2. Write tests first — unit (Vitest), integration (Vitest), E2E (Playwright)
3. Run tests — must FAIL (RED)
4. Write minimal implementation to pass tests (GREEN)
5. Refactor — improve quality without changing behavior
6. Verify coverage: `npm run test:coverage` — 80%+ overall, 100% critical paths

### Intent: "verify" / "check everything" / "pre-commit" / "before push"
**Skill routed:** `verification_loop`
**Procedure:** Sequential verification (stop on first failure)
1. Build: `npm run build`
2. TypeCheck: `npm run typecheck`
3. Lint: `npm run lint`
4. Tests: `npm run test`
5. Console.log audit on modified files
6. Git status review

### Intent: "plan" / "design this" / "how should we approach"
**Skill routed:** `task_management` + `code_analysis`
**Procedure:** Structured planning (no code written until approved)
1. Restate requirements to confirm understanding
2. Identify risks, dependencies, files to modify
3. Create step-by-step implementation plan with phases
4. Estimate complexity and test impact
5. Wait for user confirmation before writing code

### Intent: "code review" / "review changes" / "security review"
**Skill routed:** `verification_loop` + `security_audit`
**Procedure:** Severity-first review
1. Identify changed files: `git diff --name-only HEAD`
2. Check CRITICAL: hardcoded secrets, injection, missing auth, PII in logs
3. Check HIGH: function/file size, deep nesting, missing error handling, console.log
4. Check MEDIUM: missing tests, accessibility, performance, naming
5. Report grouped by file and severity

### Intent: "fix build" / "build errors" / "type errors"
**Skill routed:** `code_analysis` + `file_editing`
**Procedure:** Incremental fix
1. Run build, parse errors
2. For each error: show context, explain, fix, re-run build
3. Stop if new errors introduced or 3 failed attempts on same error

### Intent: "refactor" / "clean up" / "remove dead code"
**Skill routed:** `code_analysis` + `file_editing`
**Procedure:** Safe deletion with test verification
1. Analyze dead code (knip, depcheck, ts-prune)
2. Categorize: safe to remove, needs review, keep
3. For each safe deletion: run tests, delete, re-run tests, rollback if fail

### Intent: "coverage" / "test coverage" / "missing tests"
**Skill routed:** `tdd_workflow` + `testing`
**Procedure:** Coverage gap analysis
1. Run `npm run test:coverage`
2. Identify files below 80%
3. Analyze untested paths, generate appropriate test types
4. Verify new tests pass, show before/after metrics

### Intent: "E2E" / "end-to-end" / "playwright"
**Skill routed:** `testing`
**Procedure:** Critical flow E2E generation
1. Identify critical flows (consultation, pricing, contact, admin, i18n)
2. Generate Playwright tests in `tests/e2e/`
3. Execute across browsers (chromium, firefox, webkit)
4. Capture artifacts for failures, identify flaky tests

### Intent: "learn" / "extract patterns" / "what did we learn"
**Skill routed:** `continuous_learning`
**Procedure:** Session pattern extraction
1. Analyze session for: error resolutions, debugging techniques, workarounds, conventions
2. Extract generalizable patterns with problem/solution/example
3. Save as learned skills for future routing
4. Skip trivial fixes and already-documented patterns

### Intent: "checkpoint" / "save state" / "safe point"
**Skill routed:** `strategic_compact` + `task_management`
**Procedure:** Git-based checkpointing
1. Run quick verify (typecheck + lint)
2. Create git stash or commit with "checkpoint:" prefix
3. Log checkpoint with timestamp and git ref

### Intent: "eval" / "evaluation" / "quality assessment"
**Skill routed:** `eval_harness`
**Procedure:** Eval-driven development
1. Define eval: capability/regression type, grader, pass criteria
2. Run eval against current codebase
3. Compare to baseline, track metrics (pass@k)
4. Report results with recommendations

### Intent: "orchestrate" / "multi-step" / "coordinate agents"
**Skill routed:** `antigravity_orchestrator` + `task_management`
**Procedure:** Sequential agent coordination
1. Classify workflow type (feature, bugfix, refactor, security)
2. Create handoff documents between agents
3. Execute agents sequentially with context passing
4. Collect outputs into final report

### Intent: "update docs" / "sync documentation"
**Skill routed:** `code_analysis`
**Procedure:** Documentation sync
1. Extract scripts from package.json
2. Extract env vars from .env.example
3. Generate/update contrib and runbook docs
4. Flag obsolete docs for manual review

### Intent: "update codemaps" / "architecture docs"
**Skill routed:** `code_analysis`
**Procedure:** Architecture documentation update
1. Scan source files for imports, exports, dependencies
2. Generate token-lean codemaps for architecture/backend/frontend/models
3. Calculate diff from previous, request approval if >30% changed
4. Save to ai-docs/ with freshness timestamp

### Intent: "security" / "security audit" / "vulnerabilities"
**Skill routed:** `security_audit` + `alien_security`
**Procedure:** Deep security analysis
1. Secrets management check (no hardcoded keys, env vars only)
2. Input validation (Zod schemas, SQL injection, XSS, CSRF)
3. Authentication & authorization (JWT, RBAC, TOTP, Argon2)
4. GDPR/PII compliance (no PII in logs, consent mechanisms)
5. Report with severity, location, and fixes

## Key Principle

The user never needs to type a command. The mesh detects intent from natural
language and automatically applies the correct procedure. Skills are routed by
semantic similarity (Subsystem 2), agents are assigned by capability matching
(Subsystem 3), and rules are triggered by model decision.

The only explicit workflow is `/use-alien` which serves as the on-demand mesh
verification handshake — all other workflows are intent-driven.
