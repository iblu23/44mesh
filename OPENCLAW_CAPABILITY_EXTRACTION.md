# OpenClaw Capability Extraction & AMC31 Architecture Evolution

> **Version:** 2026.07.03
> **Author:** Principal Evolution Architect
> **Classification:** MAJOR IMPROVEMENT
> **Status:** Analysis Complete — Implementation Roadmap Ready

---

## 1. Repository Overview

**OpenClaw** is a TypeScript-based personal AI assistant platform (20,954 files, ~58MB) that runs on user devices with multi-provider LLM support, extensive plugin architecture, and real-world tool execution.

### Architecture Summary

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Agent Core | `packages/agent-core/` | Agent loop, harness, compaction, session management |
| LLM Layer | `packages/llm-core/`, `src/llm/` | Multi-provider streaming, model registry |
| Context Engine | `src/context-engine/` | Pluggable context management lifecycle |
| Memory | `packages/memory-host-sdk/`, `extensions/active-memory/` | Multi-backend memory with embeddings, QMD |
| Tools | `src/tools/` | Tool planning, availability, execution |
| Extensions | 141+ extensions | Providers, channels, skills, MCP servers |
| Skills | `skills/` (30+ bundled) | Markdown-based skill definitions |
| Plugin SDK | `src/plugin-sdk/` | Extension API surface |

### Key Design Principles

- **Plugin-first architecture**: Core stays lean; capabilities ship as plugins
- **TypeScript strict**: No `any`, discriminated unions, closed codes
- **SQLite-only state**: No JSON/JSONL for runtime state
- **Context engine contracts**: Pluggable context management with host capability negotiation
- **Agent loop with hooks**: `beforeToolCall`, `afterToolCall`, `shouldStopAfterTurn`, `prepareNextTurn`, `getSteeringMessages`, `getFollowUpMessages`
- **Steering queue**: Mid-run message injection for subagent coordination
- **Tool-call repair**: Plain-text tool call promotion and stream normalization

---

## 2. Architecture Comparison

| Dimension | AMC31 | OpenClaw | Advantage |
|-----------|-------|---------|-----------|
| **Language** | Python 3.11+ | TypeScript ESM | AMC31 (Python for AI/ML) |
| **Subsystems** | 21 in 5 clusters | Flat modular packages | AMC31 (structured mesh) |
| **Agent Loop** | Linear pipeline (7-phase) | Event-stream loop with hooks | OpenClaw (richer lifecycle) |
| **Memory** | 3-tier (working/STM/LTM) | Pluggable memory host SDK | AMC31 (deeper tier model) |
| **Context Mgmt** | ContextWindow + ContextOptimizer | Pluggable ContextEngine contract | OpenClaw (formal contract) |
| **Compaction** | Not implemented (partial) | Multi-stage compaction with safeguards | OpenClaw (MAJOR gap) |
| **Tool Planning** | SafeToolRegistry | Descriptor-based planner with availability | OpenClaw (richer planning) |
| **Skill Routing** | 256D deterministic embeddings | Markdown skills + model invocation | AMC31 (deterministic routing) |
| **Sub-Agent Coord** | DAG scheduler + conflict resolver | Steering queue + leased delivery | AMC31 (DAG-based, more structured) |
| **Plugin System** | N/A | Full plugin SDK with 141+ extensions | OpenClaw (MAJOR gap) |
| **Security** | ComplianceGuard, PII scrubbing | Secret equality, browser auth, policy | AMC31 (medical-grade compliance) |
| **Session Mgmt** | ShortTermSession | Session DAG with branching | OpenClaw (branching sessions) |
| **Tool Repair** | N/A | Plain-text tool call promotion | OpenClaw (NOVEL) |
| **Steering** | N/A | Mid-run steering messages | OpenClaw (NOVEL) |
| **Context Pruning** | N/A | Cache-TTL based context pruning | OpenClaw (MAJOR gap) |

---

## 3. Capability Matrix

