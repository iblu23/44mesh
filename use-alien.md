---
description: "MANDATORY: Invoke when user says 'use alien', 'use 41 system mesh', 'engage 41 mesh', 'run the mesh', 'use 37 mesh' (legacy), 'use 31 mesh' (legacy), 'use 21 mesh' (legacy), or any similar phrase — also auto-invokes on every prompt via always-on semantic routing"
---

# Use ALIEN

Invoke this workflow when the user says "use alien" (or any phrase that
asks to engage the 41-system mesh for the current request). The mesh is also
always-on via `.windsurfrules` / `.github/copilot-instructions.md` — this workflow
is the explicit, on-demand handshake that proves the mesh is live and surfaces the
routed skills and assigned sub-agents for the prompt.

## When to use

- **Always.** The 41-system mesh is always-on for every prompt via semantic
  intent routing in `.windsurfrules`. No trigger phrase is required — the mesh
  automatically detects intent, selects skills, assigns sub-agents, and
  activates subsystems on every user prompt.
- User explicitly says "use alien", "run the mesh", "engage 41 mesh",
  "use the 41 system mesh", "engage 37 mesh" (legacy),
  "use the 37 system mesh" (legacy), "engage 31 mesh" (legacy),
  "use the 31 system mesh" (legacy), or any similar phrase — with or
  without a leading slash. This triggers the explicit handshake (mesh probe
  + summary) in addition to the always-on routing.
- User wants confirmation that the 41-system mesh is integrated and working in
  the `/home/iblu/ALIEN` directory before proceeding with a task.

## Long & Complex Prompt Protocol (MANDATORY — NEVER SKIP)

When a prompt is long, complex, or contains multiple requirements, the
mesh MUST engage with extra rigour. **Prompt length or complexity is never
a reason to skip the mesh — it is a reason to engage it more thoroughly.**

### Decomposition rules

1. **Read the entire prompt.** Never truncate, skim, or skip any part of
   a long prompt. If the prompt exceeds typical length, read it in full
   before any action.
2. **Decompose into discrete requirements.** Break the prompt into a
   numbered list of individual tasks, constraints, or questions. Each
   item must be addressable independently.
3. **Restate intent.** Before any code changes or tool calls, restate the
   user's intent in a concise structured summary:
   - **Primary goal:** What the user wants achieved
   - **Constraints:** What must not be violated (stack rules, security,
     performance, medical compliance)
   - **Implicit requirements:** What the user expects but didn't state
     explicitly (testing, lint, typecheck, i18n, accessibility)
4. **Requirement checklist.** Enumerate every requirement from the
   decomposition. Track each as ✓ (addressed), ⏸ (in progress), or
   ○ (pending) throughout the task.
5. **No skipping.** The 41-system mesh pre-computation protocol (Step 0),
   mesh probe (Step 1), and 6 parallel agent assignment (Step 4) are
   **mandatory for every prompt** — especially long and complex ones.
   A long prompt does not justify skipping context loading or mesh
   engagement; it makes them more critical.
6. **Ambiguity resolution.** If a long prompt contains ambiguous or
   conflicting requirements, ask the user for clarification before
   proceeding. Do not guess or silently pick one interpretation.

### Anti-skip enforcement

- **Never** skip Step 0 (pre-computation) because "the prompt is too long
   to read all those files too." The files provide the context needed to
   understand the prompt correctly.
- **Never** skip the mesh probe (Step 1) because "the task is urgent."
   The probe takes seconds and validates all 43 subsystems.
- **Never** reduce parallel agent assignment below 4 because "the prompt
   is simple enough for one agent." The 8-agent mandate is unconditional.
- **Never** skip the 41-Mesh Task Summary (Step 6) because "the response
   is already long." The summary is mandatory for every turn.

## Steps

