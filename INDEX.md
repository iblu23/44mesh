# 31-System Mesh — Master Index

> Duplicated from `/home/iblu/ALIEN` on 2026-06-11.  
> This workspace contains **only** files connected to the 31-System Mesh operational system.

---

## Directory Structure

```
31 Mesh/
├── INDEX.md                          ← this file
│
├── RUNTIME CORE (Python)
│   ├── ALIEN.py              ← Master launcher — all 31 subsystems implemented
│   ├── main.py                       ← FinalPolishOrchestrator (System 21 gatekeeper)
│   ├── core/                         ← design_token_registry, engine_outputs, utils
│   ├── infrastructure/               ← compliance, safe_tools, vector_index
│   ├── growth/                       ← seo_engine (S9), cro_system (S12)
│   ├── polish/                       ← accessibility (S17), brand_consistency (S16)
│   └── cli/                          ← standalone.py CLI parser
│
├── SKILLS & REGISTRY
│   └── skills/
│       ├── skills.json               ← All skill definitions (33 ALIEN + ECC skills)
│       ├── skill-to-system-map.json  ← Skill → System routing map
│       ├── allowed_commands.json     ← Safe terminal command allowlist
│       ├── system-selector.js        ← Runtime system selector
│       └── validate-skill-system-map.mjs
│
├── SYSTEM SPECIFICATIONS (all 31 systems)
│   └── ai-config/platform/alien-systems/
│       ├── system-01-secure-tool-action-wrapping/
│       ├── system-02-dynamic-skill-registry/
│       ├── system-03-sub-agent-orchestration-engine/
│       ├── system-04-structured-operation-logging/
│       ├── system-05-validation-pipeline/
│       ├── system-06-standardized-prompt-templating/
│       ├── system-07-persistent-memory-context/
│       ├── system-08-security-compliance-enforcement/
│       ├── system-09-seo-intelligence-engine/
│       ├── system-10-core-web-vitals-performance-optimizer/
│       ├── system-11-ux-polish-microinteraction-engine/
│       ├── system-12-conversion-rate-optimization-system/
│       ├── system-13-content-quality-eeat-engine/
│       ├── system-14-structured-data-rich-snippet-engine/
│       ├── system-15-internal-linking-graph-optimizer/
│       ├── system-16-visual-brand-consistency-engine/
│       ├── system-17-accessibility-enforcement-engine/
│       ├── system-18-analytics-feedback-intelligence-layer/
│       ├── system-19-deployment-release-intelligence-system/
│       ├── system-20-reputation-trust-signal-engine/
│       ├── system-21-final-polish-orchestrator/
│       ├── BOUNDARY_MAP.md
│       ├── loader.ts
│       └── reviewer.ts
│
├── AGENT PLATFORM
│   └── ai-config/platform/
│       ├── alien-agents/               ← Agent contracts, core, specialists, subagents
│       ├── alien-context/              ← Context management
│       ├── alien-memory/               ← Persistent memory
│       └── skills/                   ← Platform-level skill definitions
│
├── AGENT DOCS & CONFIG
│   ├── ai-config/agents/
│   │   ├── AGENTS.md
│   │   ├── ALIEN_AGENT.md
│   │   ├── ALIEN_SUBSYSTEM_MAP.md   ← Full subsystem file map (line ranges)
│   │   └── CLAUDE.md
│   └── ai-config/github/
│       ├── copilot-instructions.md    ← Canonical GitHub Copilot mesh contract
│       ├── agents/                    ← ALIEN.agent.md
│       └── skills/                    ← cta-optimizer, faq-generator, headline-generator, safety-validator
│
├── IDE SKILL ADAPTERS
│   └── ai-config/ide/agents/skills/
│       ├── alien-design/
│       ├── alien-engineering/
│       ├── alien-medical/
│       ├── alien-performance/
│       ├── alien-security/
│       ├── antigravity-orchestrator/
│       └── ui-figma-pipeline/
│
├── ORCHESTRATOR RULES (per IDE)
│   └── rules/
│       ├── devin/                     ← .devin/rules/ — Windsurf/Devin rules (19 files)
│       ├── kilocode/                  ← Kilocode rules (9 files: alien, architect, code…)
│       ├── cursor/                    ← Cursor .mdc rules (19 files)
│       └── continue/                  ← Continue IDE rules
│
├── DOCUMENTATION
│   ├── ai-config/docs/
│   │   ├── architecture.md            ← 31-System tiered mesh architecture
│   │   ├── skill-routing.md           ← Intent → skill → system routing
│   │   ├── agent-rules.md             ← Agent delegation rules
│   │   ├── NEXT_STEPS.md              ← Current delivery priorities
│   │   ├── KNOWLEDGE_GRAPH_SUMMARY.md
│   │   ├── INDEX.md
│   │   ├── file-map.md
│   │   ├── roadmap.md
│   │   ├── agent-platform.md
│   │   ├── ARCHITECTURE_REFERENCE.md
│   │   ├── ALL_KILOCODE_RULES.md
│   │   ├── SECURITY_REMEDIATION_GUIDE.md
│   │   └── skill-map/                 ← assistant.json, conversion.json, medical.json
│   │
│   ├── ALIEN_SUBSYSTEM_MAP.md ← Root copy
│   ├── AI_SYSTEM_PROMPT.md            ← Master system prompt
│   ├── AGENTS.md                      ← Agent configuration
│   ├── ALIEN_AGENT.md
│   ├── DESIGN.md                      ← Canonical design token registry
│   ├── CLAUDE.md                      ← Claude-specific instructions
│   ├── IDENTITY.md
│   ├── SOUL.md
│   ├── HEARTBEAT.md
│   └── GEMINI.md
│
├── INTELLECTUAL PROPERTY & PATENTS
│   ├── patent-application/
│   │   ├── 01-PODANIE.md
│   │   ├── 02-OPIS-WYNALAZKU.md       ← Full invention description
│   │   ├── 03-ZASTRZEZENIA-PATENTOWE.md
│   │   ├── 04-SKROT-OPISU.md
│   │   └── (+ other files)
│   └── startup-report/
│       ├── DOKUMENT_REFERENCYJNY_21_SYSTEM_MESH.md  ← Formal IP/Scientific specification
│       ├── README_TECHNICAL_SPEC.md
│       ├── ALIEN_STARTUP_ANALYSIS_PART1.md
│       └── ALIEN_STARTUP_ANALYSIS_PART2.md
│
├── SCRIPTS
│   └── scripts/
│       ├── bootstrap-standalone-runtime.py
│       ├── intent-smoke-test.py
│       ├── orchestrator-smoke-test.py
│       └── update-skill-embeddings.py
│
├── TESTS
│   └── tests/
│       └── test_amc.py
│
└── MEMORY
    └── alien-memory/                    ← Persistent memory manifest
```