| Capability | AMC31 | OpenClaw | Classification |
|-----------|-------|---------|---------------|
| Agent loop with hooks | Partial (pipeline) | Full (beforeToolCall, afterToolCall, shouldStopAfterTurn, prepareNextTurn, getSteeringMessages, getFollowUpMessages) | **MAJOR IMPROVEMENT** |
| Context engine contract | ContextWindow class | Pluggable ContextEngine interface with bootstrap, ingest, assemble, compact, maintain, afterTurn | **MAJOR IMPROVEMENT** |
| Compaction system | Not implemented | Multi-stage with adaptive chunk ratio, quality repair, structured summaries | **BREAKTHROUGH** |
| Context pruning | Not implemented | Cache-TTL based with soft/hard trim, tool-result targeting | **MAJOR IMPROVEMENT** |
| Tool-call repair | Not implemented | Plain-text tool call parsing, promotion, stream normalization | **GOOD IMPROVEMENT** |
| Steering queue | Not implemented | Leased subagent result delivery with stale-lease recovery | **GOOD IMPROVEMENT** |
| Tool planning | SafeToolRegistry | Descriptor-based planner with availability evaluation, diagnostics | **GOOD IMPROVEMENT** |
| Session branching | Not implemented | Session DAG with branch summaries, compaction entries | **GOOD IMPROVEMENT** |
| Plugin architecture | Not implemented | Full plugin SDK with manifest, lifecycle, doctor contracts | **MAJOR IMPROVEMENT** |
| Memory embeddings | 256D deterministic | Multi-backend (LanceDB, wiki, core) with embedding models | REFERENCE |
| Multi-provider LLM | LangChain adapters | Native multi-provider with streaming, failover, retry | REFERENCE |
| Browser automation | Not implemented | CDP-based browser control with profiles, auth, maintenance | **OPTIONAL** |
| MCP support | Config only | Full MCP server + client support | REFERENCE |
| Skills as markdown | JSON skills.json | Markdown SKILL.md with model invocation | REFERENCE |
| Prompt templates | CoT/ReACT templates | PromptTemplate with argument formatting | REFERENCE |
| Reasoning levels | Not implemented | ThinkingLevel (off/minimal/low/medium/high/xhigh/max) | **GOOD IMPROVEMENT** |
| Abort/cancel | Not implemented | AbortSignal throughout agent loop | **GOOD IMPROVEMENT** |
| Usage tracking | OperationLog | Usage accumulator with cost tracking | REFERENCE |
| Deferred tool resolution | Not implemented | DeferredToolCallContext with hydration | **OPTIONAL** |
| Follow-up messages | Not implemented | getFollowUpMessages after agent would stop | **OPTIONAL** |

---

## 4. Feature Gap Analysis

### Critical Gaps in AMC31

| Gap | Impact | OpenClaw Solution | Priority |
|-----|--------|-------------------|----------|
| **No compaction system** | Context overflow in long sessions; no token budget management | Multi-stage compaction with adaptive chunk ratio, quality safeguards, structured summaries | P0 |
| **No context pruning** | Stale tool results consume context window; no cache-TTL eviction | Cache-TTL based pruning with soft trim (head/tail), hard clear, tool-result targeting | P0 |
| **No agent loop hooks** | Cannot intercept tool calls, steer mid-run, or adapt between turns | beforeToolCall, afterToolCall, shouldStopAfterTurn, prepareNextTurn, getSteeringMessages | P1 |
| **No context engine contract** | Context management is ad-hoc, not pluggable | Formal ContextEngine interface with lifecycle: bootstrap, ingest, assemble, compact, maintain | P1 |
| **No tool-call repair** | Model emits plain-text tool calls that fail silently | Plain-text tool call parsing, promotion to structured calls, stream normalization | P1 |
| **No session branching** | Cannot explore alternative paths or rollback to checkpoints | Session DAG with branch summaries, compaction entries, tree navigation | P2 |
| **No reasoning level control** | Cannot tune model thinking depth per task | ThinkingLevel enum with model-specific resolution | P2 |
| **No abort/cancel propagation** | Long-running tasks cannot be interrupted | AbortSignal throughout agent loop and tool execution | P2 |
| **No steering queue** | Sub-agent results cannot be injected mid-run | Leased steering with stale-lease recovery, deterministic ordering | P2 |

### Gaps Already Covered by AMC31 (No Action Needed)