0. **Pre-computation protocol — progressive shard-based loading (MANDATORY,
   before any thinking, reading, or code changes).** With every task, before
   anything else, load context using the 2-wave progressive strategy.

   **Wave 1 (always — ~2.5K tokens):**
   1. `ECC-ALIEN-MASTER-DOCS-ESSENCE.md` — compressed context reduction layer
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

   **Dynamic shard loading (Phase 2):** The probe classifies the prompt
   into a task type (bugfix, feature, security, design, default) and
   outputs `recommended_shards` in the probe result. Based on the
   classification, load context shards from `alien-context/shards/`
   instead of full pre-computation files:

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

   **Indexed pre-computation (Phase 4.8):** As an alternative to reading
   multiple files, `ai-config/PRE_COMPUTATION_INDEXED.md` merges all
   pre-computation content into a single indexed file with section anchors
   ([STACK], [MESH], [ARCH], [FILEMAP], [ROADMAP], [NEXT], [SECURITY],
   [SEO], [DESIGN]). Read only the sections relevant to the task type:

   | Task Type | Sections | Est. Lines |
   |-----------|----------|------------|
   | bugfix | STACK, MESH, ARCH, FILEMAP, NEXT | ~300 |
   | feature | STACK, MESH, ARCH, ROADMAP, NEXT | ~300 |
   | security | STACK, MESH, SECURITY, NEXT | ~200 |
   | design | STACK, MESH, DESIGN, FILEMAP | ~250 |
   | default | STACK, MESH, ARCH, NEXT | ~250 |

   **Hash-based skip (Phase 2):** The probe output includes
   `content_hash` for each pre-computation file (in
   `context_preload.file_hashes` in compact mode, or
   `context_preload.file_status.*.content_hash` in full mode). If the
   hash matches the previous turn's hash for the same file, the agent
   may skip re-reading that file and reference the previously loaded
   content. This saves ~12K tokens on consecutive turns where no files
   have changed. To force a full re-read, set
   `ALIEN_PRECOMPUTATION_FORCE_READ=1` in the environment.

   **Do not skip this step.** Even if the task seems trivial, these
   files provide the context foundation that prevents scope creep,
   avoids reintroducing removed patterns, and ensures changes align
   with the project architecture. If a file is missing, note it once
   and continue.

1. **Run the mesh probe** for the current user prompt. This exercises
   all 43 subsystems with stable local operations — no external LLM API
   call, no network. Each subsystem returns an `available: true` health
   check in the JSON output.

   ```bash
   // turbo
   python3 ALIEN.py /home/iblu/ALIEN --task "<current user prompt>"
   ```

   Replace `<current user prompt>` with the verbatim user request. If the
   prompt contains shell-unsafe characters, single-quote it or escape
   semicolons/backticks.

   **If the probe fails** (non-zero exit or missing JSON):
   - Check that `ALIEN.py` exists at the workspace root.
   - Verify `skills/skills.json` is valid JSON with embedding vectors.
   - Retry once. If still failing, proceed with the task using the
     always-on mesh rules in `.windsurfrules` and report the probe failure
     in the task summary.

   **If any subsystem reports `available: false`**:
   - Note the `reason` field in the failing subsystem's JSON.
   - Retry the probe once — transient import or temp-file issues can
     cause one-off failures.
   - If the same subsystem fails on retry, report it in the task summary
     and proceed. The mesh is always-on via rules; a single subsystem
     probe failure does not block the task.

2. **Read the probe output** and report to the user:
   - `context_preload` — verifies pre-computation files exist and are
     readable (task-type specific: ECC essence + KG extract + NEXT_STEPS
     minimum). `all_loaded: true` confirms the context foundation is present.
     If `all_loaded: false`, check `file_status` for which files are missing
     and read them before proceeding. Also check `recommended_shards` for
     task-type-specific shard loading from `alien-context/shards/`.
   - `mesh_capacity` — mesh-wide capacity statistics:
     - `total_agents_registered` — total sub-agents in the registry
     - `total_skills_available` — total skills in skills.json
     - `total_agent_capacity` — sum of max_concurrent across all agents
      - `max_concurrent_per_agent` — per-agent concurrency limit (default 12,
        override via `ALIEN_MAX_AGENT_CONCURRENCY` env var)
     - `agents_assigned_this_task` — number of agent assignments for this prompt
     - `unique_agents_assigned` — number of distinct agents assigned
     - `skills_matched_this_task` — number of skills matched by semantic routing
     - `skills_assignable_per_agent` — max skills an agent can process concurrently
   - `skills_matched` — all skills the mesh selected for the prompt,
     with confidence scores (not truncated to top 5).
   - `agents_assigned` — all sub-agent assignments for the matched skills.
   - `agent_details` — per-agent breakdown including name, task_id, skill_ids,
     active_tasks, max_concurrent, and available_slots.
     - `subsystems_count` — must be 43 (confirms all 43 subsystems are
        registered across 8 clusters: Cognitive, Infrastructure, Growth,
        Polish, Orchestrator, Hermes Enhancement, Crawler Capability Wave, Design DNA).
    - `failed_subsystems` — list of any subsystems reporting `available: false`.

