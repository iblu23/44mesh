# Multi-Agent Platform

## Overview

The platform includes a server-side multi-agent orchestration layer for marketing, automation, retrieval-augmented workflows, and data operations.

### Agents

- Planner Agent — task decomposition and workflow graph assignment
- Researcher Agent — source validation and authority checks
- RAG / Knowledge Agent — memory retrieval and vector-sync preparation
- Coder / Executor Agent — allow-listed webhook and connector execution
- Reviewer Agent — approval gate for quality, safety, and compliance
- Memory Agent — runtime context persistence plus vector-sync payloads
- Monitor Agent — latency, approval, and anomaly tracking

## Route

- `GET /api/ai/agents` — admin-only platform snapshot with environment state and recent run history
- `POST /api/ai/agents` — admin-only execution endpoint for a multi-agent workflow

## Admin Surface

- Admin dashboard tab: `Agent Platform`
- Capabilities: submit tasks, inspect recent runtime history, review connector readiness, and view planner/reviewer narratives when native LLM credentials are configured

## Connector Model

External systems are integrated through a mixed connector model so the platform can ship safely without requiring every vendor SDK at once.

- Native connectors: direct vendor API calls for selected LLM providers used to enrich planner and reviewer narratives
- Gateway connectors: env-driven endpoints for automation, vector sync, browser runs, and external safety workflows
- Built-in connectors: platform capabilities implemented inside ALIEN, such as shared sanitized logging

### LLM connectors

**IDE agents (Cursor, GitHub Copilot, Kilocode, Windsurf):** In-editor chat uses models and keys you configure inside each product (Cursor Settings, Copilot subscription / enterprise, Kilocode, Windsurf Cascade) — **not** the repository `OPENAI_*` variables below, unless you separately point automation or scripts at the same provider.

- `OPENAI_API_KEY`
- `OPENAI_BASE_URL` (optional override)
- `ANTHROPIC_API_KEY`
- `ANTHROPIC_BASE_URL` (optional override)
- `MISTRAL_API_KEY`
- `MISTRAL_BASE_URL` (optional override)
- `FALCON_API_KEY`
- `FALCON_BASE_URL`

### Vector ingestion endpoints

- `PINECONE_INGEST_URL`
- `WEAVIATE_INGEST_URL`
- `CHROMADB_INGEST_URL`
- `LLAMAINDEX_INGEST_URL`

### Automation connectors

- `N8N_WEBHOOK_URL`
- `MAKE_WEBHOOK_URL`
- `ZAPIER_WEBHOOK_URL`
- `WORKBEAVER_WEBHOOK_URL`
- `FLOWHUNT_WEBHOOK_URL`

### Browser connectors

- `PLAYWRIGHT_RUNNER_URL`
- `PUPPETEER_RUNNER_URL`
- `SELENIUM_GRID_URL`

### API gateways

- `GOOGLE_WORKSPACE_GATEWAY_URL`
- `SLACK_GATEWAY_URL`
- `NOTION_GATEWAY_URL`
- `EXCEL_GATEWAY_URL`
- `PAYMENT_GATEWAY_URL`
- `EMR_GATEWAY_URL`

### Monitoring and safety connectors

- `LANGSMITH_ENDPOINT`
- `PROMETHEUS_PUSHGATEWAY_URL`
- `GRAFANA_ANNOTATIONS_URL`
- `NEMO_GUARDRAILS_URL`
- `MCP_GATEWAY_URL`
- `HITL_REVIEW_URL`

## 31-System Mesh Runtime (Python)

The platform includes a full Python orchestration runtime with 129 sub-agents and 343 skills.

### Master Launcher

- **`ALIEN.py`** — Renamed from `ALIEN_LangChain.py` on 2026-06-27. Contains `_register_default_subagents()` with 129 agents.
- **`main.py`** — System 21 completion gate (FinalPolishOrchestrator).
- **Mesh probe:** `python3 ALIEN.py /home/iblu/ALIEN --task "<prompt>"` (subsystems 2+3, no external API)
- **Smoke test:** `npm run orchestrator:smoke` or `scripts/orchestrator-smoke-test.py`

### Skills Registry

- **`skills/skills.json`** — 343 skills with 128-dim deterministic embedding vectors
- Expanded 2026-06-26: +17 skills from ECC gap analysis (build-error-resolution, react-build-resolution, e2e-test-execution, typescript-code-review, react-code-review, dead-code-removal, documentation-generation, healthcare-code-review, etc.)

### New Sub-Agents (2026-06-26)

| Agent | Skills | Type |
|-------|--------|------|
| BuildErrorResolver | build error resolution, react build resolution | Standard |
| CodeQualityReviewer | TypeScript/React code review, type design analysis | Heavy |
| TestAutomationAgent | E2E test execution, PR test analysis, TDD | Standard |
| DeadCodeCleaner | dead code removal, code simplification | Standard |
| DocumentationAgent | documentation generation, specification mining | Standard |
| HealthcareComplianceReviewer | healthcare code review, silent failure detection | Heavy |
| MarketingCampaignAgent | marketing campaign creation, CRO, SEO | Standard |
| AgentPerformanceEvaluator | agent performance evaluation | Light |

### Phase 4 Autonomous Learning Architecture (2026-06-27)

Full end-to-end autonomous tool synthesis, playbook generation, and skill registration:

| Package | Files | Purpose |
|---------|-------|---------|
| `runtime/synthesis/` | 8 | PatternIngestor → BlueprintBuilder → ToolValidator → ToolCompiler → ToolRegistry |
| `runtime/playbooks/` | 9 | PlaybookAssembler → PlaybookValidator → PlaybookGenerator → PlaybookRouter → DAGBuilder → Executor |
| `runtime/registration/` | 5 | ToolAdapter → RegistryWriter → SkillRegistrar |
| `runtime/learning/` | 5 | LearningPipeline + LearningTriggerManager + ExecutionFeedbackHook |
| `runtime/phase4/` | 4 | Phase4Config + Phase4Runtime + create_phase4_runtime() |

**Tests:** 59 unit + 6 integration (all passing). Phase 3: 65/65 (no regressions). Mesh smoke test: passed.

## Runtime Guarantees

- Structured inter-agent messages for every stage
- Reviewer approval gate before completion
- Prompt-injection validation on incoming task payloads
- Admin-role protection on snapshot and execution routes
- Shared ALIEN logging for all orchestration runs
- Runtime memory persistence with optional vector sync when endpoints are configured
- Recent run history retained in runtime memory for admin review

## Standalone Runtime Profiles

- Modern compatibility profile: install `requirements-standalone-modern.txt` to run `main.py` and `ALIEN.py` against LangChain 1.2.13 with the split provider packages.
- Legacy compatibility profile: install `requirements-standalone-legacy.txt` to reproduce the older monolithic LangChain API shape that the original runtime targeted.
- Local bootstrap helper: run `python3 scripts/bootstrap-standalone-runtime.py --profile modern` to create a local venv and install the selected profile automatically.
- CI smoke tests use the modern profile and validate semantic routing plus the `main.py` handoff into `ALIEN.py` without requiring LLM credentials.