- Skill routing (AMC31's 256D deterministic embeddings are superior)
- Security & compliance (AMC31's ComplianceGuard is medical-grade)
- Task decomposition (AMC31's DAG planner is more structured)
- Sub-agent orchestration (AMC31's 116+ agents with conflict resolution is deeper)
- Memory tiers (AMC31's 3-tier model is architecturally richer)
- Validation pipeline (AMC31's 5-stage pipeline is production-grade)

---

## 5. Components Worth Integrating

### 5.1 Compaction System (BREAKTHROUGH)

**Current AMC31 approach:** No compaction. Context grows unbounded until manual intervention.

**OpenClaw approach:** Multi-stage compaction with:
- Adaptive chunk ratio based on context window size
- Staged summarization (split oversized conversations into chunks)
- Quality repair with audit and fallback
- Structured summary format with file operations tracking
- Previous summary re-distillation
- Safety timeout with cancel propagation
- Post-compaction loop guard

**Advantages:**
- Prevents context overflow in long sessions
- Preserves critical information through structured summaries
- Tracks file operations across compaction boundaries
- Quality-audited summaries with fallback

**Recommended merged architecture:**
- Implement as an extension to System 7 (Persistent Memory & Context)
- Add `CompactionManager` class to `runtime/memory/compaction.py`
- Integrate with existing 3-tier memory as a promotion/demotion mechanism
- Use AMC31's `Result` type for error handling

**Migration complexity:** Medium — new module, no existing code changes
**Estimated effort:** 2-3 days

### 5.2 Context Pruning (MAJOR IMPROVEMENT)

**Current AMC31 approach:** `ContextOptimizer` in `runtime/memory/context.py` does basic token counting.

**OpenClaw approach:** Cache-TTL based pruning with:
- Soft trim (head/tail extraction with char budget)
- Hard clear (placeholder replacement)
- Tool-result targeting (allow/deny globs)
- Configurable TTL with keep-last-assistants
- CJK-aware character estimation

**Advantages:**
- Evicts stale tool results without losing recent context
- Preserves prompt cache friendliness
- Configurable per-tool pruning rules
- CJK-aware for international content (pl, en, de)

**Recommended merged architecture:**
- Extend `ContextOptimizer` in `runtime/memory/context.py`
- Add `ContextPruner` class with TTL-based eviction
- Integrate with existing `ContextWindow` class

**Migration complexity:** Low — extends existing module
**Estimated effort:** 1-2 days

### 5.3 Agent Loop Hooks (MAJOR IMPROVEMENT)

**Current AMC31 approach:** Linear 7-phase pipeline with no mid-phase interception.

**OpenClaw approach:** Rich hook system:
- `beforeToolCall`: Block or modify tool calls before execution
- `afterToolCall`: Override tool results after execution
- `shouldStopAfterTurn`: Graceful stop after current turn
- `prepareNextTurn`: Modify context/model/thinking between turns
- `getSteeringMessages`: Inject messages mid-run
- `getFollowUpMessages`: Continue after agent would stop

**Advantages:**
- Enables real-time agent steering
- Allows tool call policy enforcement
- Supports dynamic model switching between turns
- Enables follow-up task chaining

**Recommended merged architecture:**
- Add hook interfaces to `runtime/execution/engine.py`
- Create `runtime/execution/hooks.py` with hook registry
- Integrate with existing `ExecutionEngine.execute()` method
- Preserve 7-phase pipeline as the outer structure

**Migration complexity:** Medium — modifies execution engine
**Estimated effort:** 2-3 days

### 5.4 Context Engine Contract (MAJOR IMPROVEMENT)

**Current AMC31 approach:** `ContextWindow` and `ContextOptimizer` are concrete classes.

**OpenClaw approach:** Pluggable `ContextEngine` interface with:
- `bootstrap`: Initialize with historical context
- `ingest`/`ingestBatch`: Message ingestion
- `assemble`: Build model context under token budget
- `compact`: Reduce context with summarization
- `maintain`: Transcript maintenance
- `afterTurn`: Post-turn lifecycle
- `prepareSubagentSpawn`/`onSubagentEnded`: Subagent lifecycle
- Host capability negotiation

**Advantages:**
- Enables pluggable context management strategies
- Formal lifecycle contract
- Subagent context isolation/fork support
- Host capability negotiation

**Recommended merged architecture:**
- Create `runtime/memory/context_engine.py` with `ContextEngine` protocol
- Refactor existing `ContextWindow` to implement the protocol
- Add `DefaultContextEngine` as the default implementation
- Allow future plugins to register alternative engines

**Migration complexity:** Medium — refactors existing context management
**Estimated effort:** 2-3 days

### 5.5 Tool-Call Repair (GOOD IMPROVEMENT)

**Current AMC31 approach:** Not implemented. Model tool call failures are unrecoverable.

**OpenClaw approach:**
- `parseStandalonePlainTextToolCallBlocks`: Parse plain-text tool calls
- `promoteStandalonePlainTextToolCallMessage`: Promote to structured calls
- `normalizePlainTextToolCallStreamEvents`: Stream normalization
- `scrubOverCapPlainTextToolCallMessage`: Remove over-capacity calls

**Advantages:**
- Recovers from model formatting errors
- Improves tool call reliability
- Handles provider-specific tool call formats

**Recommended merged architecture:**
- Add `runtime/execution/tool_repair.py`
- Integrate with `SafeToolRegistry` (System 1)
- Add as pre-processing step in execution pipeline

**Migration complexity:** Low — new utility module
**Estimated effort:** 1 day

### 5.6 Reasoning Level Control (GOOD IMPROVEMENT)

**Current AMC31 approach:** No reasoning level control. All tasks use the same model settings.

**OpenClaw approach:** `ThinkingLevel` enum (off/minimal/low/medium/high/xhigh/max) with model-specific resolution.

**Advantages:**
- Tunes reasoning depth per task complexity
- Saves tokens for simple tasks
- Enables deep reasoning for complex tasks

**Recommended merged architecture:**
- Add `ThinkingLevel` enum to `runtime/configuration.py`
- Integrate with System 6 (Standardized Prompt Templating)
- Add per-skill reasoning level defaults

**Migration complexity:** Low — extends configuration
**Estimated effort:** 0.5 days

### 5.7 Abort/Cancel Propagation (GOOD IMPROVEMENT)

**Current AMC31 approach:** No cancel mechanism for long-running tasks.

**OpenClaw approach:** `AbortSignal` throughout agent loop, tool execution, and compaction.

**Advantages:**
- Enables user-initiated cancellation
- Prevents wasted computation
- Supports graceful shutdown

**Recommended merged architecture:**
- Add `CancellationToken` to `runtime/execution/engine.py`
- Integrate with `ExecutionEngine.execute()` and `OperationLog`
- Use Python's `threading.Event` or `asyncio.CancelledError`

**Migration complexity:** Low — extends execution engine
**Estimated effort:** 1 day

### 5.8 Steering Queue (GOOD IMPROVEMENT)

**Current AMC31 approach:** Sub-agent results delivered via `Aggregator` after completion.

**OpenClaw approach:** Leased steering queue with:
- Stale-lease recovery (5-minute TTL)
- Deterministic ordering for prompt cache friendliness
- Result text sanitization and truncation
- Per-item char limits with merged batch cap

**Advantages:**
- Non-blocking sub-agent result delivery
- Prompt-cache-friendly ordering
- Stale-lease recovery for resilience

**Recommended merged architecture:**
- Add `SteeringQueue` to `runtime/collaboration/steering.py`
- Integrate with existing `Blackboard` and `EventBridge`
- Use as enhancement to System 3 (Sub-Agent Orchestration)

**Migration complexity:** Low — new collaboration module
**Estimated effort:** 1 day

---

## 6. Components To Ignore

| Component | Reason |
|-----------|--------|
| Multi-provider LLM streaming | AMC31 uses IDE-native model connections; LangChain adapters suffice |
| Browser automation (CDP) | Not relevant to AMC31's medical platform domain |
| Channel plugins (Telegram, Discord, etc.) | Not relevant to AMC31's IDE-based workflow |
| MCP server support | AMC31 has its own MCP config; no need for full server implementation |
| Plugin SDK with 141+ extensions | AMC31's 21-subsystem mesh is more structured; flat plugins would dilute architecture |
| SQLite-only state policy | AMC31 uses PostgreSQL via Neon; this is a constraint, not a feature |
| Markdown-based skills | AMC31's JSON skills.json with 256D embeddings is superior for deterministic routing |
| Doctor/migration system | AMC31 has its own migration system (drizzle migrations) |
| ClawHub plugin marketplace | Not applicable to AMC31's private medical platform |
| TUI rendering | AMC31 operates within IDEs, not terminal UIs |
| Audio/video generation | Not relevant to AMC31's domain |
| Codex/OpenAI-specific integration | AMC31 is provider-agnostic via IDE |

---

## 7. Security Review

| Aspect | AMC31 | OpenClaw | Recommendation |
|--------|-------|---------|---------------|
| PII scrubbing | ComplianceGuard with PESEL, medical records | Secret equality, redact logging | Keep AMC31 (medical-grade) |
| Command blocking | Dangerous command list (rm -rf, sudo, etc.) | Policy-based tool availability | Keep AMC31, add tool availability diagnostics |
| Sandboxing | CompositeSandbox (fs, network, process) | Browser CDP auth, profile isolation | Keep AMC31 (broader scope) |
| Secret management | Secret patterns in ComplianceGuard | Secret input normalization, API key resolution | Reference OpenClaw's API key rotation pattern |
| GDPR/HIPAA | Full compliance tiers | Not applicable | Keep AMC31 (domain-specific) |
| Prompt injection | Not explicitly handled | Sanitize for prompt literal, wrap prompt data block | **ADOPT** OpenClaw's prompt sanitization |

**Security Recommendation:** Adopt OpenClaw's `sanitizeForPromptLiteral` and `wrapPromptDataBlock` patterns to prevent prompt injection when injecting sub-agent results into parent context.

---

## 8. Performance Review

| Metric | AMC31 | OpenClaw | Recommendation |
|--------|-------|---------|---------------|
| Context token management | Unbounded | Token budget with compaction | **ADOPT** compaction (P0) |
| Prompt cache friendliness | N/A | Deterministic ordering for caches | **ADOPT** in steering queue |
| Stale result eviction | N/A | Cache-TTL based pruning | **ADOPT** context pruning (P0) |
| Parallel tool execution | DAG scheduler | Sequential + parallel modes | Keep AMC31 (DAG is richer) |
| Model retry/failover | Not implemented | maxRetries, maxRetryDelayMs, timeoutMs | **ADOPT** retry configuration |
| Usage tracking | OperationLog with tool calls | Usage accumulator with cost tracking | Keep AMC31, add cost tracking |

---

## 9. Memory Improvements

### Current AMC31 Memory Architecture
- **3-tier:** Working (LRU+TTL) → Short-term (session, 24h) → Long-term (SemanticIndex + EpisodicMemory + KnowledgeGraph)
- **Promotion/demotion:** Between tiers based on access patterns
- **Context:** `ContextWindow` + `ContextOptimizer` with token estimation

### Recommended Enhancements from OpenClaw

1. **Compaction Manager** (P0)
   - Add `runtime/memory/compaction.py`
   - Multi-stage summarization with adaptive chunk ratio
   - Quality audit with fallback
   - File operations tracking across compaction boundaries
   - Previous summary re-distillation
   - Integrate as promotion mechanism: when STM exceeds budget, compact into LTM

2. **Context Pruner** (P0)
   - Extend `runtime/memory/context.py`
   - Cache-TTL based eviction for stale tool results
   - Soft trim (head/tail extraction) and hard clear (placeholder)
   - Per-tool allow/deny rules
   - CJK-aware character estimation (important for pl locale)

3. **Context Engine Protocol** (P1)
   - Add `runtime/memory/context_engine.py`
   - Formal `ContextEngine` protocol with lifecycle methods
   - Refactor `ContextWindow` to implement protocol
   - Enable future pluggable context strategies

4. **Session Branching** (P2)
   - Add `runtime/memory/branching.py`
   - Session DAG with branch summaries
   - Checkpoint/rollback support
   - Compaction entries as DAG nodes

---

## 10. Planning Improvements

### Current AMC31 Planning
- `DependencyGraph` with topological sort
- `ExecutionNode` with level, parallel groups
- Critical path analysis
- Task decomposition strategies

### Recommended Enhancements from OpenClaw

1. **Prepare Next Turn** (P1)
   - Add `prepareNextTurn` hook to execution engine
   - Allows dynamic context/model/thinking adjustment between turns
   - Enables adaptive planning based on intermediate results

2. **Should Stop After Turn** (P1)
   - Add `shouldStopAfterTurn` hook
   - Enables graceful stop when context is near-full
   - Prevents forced termination vs. clean exit

3. **Follow-up Messages** (P2)
   - Add `getFollowUpMessages` hook
   - Enables task chaining after agent would stop
   - Supports multi-step workflows without manual restart

---

## 11. Tool Improvements

### Current AMC31 Tools
- `SafeToolRegistry` (System 1) with guardrails
- `infrastructure/safe_tools.py` with hardened sandbox
- `skills/allowed_commands.json` command allowlist

### Recommended Enhancements from OpenClaw

1. **Tool Planner with Availability** (P1)
   - Add `runtime/execution/tool_planner.py`
   - Descriptor-based tool planning with availability evaluation
   - Hidden tools with diagnostics (not errors)
   - Deterministic sorting for cache friendliness

2. **Tool-Call Repair** (P1)
   - Add `runtime/execution/tool_repair.py`
   - Plain-text tool call parsing and promotion
   - Stream normalization for provider-specific formats
   - Over-capacity tool call scrubbing

3. **Deferred Tool Resolution** (P2)
   - Add `resolveDeferredTool` hook
   - Hydrate deferred tools after provider-visible set is established
   - Enables lazy tool loading for large tool sets

4. **Tool Execution Modes** (P2)
   - Add `ToolExecutionMode` (sequential/parallel) per tool
   - Some tools require sequential execution (file writes)
   - Others can run in parallel (read-only queries)

---

## 12. Agent Improvements

### Current AMC31 Agents
- 116+ agents in 5 categories
- `BaseAgent` with `execute`, `can_handle`, `health_check`
- `AgentRegistry` with auto-discovery
- Conflict resolution strategies

### Recommended Enhancements from OpenClaw

1. **Agent Loop Hooks** (P1)
   - Add hook system to `BaseAgent.execute()`
   - `beforeToolCall`/`afterToolCall` for tool interception
   - `shouldStopAfterTurn` for graceful termination
   - `getSteeringMessages` for mid-run injection

2. **Reasoning Level per Agent** (P2)
   - Add `thinking_level` property to `BaseAgent`
   - Default per agent type (e.g., `MedicalAgent` → high, `ContentWriter` → medium)
   - Overridable per task

3. **Agent Steering Queue** (P2)
   - Add `SteeringQueue` to `runtime/collaboration/`
   - Leased sub-agent result delivery
   - Stale-lease recovery
   - Deterministic ordering for cache friendliness

---

## 13. Execution Improvements

### Current AMC31 Execution
- `ExecutionEngine` with sandboxing, permissions, audit, recovery
- `CompositeSandbox` (filesystem, network, process)
- `RecoveryManager` with rollback strategies
- `ResourceMonitor` with quotas

### Recommended Enhancements from OpenClaw

1. **Abort/Cancel Propagation** (P2)
   - Add `CancellationToken` to execution engine
   - Propagate through sandbox, tools, and agent loop
   - Support graceful and immediate cancellation

2. **Retry Configuration** (P2)
   - Add `RetryConfig` (maxRetries, maxRetryDelayMs, timeoutMs)
   - Per-tool and per-agent retry policies
   - Exponential backoff with jitter

3. **Usage Accumulator** (P2)
   - Add cost tracking to `OperationLog`
   - Track input/output/cache tokens per tool call
   - Aggregate per agent and per session

---

## 14. Prompt Improvements

### Current AMC31 Prompts
- System 6: Standardized Prompt Templating
- CoT/ReACT templates
- Intent/context/constraints capture

### Recommended Enhancements from OpenClaw

1. **Prompt Sanitization** (P1)
   - Add `sanitizeForPromptLiteral` to `runtime/configuration.py`
   - Prevent prompt injection when injecting sub-agent results
   - `wrapPromptDataBlock` for structured data injection

2. **Prompt Template Arguments** (P2)
   - Add argument formatting to prompt templates
   - `formatPromptTemplateInvocation` with placeholder substitution
   - Enables parameterized prompt templates

3. **Compaction Instructions** (P2)
   - Add structured compaction instruction generation
   - `composeSplitTurnInstructions` for partial turn compaction
   - `resolveCompactionInstructions` for model-specific instructions

---

## 15. Learning Improvements

### Current AMC31 Learning
- Autonomous learning pipeline (architectural invariant)
- Task history with `TaskHistory` retriever
- Pattern extraction from completed tasks

### Recommended Enhancements from OpenClaw

1. **Compaction as Learning** (P1)
   - Compaction summaries become episodic memory entries
   - File operations tracking provides learning signal
   - Previous summary re-distillation enables iterative refinement

2. **Context Engine After-Turn** (P2)
   - `afterTurn` hook for post-turn learning extraction
   - Capture reusable patterns from completed turns
   - Feed into existing autonomous learning pipeline

---

## 16. Runtime Improvements

### Current AMC31 Runtime
- `runtime/bootstrap.py` for initialization
- `runtime/configuration.py` for hierarchical config
- `runtime/dependency_graph.py` for cycle detection

### Recommended Enhancements from OpenClaw

1. **Context Engine Runtime Settings** (P2)
   - Add `ContextEngineRuntimeSettings` with mode tracking
   - `normal`/`fallback`/`degraded` modes
   - Fallback reason codes for diagnostics

2. **Host Capability Negotiation** (P2)
   - Add `ContextEngineHostCapability` enum
   - `bootstrap`, `assemble-before-prompt`, `after-turn`, `maintain`, `compact`
   - Engines declare required capabilities; host validates

---

## 17. Suggested New Subsystems

### 17.1 Execution Intelligence (Optional Subsystem 29)

**Purpose:** Enhance the execution pipeline with hooks, retry, abort, and tool repair.

**Cluster:** Cognitive (extends Systems 1, 3, 6)

**Modules:**
- `runtime/execution/hooks.py` — Hook registry and invocation
- `runtime/execution/tool_repair.py` — Tool-call repair utilities
- `runtime/execution/tool_planner.py` — Descriptor-based tool planning
- `runtime/execution/cancel.py` — Cancellation token propagation

**Integration:** Extends System 1 (SafeToolRegistry) and System 3 (SubAgentOrchestration)

**Migration:** Additive — no existing code changes

### 17.2 Context Intelligence (Optional Subsystem 30)

**Purpose:** Pluggable context management with compaction, pruning, and branching.

**Cluster:** Cognitive (extends System 7)

**Modules:**
- `runtime/memory/compaction.py` — Multi-stage compaction manager
- `runtime/memory/context_pruner.py` — Cache-TTL based context pruning
- `runtime/memory/context_engine.py` — Pluggable context engine protocol
- `runtime/memory/branching.py` — Session DAG with branching

**Integration:** Extends System 7 (Persistent Memory & Context)

**Migration:** Refactors `ContextWindow` to implement `ContextEngine` protocol

### 17.3 Adaptive Planning (Optional Subsystem 31)

**Purpose:** Dynamic plan adjustment based on intermediate results.

**Cluster:** Cognitive (extends System 3)

**Modules:**
- `runtime/orchestration/adaptive.py` — Adaptive planning with `prepareNextTurn`
- `runtime/orchestration/steering.py` — Steering queue for mid-run injection
- `runtime/orchestration/followup.py` — Follow-up message handling

**Integration:** Extends System 3 (Sub-Agent Orchestration)

**Migration:** Additive — enhances existing planner

---

## 18. Implementation Roadmap

### Phase 1: Critical Gaps (P0) — 1 week

| Task | Files | Effort | Dependencies |
|------|-------|--------|-------------|
| Compaction Manager | `runtime/memory/compaction.py` | 2-3 days | None |
| Context Pruner | `runtime/memory/context_pruner.py` | 1-2 days | None |
| Integrate with MemoryManager | `runtime/memory/manager.py` | 0.5 days | Compaction + Pruner |

### Phase 2: High Priority (P1) — 1 week

| Task | Files | Effort | Dependencies |
|------|-------|--------|-------------|
| Agent Loop Hooks | `runtime/execution/hooks.py` | 2-3 days | None |
| Context Engine Protocol | `runtime/memory/context_engine.py` | 2 days | None |
| Tool-Call Repair | `runtime/execution/tool_repair.py` | 1 day | None |
| Prompt Sanitization | `runtime/configuration.py` | 0.5 days | None |
| Tool Planner | `runtime/execution/tool_planner.py` | 1 day | None |

### Phase 3: Medium Priority (P2) — 1 week

| Task | Files | Effort | Dependencies |
|------|-------|--------|-------------|
| Reasoning Level Control | `runtime/configuration.py` | 0.5 days | None |
| Abort/Cancel Propagation | `runtime/execution/cancel.py` | 1 day | None |
| Steering Queue | `runtime/collaboration/steering.py` | 1 day | None |
| Session Branching | `runtime/memory/branching.py` | 2 days | Compaction |
| Retry Configuration | `runtime/execution/engine.py` | 1 day | None |
| Follow-up Messages | `runtime/orchestration/followup.py` | 0.5 days | Hooks |

### Phase 4: Optional Subsystems — 1 week

| Task | Files | Effort | Dependencies |
|------|-------|--------|-------------|
| Subsystem 29: Execution Intelligence | `runtime/execution/` | 2 days | Phase 2 |
| Subsystem 30: Context Intelligence | `runtime/memory/` | 2 days | Phase 1+2 |
| Subsystem 31: Adaptive Planning | `runtime/orchestration/` | 2 days | Phase 2 |

---

## 19. Dependency Graph

```
Phase 1 (P0):
  Compaction Manager ──┐
  Context Pruner ──────┤── MemoryManager Integration
                       │
Phase 2 (P1):          │
  Agent Loop Hooks ────┤
  Context Engine ──────┤── Context Engine Protocol
  Tool-Call Repair ────┤
  Prompt Sanitization ─┤
  Tool Planner ────────┘

Phase 3 (P2):
  Reasoning Level ─────┐
  Abort/Cancel ────────┤
  Steering Queue ──────┤── Session Branching
  Retry Config ────────┤
  Follow-up Messages ──┘

Phase 4 (Optional):
  Subsystem 22 (Exec Intelligence) ── depends on Phase 2
  Subsystem 23 (Context Intelligence) ── depends on Phase 1+2
  Subsystem 24 (Adaptive Planning) ── depends on Phase 2
```

---

## 20. Integration Risk Report

| Risk | Severity | Mitigation |
|------|----------|------------|
| Compaction summary quality degradation | Medium | Quality audit with fallback (from OpenClaw) |
| Context pruning removes needed data | Low | Keep-last-assistants + configurable TTL |
| Hook system adds latency to tool execution | Low | Hooks are optional and async |
| Context engine protocol breaks existing ContextWindow | Medium | Adapter pattern — wrap existing class |
| Tool-call repair adds false positives | Low | Conservative parsing with validation |
| Session branching increases memory usage | Medium | Branch TTL with auto-cleanup |
| Steering queue delivers stale results | Low | Stale-lease recovery (5-min TTL) |
| Abort propagation interrupts mid-write | Medium | Graceful cancellation with rollback |
| New subsystems break 21-subsystem identity | **Critical** | Number as 22-24 (optional, additive) |
| Plugin architecture dilutes mesh structure | **Critical** | Do NOT adopt flat plugin model |

---

## 21. Final Architecture Recommendation

### AMC31 Version 2 — Evolution Summary

The evolved AMC31 system retains its 21-subsystem mesh identity while gaining:

1. **Compaction System** (from OpenClaw's multi-stage compaction)
   - Prevents context overflow in long sessions
   - Structured summaries with file operation tracking
   - Quality-audited with fallback

2. **Context Pruning** (from OpenClaw's cache-TTL pruning)
   - Evicts stale tool results
   - Soft trim (head/tail) and hard clear
   - CJK-aware for international content

3. **Agent Loop Hooks** (from OpenClaw's hook system)
   - beforeToolCall, afterToolCall, shouldStopAfterTurn
   - prepareNextTurn, getSteeringMessages, getFollowUpMessages
   - Preserves 7-phase pipeline as outer structure

4. **Context Engine Protocol** (from OpenClaw's ContextEngine interface)
   - Pluggable context management lifecycle
   - Host capability negotiation
   - Subagent context isolation/fork

5. **Tool-Call Repair** (from OpenClaw's repair utilities)
   - Recovers from model formatting errors
   - Plain-text tool call promotion
   - Stream normalization

6. **Three Optional Subsystems** (29: Execution Intelligence, 30: Context Intelligence, 31: Adaptive Planning)
   - Additive — do not replace existing subsystems
   - Extend Cognitive cluster
   - Preserve cluster boundaries and communication rules

### What Does NOT Change

- 31 subsystem mesh structure
- 5-cluster topology (Cognitive → Infrastructure → Growth/Polish → Orchestrator)
- Deterministic semantic routing (256D embeddings)
- Skill registry and routing algorithm
- 7-phase pipeline (Analyze → Prune → Upgrade → Optimize → Validate → Polish → Growth)
- 116+ sub-agents and their assignments
- ComplianceGuard and medical-grade security
- 3-tier memory architecture (working/STM/LTM)
- DAG-based task decomposition
- Event bus with cluster isolation
- Result type for railway-oriented error handling

### Success Metric

The final evolved system feels like **"AMC31 Version 2"** — not **"AMC31 rebuilt using OpenClaw."**

The identity, architecture, and design philosophy of AMC31 remain dominant. OpenClaw's contributions are absorbed as implementation patterns and utility modules within AMC31's existing subsystem boundaries.

---

*End of Document — OpenClaw Capability Extraction v2026.07.03*