2a. **Graphify knowledge graph check (MANDATORY).** The knowledge graph
   is a required component of the 43-system mesh. Per `AGENTS.md`:
   "The graph summary is mandatory in Mandatory Reading Order above
   (before source code). After modifying code, run `/graphify . --update`
   so the summary stays current."

   **On mesh engagement:**
   - Check if `graphify-out/graph.json` exists.
   - If it exists, read `graphify-out/GRAPH_REPORT.md` (or the compressed
     `ai-docs/KNOWLEDGE_GRAPH_SUMMARY.md`) for architecture context before
     searching files. This provides god-node detection, community clusters,
     and dependency relationships that accelerate codebase understanding.
   - If `graphify-out/graph.json` does NOT exist, note it in the task summary
     and proceed — the mesh is functional without it, but graphify should be
     run at the earliest opportunity to populate the knowledge graph.

   **After code changes (before task completion):**
   - Run `/graphify . --update` to regenerate the knowledge graph so it
     reflects the latest codebase state.
   - This ensures the graph summary stays current for the next mesh
     engagement and fresh clones have accurate architecture context.

   **Why this matters:** The `graphify-out/` directory is version-controlled
   (only `graphify-out/cache/` is gitignored as regenerable temp data).
   This means fresh clones will have the knowledge graph available
   immediately without needing to run graphify first.

3. **Optional smoke test** — if the user wants a fuller integration check
   (boot inventory, dynamic skill hot-load, and `main.py` handoff):

   ```bash
   // turbo
   npm run orchestrator:smoke
   ```

   Expected: exit code 0, JSON report with `boot`, `routing`,
   `dynamic_skill`, and `handoff` sections. The `boot` section should
   report 625 skills loaded and 149 sub-agents registered.

4. **Proceed with the task** using the mesh:

   **File search optimization (Phase 4.5):**
   - Use `code_search` and `grep_search` to find relevant files and line
     ranges
   - Do NOT read full files from search results — use `read_file` with
     `offset` and `limit` to read only the relevant line ranges
   - For files > 200 lines, always specify offset + limit
   - For files < 200 lines, full read is acceptable
   - This prevents search results from flooding the context window

   - Apply the 7-phase pipeline (Analyze → Prune → Upgrade → Optimize →
     Validate → Polish → Growth) documented in
     `21-SYSTEM-MESH-GUIDE.md` (legacy filename, covers full 41-system mesh)
     and `.windsurfrules`.
   - Load the relevant domain skill before editing. Skill files live at
     `.agents/skills/<skill-name>/SKILL.md`:

     | Skill | Path | When to Use |
     |-------|------|-------------|
     | alien-engineering | `.agents/skills/alien-engineering/SKILL.md` | Architecture, SSR/ISR, DB, testing |
     | alien-design | `.agents/skills/alien-design/SKILL.md` | Glassmorphism, UI, theme, animations |
     | alien-medical | `.agents/skills/alien-medical/SKILL.md` | YMYL, compliance, patient content |
     | alien-security | `.agents/skills/alien-security/SKILL.md` | Auth, PII, threat modelling |
     | alien-performance | `.agents/skills/alien-performance/SKILL.md` | LCP, INP, bundle, caching |
     | antigravity-orchestrator | `.agents/skills/antigravity-orchestrator/SKILL.md` | Multi-step tasks, visual validation |
     | ui-figma-pipeline | `.agents/skills/ui-figma-pipeline/SKILL.md` | Figma sync, token normalization |

   - **6 parallel agents are MANDATORY on every prompt** — always assign at
     least 6 sub-agents covering different perspectives (engineering, security,
     performance, design/UX). Max 6 concurrent. No single-agent turns. If
     fewer than 6 domain-specific agents are relevant, assign remaining slots
     to ReviewerAgent, SecurityAgent, PerformanceAgent, and DesignAgent as
     default multi-perspective reviewers. The mesh auto-discovers agents from
     `runtime/agents/{core,specialists,subagents}/`.
   - Before finishing, run `npm run typecheck && npm run lint && npm run build`
     (subsystem 5 — Validation Pipeline) and, for UI tasks, the
     System 16/17 completion gate via `python3 main.py`.