---

## 31-System Cluster Topology

| Cluster | Systems | Description |
|---------|---------|-------------|
| **Cognitive** | 1, 2, 3, 6, 7 | Secure tools, skill registry, sub-agent orchestration, prompt templating, persistent memory |
| **Infrastructure** | 4, 5, 8, 10, 18, 19 | Logging, validation pipeline, security/compliance, CWV, analytics, deployment |
| **Growth** | 9, 12, 13, 14, 15, 20 | SEO, CRO, E-E-A-T, structured data, internal linking, trust signals |
| **Polish** | 11, 16, 17 | UX microinteractions, brand consistency, accessibility enforcement |
| **Orchestrator** | 21 | Final Polish Orchestrator — meta-layer completion gatekeeper |

---

## 7-Phase Pipeline

```
Analyze → Prune → Upgrade → Optimize → Validate → Polish → Growth
```

| Phase | Systems Invoked |
|-------|----------------|
| ANALYZE | 13 (E-E-A-T), 17 (Accessibility), 18 (Analytics) |
| PRUNE | 13, 15 (Internal Linking), 20 (Reputation) |
| UPGRADE | 19 (Deployment), 14 (Structured Data), 20 |
| OPTIMIZE | 10 (CWV), 12 (CRO), 18 |
| VALIDATE | 5 (Validation Pipeline), 17, 16 (Brand) |
| POLISH | 21 (Final Polish Orchestrator) |
| GROWTH | 9 (SEO), 12, 18, 14, 15, 20 |

---

## Key Metrics

| Parameter | Value |
|-----------|-------|
| Numbered subsystems | 21 |
| Registered sub-agents | 53+ (core) / 116 (full registry) |
| Total skills | 189 (33 ALIEN + 156 ECC) |
| Embedding dimensions | 32 (deterministic, stable) |
| Semantic threshold | 0.11 (cosine similarity) |
| Max concurrent tasks | 4 |
| Default timeout | 120s |
| IDE parity | Cursor, GitHub Copilot, Kilocode, Windsurf, Continue, Claude |

---

## Source Repository

`/home/iblu/ALIEN` — branch `main`  
Canonical policy: `.github/copilot-instructions.md` (synced to all IDE adapters via `npm run ai-config:sync`)