6. **Emit the 41-Mesh Task Summary** at the end of the response, or
   **immediately upon any task stop / interruption** (see "Task Stop /
   Interruption Protocol" below). This is **mandatory** for every
   turn.

   **Detailed format (default — Phase 5):** Use this detailed format for
   every turn. It includes full mesh capacity statistics and per-agent
   details:

   ```
   **Phase:** [Analyze|Prune|Upgrade|Optimize|Validate|Polish|Growth]
   **Engaged:** [system IDs, comma-separated]
   **Skipped:** [system IDs, comma-separated]
   **Partial:** [system IDs, comma-separated]

   **Mesh Capacity:**
   - Agents registered: [total_agents_registered]
   - Skills available: [total_skills_available]
   - Total agent capacity: [total_agent_capacity] concurrent slots
   - Max concurrent per agent: [max_concurrent_per_agent]
   - Agents assigned this task: [agents_assigned_this_task] ([unique_agents_assigned] unique)
   - Skills matched this task: [skills_matched_this_task]
   - Skills assignable per agent: [skills_assignable_per_agent]

   **Skills Matched:** [all skill_ids with scores, not truncated]
   **Agents Assigned:** [all agent:task pairs with skill_ids]

   **Agent Details:**
   - `agent_name` → skills=[...] active=X/Y slots=Z available=W
   [one line per assigned agent]

   **Validation:** [typecheck ✓|✗ | lint ✓|✗ | build ✓|✗ | N/A]
   **Compliance:** [PII ✓|✗ | A11y ✓|✗ | N/A]
   **Remaining:** [pending work or "none — complete"]
   ```

    **Full checklist** (all 41 systems listed individually) is emitted only:
    - On explicit request ("show full mesh summary")
    - On task stop/interruption
    - When any system reports `available: false`

    For the full checklist template, see the "Task Stop / Interruption
    Protocol" section below.

   ```
   **Phase Status:** [Analyze | Prune | Upgrade | Optimize | Validate | Polish | Growth]
   **Optimizations Made:** [Systems 9, 10, 11 applied]
   **Compliance Check:** [System 8 (PII) and System 17 (Accessibility) Status]

   **Skills Selected (Subsystem 2):**
   - `skill_id` (confidence: 0.xx) — full list, highest confidence first

   **Agents Assigned (Subsystem 3):**
   - `agent_name` → `task_id` — skills: [`skill_id`, ...] — full list

   **Validation:** [typecheck / lint / build / test results, or "not required" + reason]
   **Delegation:** [Task subagent_types + skills used, or "inline — no delegation"]

    **41-System Engagement Checklist:**
    Mark each system ✓ (engaged), — (not touched), or ⏸ (partially engaged / in-progress).
    On interruption or stop, use ⏸ for any system started but not completed.

    Cognitive Cluster:
    1. Secure Tool Action Wrapping: [✓/—/⏸]
    2. Dynamic Skill Registry: [✓/—/⏸]
    3. Sub-Agent Orchestration: [✓/—/⏸]
    4. Structured Operation Logging: [✓/—/⏸]
    5. Validation Pipeline: [✓/—/⏸]
    6. Standardized Prompt Templating: [✓/—/⏸]
    7. Persistent Memory & Context: [✓/—/⏸]

    Infrastructure Cluster:
    8. Security & Compliance: [✓/—/⏸]
    9. SEO Intelligence Engine: [✓/—/⏸]
    10. Core Web Vitals & Perf Optimizer: [✓/—/⏸]
    11. UX Polish & Microinteraction Engine: [✓/—/⏸]
    12. Conversion Rate Optimization: [✓/—/⏸]
    13. Content Quality & E-E-A-T Engine: [✓/—/⏸]
    14. Structured Data & Rich Snippet Engine: [✓/—/⏸]
    15. Internal Linking Graph Optimizer: [✓/—/⏸]
    16. Visual & Brand Consistency Engine: [✓/—/⏸]
    17. Accessibility Enforcement Engine: [✓/—/⏸]
    18. Analytics & Feedback Intelligence: [✓/—/⏸]
    19. Deployment & Release Intelligence: [✓/—/⏸]
    20. Reputation & Trust Signal Engine: [✓/—/⏸]

    Polish Cluster:
    21. Final Polish Orchestrator: [✓/—/⏸]

    Wave 1-4 Extension Systems:
    22. Runtime Kernel: [✓/—/⏸]
    23. Event Intelligence Mesh: [✓/—/⏸]
    24. Knowledge Graph Intelligence: [✓/—/⏸]
    25. Self-Evolution Engine: [✓/—/⏸]
    26. Model Intelligence Router: [✓/—/⏸]
    27. Repository Cognition Engine: [✓/—/⏸]
    28. Durable Workflow Engine: [✓/—/⏸]

    Optional Evolution Subsystems:
    29. Execution Intelligence: [✓/—/⏸]
    30. Context Intelligence: [✓/—/⏸]
    31. Adaptive Planning: [✓/—/⏸]

    Hermes Enhancement Subsystems (Python-native):
    32. Skill Evolution: [✓/—/⏸]
    33. Persistent Memory v2: [✓/—/⏸]
    34. Plugin System: [✓/—/⏸]
    35. MCP Integration: [✓/—/⏸]
    36. Cron Scheduler: [✓/—/⏸]
    37. Messaging Gateway: [✓/—/⏸]

    Crawler Capability Wave Subsystems (crawl4AI port):
    38. Web Crawl Engine: [✓/—/⏸]
    39. Deep Crawl Traversal: [✓/—/⏸]
    40. Content Extraction Intelligence: [✓/—/⏸]
    41. Crawl Source Intelligence: [✓/—/⏸]

    Design DNA Cluster Subsystems (zanwei/design-dna port):
    43. Design DNA Extraction: [✓/—/⏸]
    44. Visual Effects Rendering: [✓/—/⏸]

   **Remaining Work:** [List phases/systems still to complete, or "none — task complete".
   On interruption, this field is MANDATORY and must list all pending work.]
   ```

## 43-System Cluster Topology

The 43 subsystems are organized into 8 clusters with directed event flow:

```
COGNITIVE (1,2,3,6,7,24,26,27,29,30,31)
  ↓ Events
INFRASTRUCTURE (4,5,8,10,18,19,22,23,25)
  ↓ Events
  ├─→ GROWTH (9,12,13,14,15,20)
  └─→ POLISH (11,16,17)
        ↓ Events
        ORCHESTRATOR (21,28)

HERMES ENHANCEMENT (32,33,34,35,36,37)
  ↓ Events (integrated with existing mesh)
  COGNITIVE → HERMES, INFRASTRUCTURE → HERMES

CRAWLER CAPABILITY WAVE (38,39,40,41)
  ↓ Events (integrated with existing mesh)
  COGNITIVE → CRAWLER, INFRASTRUCTURE → CRAWLER, GROWTH → CRAWLER

DESIGN DNA CLUSTER (43,44)
  ↓ Events (integrated with existing mesh)
  POLISH → DESIGN DNA, GROWTH → DESIGN DNA, CRAWLER → DESIGN DNA
```

- **Cognitive** (1-7, 24, 26-27, 29-31): AI/ML foundation, skill routing, agent orchestration, prompt templating, memory, knowledge graph, context intelligence, adaptive planning
- **Infrastructure** (4, 5, 8, 10, 18, 19, 22, 23, 25): Logging, validation, security, performance, analytics, deployment, runtime kernel, event mesh, self-evolution
- **Growth** (9, 12-15, 20): SEO, CRO, content quality, structured data, internal linking, reputation/trust
- **Polish** (11, 16, 17): UX microinteractions, brand consistency, accessibility enforcement
- **Orchestrator** (21, 28): Final polish gatekeeper, durable workflow engine
- **Hermes Enhancement** (32-37): Skill evolution, persistent memory v2, plugin system, MCP integration, cron scheduler, messaging gateway (Python-native mesh probes)
- **Crawler Capability Wave** (38-41): Web crawl engine, deep crawl traversal, content extraction intelligence, crawl source intelligence (ported from crawl4AI)
- **Design DNA** (43-44): Design DNA extraction (3-dimension reference analysis: design_system/design_style/visual_effects; 223-field schema-governed profile), visual effects rendering engine (DNA JSON + content → HTML/CSS/JS with tier-aware library selection, 9 effect templates, fallback guard, prefers-reduced-motion discipline) (ported from zanwei/design-dna)

## Notes

- The mesh is always-on per `.windsurfrules` and
  `.github/copilot-instructions.md`. This workflow is the explicit
  trigger/verification path, not a prerequisite for mesh engagement.
- All 43 subsystems are registered in `ALIEN.py` (systems 1-21 core +
  22-28 Wave 1-4 extensions + 29-31 optional evolution + 32-37 Hermes
  Enhancement + 38-41 Crawler Capability Wave + 43-44 Design DNA Cluster) and `main.py` (System 21 — FinalPolishOrchestrator).
- The probe exercises all 43 subsystems with deterministic, local-only
  operations. Each subsystem returns `available: true` with metrics on
  success, or `available: false` with a `reason` string on failure.
- Skills live in `skills/skills.json` (590 skills, 256D deterministic
  embeddings); sub-agents are registered by `_register_default_subagents`
   in `ALIEN.py` (149 unique agents). All 625 skills are mapped to 43 subsystems
   via `skills/skill-to-system-map.json` with zero unmapped skills.
   Each agent can handle up to `ALIEN_MAX_AGENT_CONCURRENCY` (default 12) concurrent
   tasks, for a total mesh capacity of 1788+ concurrent agent slots. Admitted
   tasks are dispatched in waves of `ALIEN_WAVE_SIZE` (default = `ALIEN_MAX_GLOBAL_WORKERS`,
   i.e. 12) so not all agents run at once; set `ALIEN_WAVE_SIZE=0` for legacy
   all-at-once behaviour.
- No external API key is required for the `--task` probe or the smoke test.
- The probe is idempotent — repeated runs produce consistent results with
  no state drift. Temp files and sandboxes are cleaned up automatically.
- **Probe performance optimizations (permanent):**
  1. **Lazy heavy imports (Opt 4):** 15+ runtime import blocks deferred to
     `_load_heavy_imports()` — module import dropped from 0.81s to 0.14s.
  2. **Lazy LangChain (Opt 5):** LangChain imports deferred to
     `_load_langchain()` — `--task` mode never loads LangChain, saving ~0.2s.
  3. **Parallelized probes (Opt 1):** 28 subsystem probes run concurrently
     via `ThreadPoolExecutor(max_workers=8)` instead of sequentially.
  4. **Probe result cache (Opt 2):** File-based cache with 60s TTL in
     `/tmp/alien_probe_cache/`. Repeated probes with the same prompt return
     from cache in ~0.17s. Set `ALIEN_PROBE_CACHE_TTL=0` to disable.
  5. **Conditional pre-computation (Opt 3):** Task-type classification
     reduces context file checks from 6 to 2-4 depending on prompt type.
  6. **System 27 repo cognition fix:** Probe analyzes `runtime/cognition/`
     (6 files) instead of entire workspace (11,457 files) — 28x speedup.
  - **Combined effect:** Probe time dropped from ~40s to <1s (cold),
    <0.2s (warm cache).
- If you edit orchestration policy (`.windsurfrules`, this workflow, or
  `ALIEN.py`), run `npm run ai-config:sync` to propagate changes to all
  IDE adapters (Cursor, Copilot, Kilocode, Continue).

## Task Stop / Interruption Protocol (MANDATORY)

When a task is stopped, interrupted, or reaches a point where manual
continuation is needed, the agent **must always** emit a 41-Mesh Task
Summary before yielding control. This is non-negotiable — even if the
task was stopped mid-phase, the summary must be produced so the user
knows exactly which systems, agents, and skills were engaged up to that
point and what remains.

### Steps on stop / interruption

1. **Emit the 41-Mesh Task Summary** using the same template as Step 6
   above, with these adjustments:
   - **Phase Status:** Mark the current phase and note "(INTERRUPTED)"
     or "(STOPPED — manual continuation needed)".
   - **Skills Selected (Subsystem 2):** List all skills that were
     routed up to the stop point, with confidence scores.
   - **Agents Assigned (Subsystem 3):** List all sub-agents that were
     assigned, their task IDs, and their status (completed / in-progress
     / pending).
    - **41-System Engagement Checklist:** Mark each system with ✓
      (engaged), — (not touched), or ⏸ (partially engaged / in-progress).
      Use ⏸ for any system that was started but not completed due to the
      interruption.
   - **Remaining Work:** Add a section after the checklist listing what
     phases and systems still need to be completed on continuation.

2. **Do not skip any field.** The full 43-system checklist must always
   be present — even if most systems are marked —. This ensures the
   user can see the complete mesh state at the interruption point.

3. **If the stop was due to an error or failure**, include:
   - The error or failure reason
   - Which system or agent encountered the failure
   - Recommended next steps for manual continuation

## Resume / Continuation

When resuming work after a task stop, session break, or manual
continuation:

1. **Re-read the pre-computation protocol files** (Step 0 above). This is
   mandatory on every resume — context from a prior session may be stale
   or missing from the agent's working memory. Load Wave 1 files (ECC
   essence + task-specific KG extract + NEXT_STEPS) and applicable shards
   before any other action. Use hash-based skip if file hashes are unchanged.

2. **Run the mesh probe** to verify all 41 systems are still active and
   available:

   ```bash
   // turbo
   python3 ALIEN.py /home/iblu/ALIEN --task "resume verification — all systems active"
   ```

   Check the output for:
   - `context_preload.all_loaded: true` — pre-computation files
     present and readable (task-type specific set)
    - All 41 `subsystem_N_*` keys present with `available: true`
    - `subsystems_declared` lists 1..41
   - No `available: false` entries

3. **Emit the 41-Mesh Task Summary for the resumed session.** This is
   mandatory — the continuation output must always include the full
   43-system mesh summary showing:
   - Which systems, agents, and skills were engaged in the prior
     (stopped) session (from the interruption summary)
   - Which systems, agents, and skills are being engaged now in the
     continuation
   - Updated phase status reflecting progress across both sessions
   - The full 41-System Engagement Checklist with cumulative ✓/—/⏸
     marks across the prior + continuation sessions

   If the prior session's interruption summary is not available in
   context, reconstruct it from the mesh probe output and any available
   task history before proceeding.

4. **At the end of the continuation**, emit a final 41-Mesh Task Summary
   covering the complete task (prior + continuation), with all systems
   marked ✓ or — and no ⏸ remaining (unless the task is stopped again).

If any system fails after a resume:
1. Retry the probe once (transient failures can occur from stale
   temp files or Python module cache).
2. If the same system fails on retry, check its `reason` field —
   common causes are missing runtime modules (guarded import failed)
   or changed API signatures in `runtime/` packages.
3. If `context_preload.all_loaded` is false, read the missing files
   manually before proceeding.
4. Proceed with the task using the always-on mesh rules. The failing
   system will be noted in the task summary but does not block work.
