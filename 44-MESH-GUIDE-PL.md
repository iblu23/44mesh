# 44-System Mesh — Kompletny przewodnik użytkownika (od początku do końca)

> **Wersja:** 2026.07.28  
> **Pakiet:** `44mesh` (ALIEN.py — single Python 3 entry point)  
> **Status:** Production-Ready — 44/44 subsystems online, 168 agentów, 903 skille, 2 016 współbieżnych slotów  
> **Język runtime:** Python 3.11+ (mesh engine) + TypeScript 5.9 strict (core runtime)  
> **Lokalizacja kanoniczna:** `/home/iblu/BLUSHOP/44mesh/`

---

## Spis treści

1. [Czym jest 44-Mesh](#1-czym-jest-44-mesh)
2. [Architektura — 8 klastrów, 44 subsystemy](#2-architektura--8-klastrów-44-subsystemy)
3. [Wszystkie 44 subsystemy wg ID](#3-wszystkie-44-subsystemy-wg-id)
4. [Komunikacja między klastrami (event flow)](#4-komunikacja-między-klastrami-event-flow)
5. [Pool agentów i slotów kompetencyjnych](#5-pool-agentów-i-slotów-kompetencyjnych)
6. [Skills Registry i routowanie semantyczne](#6-skills-registry-i-routowanie-semantyczne)
7. [System 42 — Agency Catalog Bridge](#7-system-42--agency-catalog-bridge)
8. [7-fazowy Pipeline](#8-7-fazowy-pipeline)
9. [Instalacja i pierwsze uruchomienie](#9-instalacja-i-pierwsze-uruchomienie)
10. [Probe API — komendy CLI](#10-probe-api--komendy-cli)
11. [Jak interpretować wyjście probe](#11-jak-interpretować-wyjście-probe)
12. [Mesh CLI (TypeScript core)](#12-mesh-cli-typescript-core)
13. [Pre-Computation Protocol — 2 fale kontekstu](#13-pre-computation-protocol--2-fale-kontekstu)
14. [`/usemesh` — pełny przebieg komendy (8 kroków)](#14-usemesh--pełny-przebieg-komendy-8-kroków)
15. [Adaptery IDE (8 środowisk, zero drift)](#15-adaptery-ide-8-środowisk-zero-drift)
16. [Tryb pełnej mocy vs degraded mode](#16-tryb-pełnej-mocy-vs-degraded-mode)
17. [Walidacja mesh health](#17-walidacja-mesh-health)
18. [Diagram przebiegu — od promptu do wyniku](#18-diagram-przebiegu--od-promptu-do-wyniku)
19. [Szablony Task Summary](#19-szablony-task-summary)
20. [Najlepsze praktyki](#20-najlepsze-praktyki)
21. [Rozwiązywanie problemów](#21-rozwiązywanie-problemów)
22. [Roadmap (P0–P10)](#22-roadmap-p0p10)
23. [Indeks plików referencyjnych](#23-indeks-plików-referencyjnych)

---

## 1. Czym jest 44-Mesh

**44-System Mesh** (ALIEN) to produkcyjna, wieloagentowa platforma orkiestracji AI dla inżynierii oprogramowania. Składa się z:

- **44 połączonych subsystemów** zorganizowanych w **8 klastrów**,
- **903-skillowego rejestru** z semantycznym routowaniem (256D wektory),
- **168 unikalnych agentów** z łączną pojemnością **2 016 współbieżnych slotów** (12 slotów na agenta),
- **305+ mapowań skill→agent** w **Agency Catalog Bridge** (System 42), 13 podziałów,
- runtime'u Pythona (mesh engine) + TypeScript 5.9 (core runtime),
- 8 adapterów IDE utrzymywanych w zero-drift (Cursor, Copilot, Kilocode, Windsurf, Zed, OpenCode, Continue, Devin),
- deterministycznego probe'a bez klucza API (zero-config),
- opcjonalnego routing'u LLM przez `--model "<provider/model>"` (P6, opt-in).

Wyróżnik: **mesh integrity > security > 7-Phase Pipeline > semantic routing > agent capacity > agency catalog bridge (zero-orphan) > adapter sync**. Priorytetem jest utrzymanie 44/44 subsystemów online — degradacja musi być jawnie raportowana.

---

## 2. Architektura — 8 klastrów, 44 subsystemy

```
COGNITIVE (12 systemów) ──→ INFRASTRUCTURE (9 systemów)
                                      │
                              ┌───────┴────────┐
                              ▼                ▼
                        GROWTH (6)       POLISH (3)
                              │                │
                              └────────┬───────┘
                                       ▼
                               ORCHESTRATOR (2)
                                       │
                                       ▼
                            HERMES ENHANCEMENT (6)
                                       │
                                       ▼
                         CRAWLER CAPABILITY WAVE (4)
                                       │
                                       ▼
                            DESIGN DNA CLUSTER (2)
```

| Klastr | Systemy | Cel |
|---|---|---|
| **Cognitive** | 1–3, 6–7, 24, 26–27, 29–31, 42 | Tool-security wrapping, skill routing, sub-agent orchestration, prompt templating, persistent memory, knowledge graph, model router (16 dostawców), repository cognition, execution/context intelligence, adaptive planning, **agency catalog bridge** |
| **Infrastructure** | 4–5, 8, 10, 18–19, 22–23, 25 | Structured logging, validation pipeline, security & compliance (PII redaction, secret guard), Core Web Vitals optimizer, analytics, deployment intelligence, runtime kernel (lifecycle FSM, quotas, policy gates), event mesh (pub/sub), self-evolution engine |
| **Growth** | 9, 12–15, 20 | SEO intelligence, conversion-rate optimization, content quality & E-E-A-T, structured data (JSON-LD, Schema.org), internal linking graph, reputation & trust |
| **Polish** | 11, 16–17 | UX microinteractions, visual/brand consistency (8px grid), WCAG AAA accessibility |
| **Orchestrator** | 21, 28 | Final Polish Orchestrator (meta-layer gatekeeper), Durable Workflow engine (checkpointed, human gates, retry/rollback) |
| **Hermes Enhancement** | 32–37 | Skill evolution, persistent memory v2 (FTS5), plugin system (sandboxed), MCP integration (OAuth 2.1+PKCE, mTLS), cron scheduler, messaging gateway (20+ adapterów) |
| **Crawler Capability Wave** | 38–41 | Web crawl engine (browser pool, cache, dispatcher), deep crawl traversal (BFS/DFS), content extraction intelligence (Markdown, Schema.org), crawl source intelligence |
| **Design DNA** | 43–44 | Design DNA extraction (3-dimension reference analysis, 223-field schema), visual effects rendering engine (9 templates, `prefers-reduced-motion`) |

**Reguła nadrzędna:** Event flow jest **jednokierunkowy** — Cognitive → Infrastructure → {Growth, Polish} → Orchestrator → Hermes → Crawler → Design DNA. Przekroczenie granic klastra jest kontrolowane przez `ClusterIsolatedEventBus` (`runtime/events.py`).

---

## 3. Wszystkie 44 subsystemy wg ID

Każdy subsystem ma implementację w `alien-systems/system-NN-<slug>/`. Status `✅` oznacza pełną implementację (44/44 online).

### Cognitive Cluster (12)

| ID | Slug | Cel |
|---|---|---|
| 1 | `secure-tool-action-wrapping` | `safe_file_edit`, `safe_terminal`, `safe_delegate` — guardrails narzędzi |
| 2 | `dynamic-skill-registry` | Intent routing, ranking 903 skilli, 256D embeddings |
| 3 | `sub-agent-orchestration-engine` | Przypisywanie zadań, waves 8–12 równoległych agentów |
| 6 | `standardized-prompt-templating` | Szablony CoT/ReACT, sanitization, ThinkingLevel |
| 7 | `persistent-memory-context` | Historia zadań, vector store, PII scrub |
| 24 | `knowledge-graph-intelligence` | Graf encja-relacja, reasoning, schema-governed |
| 26 | `model-intelligence-router` | 16 dostawców, capability scoring, sticky sessions |
| 27 | `repository-cognition-engine` | AST analysis, symbol indexing, dependency graph |
| 29 | `execution-intelligence` | Tool-call planning, execution hooks |
| 30 | `context-intelligence` | Context compaction, session branching |
| 31 | `adaptive-planning` | Steering queue, follow-up planning |
| **42** | **`agency-catalog-bridge`** | **`skill_agent_map.json`, 305+ mappings, 13 division agents, zero-orphan** |

### Infrastructure Cluster (9)

| ID | Slug | Cel |
|---|---|---|
| 4 | `structured-operation-logging` | Dual logs, correlation IDs |
| 5 | `validation-pipeline` | typecheck → lint → build → test |
| 8 | `security-compliance-enforcement` | PII scrubbing, secret guard, GDPR/HIPAA tiers |
| 10 | `core-web-vitals-performance-optimizer` | LCP, CLS, INP, TTFB optimization |
| 18 | `analytics-feedback-intelligence-layer` | Heatmaps, session replay, dropoff |
| 19 | `deployment-release-intelligence-system` | Canary, rollback, feature flags |
| 22 | `runtime-kernel` | Lifecycle FSM, policy gates, quoty |
| 23 | `event-intelligence-mesh` | Pub/sub, replay, DLQ, observability |
| 25 | `self-evolution-engine` | Agent ranking, routing optimization |

### Growth Cluster (6)

| ID | Slug | Cel |
|---|---|---|
| 9 | `seo-intelligence-engine` | Keyword clustering, technical SEO, internal linking |
| 12 | `conversion-rate-optimization-system` | Funnel analytics, CTA optimization |
| 13 | `content-quality-eeat-engine` | E-E-A-T signals, medical-safe copy |
| 14 | `structured-data-rich-snippet-engine` | JSON-LD, Schema.org rich snippets |
| 15 | `internal-linking-graph-optimizer` | PageRank, orphan detection, cannibalization |
| 20 | `reputation-trust-signal-engine` | Trust badges, testimonials, review schema |

### Polish Cluster (3)

| ID | Slug | Cel |
|---|---|---|
| 11 | `ux-polish-microinteraction-engine` | Hover/focus transitions, motion choreography |
| 16 | `visual-brand-consistency-engine` | 8px grid, color/typography/spacing/gradient/animation tokens |
| 17 | `accessibility-enforcement-engine` | WCAG AAA, kontrast ≥ 7:1, keyboard, ARIA |

### Orchestrator Cluster (2)

| ID | Slug | Cel |
|---|---|---|
| 21 | `final-polish-orchestrator` | Gatekeeper completion cert (Phase 6 — Polish) |
| 28 | `durable-workflow-engine` | Checkpointed multi-step workflows, human gates |

### Hermes Enhancement Cluster (6)

| ID | Slug | Cel |
|---|---|---|
| 32 | `skill-evolution` | CuratorEngine, 256D SkillIndex, create/patch/delete |
| 33 | `persistent-memory-v2` | FTS5 full-text search, session persistence |
| 34 | `plugin-system` | Sandboxed lifecycle, runtime/kernel policy gates |
| 35 | `mcp-integration` | OAuth 2.1+PKCE, mTLS, Model Context Protocol |
| 36 | `cron-scheduler` | Harmonogramy, deferred zadań |
| 37 | `messaging-gateway` | 20+ adapterów (Slack, Discord, e-mail, …) |

### Crawler Capability Wave Cluster (4)

| ID | Slug | Cel |
|---|---|---|
| 38 | `web-crawl-engine` | Browser pool, cache, dispatcher (crawl4AI port) |
| 39 | `deep-crawl-traversal` | BFS/DFS filtrowanie, scoring, frontier |
| 40 | `content-extraction-intelligence` | Markdown, tabela, schema.org, antibot |
| 41 | `crawl-source-intelligence` | Registry, polityki, RA.co/Bandcamp/SoundCloud/RSS |

### Design DNA Cluster (2)

| ID | Slug | Cel |
|---|---|---|
| 43 | `design-dna-extraction` | 3-dimension reference analysis (design_system / design_style / visual_effects), 223-field schema |
| 44 | `visual-effects-rendering` | DNA JSON + treść → HTML/CSS/JS, 9 szablonów efektów, `prefers-reduced-motion` |

**Suma kontrolna:** 12 + 9 + 6 + 3 + 2 + 6 + 4 + 2 = **44 subsystemy**.

---

## 4. Komunikacja między klastrami (event flow)

```python
ALLOWED_CROSS_CLUSTER = {
    Cluster.COGNITIVE:     {Cluster.INFRASTRUCTURE},
    Cluster.INFRASTRUCTURE:{Cluster.GROWTH, Cluster.POLISH},
    Cluster.GROWTH:       {Cluster.ORCHESTRATOR},
    Cluster.POLISH:       {Cluster.ORCHESTRATOR},
    Cluster.ORCHESTRATOR: {Cluster.HERMES},
    Cluster.HERMES:        {Cluster.CRAWLER},
    Cluster.CRAWLER:       {Cluster.DESIGN_DNA},
    Cluster.DESIGN_DNA:   set(),
}
```

### Priorytety zdarzeń

| Poziom | Kod | Tryb |
|---|---|---|
| `CRITICAL` | 0 | Stop-the-world |
| `HIGH` | 1 | System integrity |
| `NORMAL` | 2 | Standard operations |
| `LOW` | 3 | Telemetry |
| `BACKGROUND` | 4 | Deferred |

### Przykład łańcucha zdarzeń

```
User Request
  → System 2 (SkillRegistry)
    → System 3 (SubAgentOrchestrator)
      → System 1 (SafeToolRegistry)
        → EventBus.publish(tool.action.completed)
          → System 4 (Structured Logging)
            → System 5 (Validation Pipeline)
              → System 21 (FinalPolishOrchestrator)
                → EventBus.publish(completion.certified)
                  → System 23 (Event Mesh — replay/DLQ)
```

---

## 5. Pool agentów i slotów kompetencyjnych

| Metryka | Wartość |
|---|---|
| Zarejestrowani agentów | **168** |
| Slotów współbieżnych na agenta | **12** (`ALIEN_WAVE_SIZE`) |
| **Całkowita pojemność współbieżna** | **2 016** |
| Maksymalnie równoległych agentów na prompt | 8–12 (mandatory) |
| Skillów przypisanych per agent | do 12 |

### Kategorie agentów (podzbiór z 168)

**Primary Platform Agents (17):** `ALIEN`, `Explore`, `ContentWriter`, `EngineeringAgent`, `DesignAgent`, `MedicalAgent`, `SecurityAgent`, `PerformanceAgent`, `I18nAgent`, `UIFigmaAgent`, `AntigravityOrchestrator`, `PlannerAgent`, `ResearcherAgent`, `RAGKnowledgeAgent`, `ReviewerAgent`, `MemoryAgent`, `MonitorAgent`.

**Runtime Subsystem Agents (15):** `RuntimeKernelAgent`, `EventMeshAgent`, `KnowledgeGraphAgent`, `ModelRouterAgent`, `RepoCognitionAgent`, `DurableWorkflowAgent`, `SelfEvolutionAgent`, `DynamicContextAgent`, `SessionLifecycleAgent`, `SkillEvolutionAgent`, `PreToolUseHookAgent`, `PostToolUseHookAgent`, `MCPServerOrchestrator`, `PluginSystemAgent`, `DocumentationAgent`.

**13 Division Agents (System 42):** `AcademicDivisionAgent`, `DesignDivisionAgent`, `EngineeringDivisionAgent`, `GameDevelopmentDivisionAgent`, `MarketingDivisionAgent`, `PaidMediaDivisionAgent`, `ProductDivisionAgent`, `ProjectManagementDivisionAgent`, `SecurityDivisionAgent`, `SpatialComputingDivisionAgent`, `SpecializedDivisionAgent`, `SupportDivisionAgent`, `TestingDivisionAgent`.

**Sub-agenty domenowe (≈130):** SEO (16), Performance (12), UX Polish (20), Internal Linking (15), Accessibility (4), CRO (4), E-E-A-T (4), Analytics (5), Structured Data (4), Brand Consistency (6), Trust Signal (4), Deployment (4), Tenant/Multi-Tenant (3+), Quality & Testing (5), Cross-Cutting (3).

### Interfejs BaseAgent

```python
class BaseAgent(ABC):
    @property
    @abstractmethod
    def agent_id(self) -> str: ...

    @property
    @abstractmethod
    def capabilities(self) -> List[AgentCapability]: ...

    async def execute(self, context, input_data) -> Result[AgentResult, Exception]: ...
    async def can_handle(self, task_type: str) -> bool: ...
    async def health_check(self) -> HealthStatus: ...
```

---

## 6. Skills Registry i routowanie semantyczne

- **Liczba skilla:** **903** w `skills/skills.json`
- **Wektoryzacja:** 256-wymiarowe deterministyczne hashe + opcjonalnie OpenAI `text-embedding-3-small`
- **Mapowania:** `skills/skill-to-system-map.json` (skill → subsystem)
- **Agency bridge:** `runtime/bridge/skill_agent_map.json` (skill_id → agent_name, 305+ mapowań)

### Algorytm scoringu skilla

Tryb deterministyczny (zero-config):

```python
skill_score = (
    semantic_score    * 0.15 +   # 256D cosine similarity
    description_score * 0.35 +   # text overlap
    keyword_hint      * 0.50     # keyword matching
)
```

Tryby alternatywne (P6 — opt-in):
- **Hybrid (TF-IDF + stable hash):** `0.35 / 0.30 / 0.35`
- **External embedding:** `0.75 / 0.20 / 0.05`
- **No-embedding fallback:** `0.85 / 0.15 / 0.0`

### Mapowanie intentów

| Intent | Skill | Agent |
|---|---|---|
| `hero`, `headline` | `headline_generator`, `cta_optimizer` | ContentWriter |
| `patient`, `faq` | `faq_generator`, `safety_validator` | MedicalAgent |
| `performance`, `lcp` | `alien_performance`, `performance_optimization` | PerformanceAgent |
| `ui`, `glassmorphism` | `alien_design`, `design_system`, `ux_polish` | DesignAgent |
| `schema`, `json-ld` | `structured_data_engine`, `seo_optimization` | ALIEN |
| `auth`, `waf` | `alien_security`, `security_audit` | SecurityAgent |
| `translation`, `i18n` | `i18n_management` | I18nAgent |
| `figma`, `token` | `ui_figma_pipeline`, `alien_design` | UIFigmaAgent |

---

## 7. System 42 — Agency Catalog Bridge

**Trzon** mesh'a — bez System 42 importowane agencje skills fallbackują na ALIEN/EngineeringAgent catch-all zamiast na specjalistów.

### Co System 42 robi przy starcie

1. Wczytuje `runtime/bridge/skill_agent_map.json` (305+ entries).
2. Rejestruje **13 division agents** (Academic, Design, Engineering, GameDevelopment, Marketing, PaidMedia, Product, ProjectManagement, Security, SpatialComputing, Specialized, Support, Testing).
3. Overlay'uje legacy inline-mapę `_EXTRA_SKILL_AGENT_MAP`.
4. Wykonuje `_auto_map_orphaned_skills()` — gwarancja **zero-orphan**: każdy `skill_id` z `skills.json` rozwiązuje się do co najmniej jednego agenta (priorytetowo do nazwanego division agent, potem ALIEN, ostatecznie EngineeringAgent jako secondary fallback).

### Spodziewany raport po probie

```
System 42 — Agency Catalog Bridge:
  available            ✓
  bridge_active        ✓
  division_agents_mapped   13 / 13
  total_mappings_loaded    305+
  orphaned_skill_ids      0    ← zero-orphan guarantee satisfied
```

---

## 8. 7-fazowy Pipeline

| Faza | Nazwa | Systemy | Akcja |
|---|---|---|---|
| 1 | **Analyze** | 7 | Sprawdź pamięć; przeczytaj `architecture`, `roadmap`, `NEXT_STEPS` |
| 2 | **Prune** | 1 | Usu nieużywane importy, martwe funkcje, porzucone pliki |
| 3 | **Upgrade** | 9, 10 | Sprawdź wpływ SEO/Performance; weryfikuj kompatybilność zależności |
| 4 | **Optimize** | 10 | O(n) efektywność; profiluj render; CWV compliance |
| 5 | **Validate** | 5 | `npm run typecheck && npm run lint && npm run build` |
| 6 | **Polish** | 11, 16, 17 | UX microinteraction, 8px grid, WCAG AAA |
| 7 | **Growth** | 14, 15 | Schema.org injection, internal links optimization, E-E-A-T verify |

### UI Completion Gate (Faza 6)

```
┌─────────────────────────────────────────────────┐
│ UI COMPLETION GATE                              │
├─────────────────────────────────────────────────┤
│ System 16 (8px Spacing):   [PASS / FAIL]        │
│ System 17 (WCAG AAA):      [PASS / FAIL]        │
│ Gate Result: [PASS → complete | FAIL → blocked] │
└─────────────────────────────────────────────────┘
```

---

## 9. Instalacja i pierwsze uruchomienie

Mesh jest już zainstalowany w `/home/iblu/BLUSHOP/44mesh/`. Poniżej krok po kroku, jak pracować od zera.

### Wymagania

- **Python 3.11+** (mesh engine — absolutny wymóg)
- **Node.js + npm** ( TypeScript core runtime)
- **PostgreSQL** + Drizzle (jeśli używasz `mesh-*` TS-packages do produkcji)
- Brak kluczy API (probe jest deterministyczny -- zero-config)

### Sanity check na mesh health

```bash
ls /home/iblu/BLUSHOP/44mesh/ALIEN.py              # confirm launcher
ls /home/iblu/BLUSHOP/44mesh/skills/skills.json     # confirm skills registry
ls /home/iblu/BLUSHOP/44mesh/runtime/bridge/skill_agent_map.json  # System 42
```

### Pierwszy probe

```bash
python3 /home/iblu/BLUSHOP/44mesh/ALIEN.py . --task "audit health mesh"
```

Spodziewane w wyjściu (JSON envelope):

```json
{
  "mesh": "44-system",
  "subsystems_count": 44,
  "failed_subsystems": [],
  "mesh_capacity": {
    "total_agents_registered": 168,
    "total_skills_available": 903,
    "total_agent_capacity": 2016
  }
}
```

Jeśli `subsystems_count != 44` lub `failed_subsystems` niepusta — patrz [Rozwiązywanie problemów](#21-rozwiązywanie-problemów).

---

## 10. Probe API — komendy CLI

### Kanoniczna forma

```bash
python3 /home/iblu/BLUSHOP/44mesh/ALIEN.py <workspace> [persist_dir] --task "<prompt>" [--model "<provider/model>"]
```

- `<workspace>` — ścieżka analizowanego katalogu (`.` = bieżący). **Bezwzględnie** podaj.workspace, w którym znajduje się analizowany kod — **NIE** katalog mesh'a.
- `[persist_dir]` — opcjonalny katalog stanu sesji (domyślnie w `<workspace>/db`).
- `--task "<prompt>"` — opis zadania (analityka, audit, refaktoring).
- `--model "<provider>[/<model_name>]"` — opt-in (P6) LLM-enhanced re-ranking. Bez flagi → deterministyczny probe.

### Najczęstsze warianty

```bash
# 1. Szybki audit health prosto z workspace'u usera
python3 /home/iblu/BLUSHOP/44mesh/ALIEN.py . --task "audit health mesh"

# 2. Pełny probe konkretnego projektu (np. BLUSHOP)
python3 /home/iblu/BLUSHOP/44mesh/ALIEN.py /home/iblu/BLUSHOP --task "refactor cart module"

# 3. LLM-enhanced routing (opt-in, P6 — wymaga skonfigurowanego provider'a)
python3 /home/iblu/BLUSHOP/44mesh/ALIEN.py . --task "audit security" --model "copilot"
python3 /home/iblu/BLUSHOP/44mesh/ALIEN.py . --model "cursor/claude-3.5-sonnet" --task "refactor"

# 4. Wymuś świeży probe (omijając cache 60s TTL)
ALIEN_PROBE_CACHE_TTL=0 python3 /home/iblu/BLUSHOP/44mesh/ALIEN.py . --task "..."
```

### Cache probe'a

- Idempotentny z TTL 60s w `/tmp/alien_probe_cache/`.
- Wyłącz cache całkowicie: `ALIEN_PROBE_CACHE_TTL=0`.
- Wydajność: < 1s cold, < 0.2s warm; pełny nie-compact probe ~5–6s (równoległy `ThreadPoolExecutor`).

---

## 11. Jak interpretować wyjście probe

Probe emituje:
1. **Operation log** (stderr) — szczegóły rejestracji agentów i działania narzędzi.
2. **Assignment table** (stdout) — czytelny widok przypisanych agentów i skilla.
3. **JSON envelope** (stdout, ostatni blok JSON) — dane programowe.

### Pola JSON envelope (krytyczne)

| Pole | Spodziewana wartość | Co oznacza |
|---|---|---|
| `mesh` | `"44-system"` | Etykieta konkretnie 44-mesh'a |
| `subsystems_count` | `44` | **Musi = 44** — potwierdza 44/44 online |
| `failed_subsystems` | `[]` (pusta) | Lista błędnych subsystemów — niepusta = degraded mode |
| `mesh_capacity.total_agents_registered` | `168` | Pool agentów |
| `mesh_capacity.total_skills_available` | `903` | Całkowity rejestr skilla |
| `mesh_capacity.total_agent_capacity` | `2016` | Współbieżne sloty (168 × 12) |
| `mesh_capacity.agents_assigned_this_task` | 1–12 | Rzeczywista liczba przypisana do tego promptu |
| `mesh_capacity.skills_matched_this_task` | N | Skille przetrafione semantycznie |
| `context_preload.all_loaded` | `true` / `false` | Czy cała prekomputacja Wave 1 została załadowana |
| `recommended_shards` | `["S1:...", "S2:...", "S5:..."]` | Proponowane shard'y kontekstu dynamicznego |
| `session_continuity` | `{...}` | Pamięć cross-session: poprzedni prompt, agenti, correlation IDs |
| `skills_matched` | `[{id, score}]` | Lista dopasowanych skilla z wynikami (0.0–1.0) |
| `agents_assigned` | `[{agent_name, task_id, skill_ids, status}]` | Lista konkretnych agentów i zadań |

### Ścieżka działania probe'a (co się dzieje pod maską)

```
ALIEN.py . --task "..." 
  → load skills.json (903 entries, 256D embeddings)
  → load runtime/bridge/skill_agent_map.json (305+ mappings)
  → register 13 division agents + 168 sub-agent registry
  → select_skills (semantic, top-N)
  → assign 8–12 parallel agents (waves of ALIEN_WAVE_SIZE)
  → execute safe tool calls (safe_file_edit/safe_terminal/safe_delegate)
  → emit JSON envelope + assignment table
  → cache 60s TTL w /tmp/alien_probe_cache/
```

---

## 12. Mesh CLI (TypeScript core)

Poza launcherem Pythona istnieje TS-owy mesh CLI (pakiety `mesh-core`, `mesh-flow`, `mesh-{agents,tools,skills,memory,knowledge,governance,observability}`).

```bash
mesh init           # Zainicjuj projekt z przykładowym flow
mesh dev            # Watch mode z auto-reload
mesh run <flow>     # Wykonaj flow
mesh trace          # Podgląd execution traces
mesh visualize      # Generuj diagramy (Mermaid, GraphViz, Cytoscape.js)
```

### Standardowa walidacja repozytorium

```bash
npm run lint && npm run typecheck && npm run build     # standardowa walidacja (przed commit)
npm run test                       # Vitest unit tests
npm run test:coverage              # z pokryciem
npm run ai-config:sync             # sync kanonicznego ai-config do 8 adapterów IDE
npm run rules:check                # verify zero drift (CI egzekwuje)
```

---

## 13. Pre-Computation Protocol — 2 fale kontekstu

Przed każdym promptem mesh ładuje kontekst **postępowo**, dwiema falami — ~67% redukcja kosztów tokenów względem starego 6-plikowego patternu.

### Wave 1 (zawsze — ~2.5K tokenów)

1. `ai-config/docs/ECC-AMC-MASTER-DOCS-ESSENCE.md` (compressed context reduction layer ~200 linii)
2. `ai-config/docs/KNOWLEDGE_GRAPH_SUMMARY.md` (knowledge graph — 44-mesh topology, communities, god nodes)
3. `ai-config/docs/NEXT_STEPS.md` (pierwsze 100 linii — priorytety + status)

### Wave 2 (na żądanie — ~5–8K tokenów, gdy kod się zmienia)

- `ai-config/docs/architecture.md` (jeśli edycja architektury)
- `ai-config/docs/file-map.md` (jeśli szukanie plików)
- `ai-config/docs/roadmap.md` (jeśli planowanie / roadmap)

### Indexed alternative

Plik `ai-config/PRE_COMPUTATION_INDEXED.md` łączy całą prekomputację w jeden plik z anchorami sekcji. Czytaj tylko sekcje wg typu zadania:

| Typ zadania | Sekcje | ~Linii |
|---|---|---|
| bugfix | STACK, MESH, ARCH, FILEMAP, NEXT | ~250 |
| feature | STACK, MESH, ARCH, ROADMAP, NEXT | ~250 |
| security | STACK, MESH, SECURITY, NEXT | ~180 |
| design | STACK, MESH, DESIGN_DNA, FILEMAP | ~200 |
| default | STACK, MESH, ARCH, NEXT | ~220 |

### Hash-based skip

Jeśli `content_hash` z probe'a dla pliku pasuje do poprzedniej tury — pomiń ponowne czytanie. Wymuś pełny re-read: `ALIEN_PRECOMPUTATION_FORCE_READ=1`.

---

## 14. `/usemesh` — pełny przebieg komendy (8 kroków)

`/usemesh` to **globalny trigger** — działa z dowolnego katalogu, każdej IDE, każdego projektu. Skill jest zainstalowany w `~/.config/opencode/skills/`, `~/.claude/skills/`, oraz `~/.agents/skills/`.

### Użycie

```
/usemesh                           # traktuj bieżącą rozmowę jako task
/usemesh "opis zadania"            # uruchom z explicit opisem
```

### 8 kroków przebiegu komendy

#### Krok 0 — Search the current directory first

Przed uruchomieniem probe'a użyj `Glob/Grep/Read` w bieżącym katalogu roboczym, aby uziemić probe w realnym kodzie. Nie zakładaj layoutu projektu.

#### Krok 1 — Run the 44-mesh probe

```bash
python3 /home/iblu/BLUSHOP/44mesh/ALIEN.py . --task "OPIS_ZADANIA"
```

Pierwszy `.` to workspace (bieżący katalog). `ALIEN.py` jest pod ścieżką absolutną, więc Canonical mesh jest znajdywany niezależnie od cwd.

#### Krok 2 — Load pre-computation context

Wykonaj Wave 1 + (na żądanie) Wave 2 z `ai-config/docs/`. Jeśli plik brakuje — zgłoś raz i jedź dalej.

#### Krok 3 — Read & report probe output (all 44 online)

Sprawdź obowiązkowo:

- `mesh` === `"44-system"`
- `subsystems_count` === **44**
- `failed_subsystems` === `[]`
- `context_preload.all_loaded` (true = pełna podwalina kontekstu)
- `mesh_capacity`: 168 agents, 903 skills, 2016 slots
- `skills_matched`, `agents_assigned` (pełna, nie skrócona)
- **System 42 (Agency Catalog Bridge):** `available: true`, `bridge_active: true`, `division_agents_mapped: 13/13`, `total_mappings_loaded: 305+`, `orphaned_skill_ids: 0`.

#### Krok 4 — Graphify check

- Sprawdź czy istnieje `graphify-out/graph.json` w katalogu roboczym.
- Jeśli tak — przeczytaj `graphify-out/GRAPH_REPORT.md` przed szukaniem plików (god-node detection, community clusters, dependencies).
- **Po zmianach kodu** uruchom `/graphify . --update`, aby graf pozostał aktualny.

#### Krok 5 — Assign 8 parallel sub-agents (full mesh coverage)

Mandatory 8 slotów — pokrywa wszystkie 44 systemy. Mapowanie slotów:

| Slot | Agent | Coverage (ID systemów) |
|---|---|---|
| 1 | Engineering | Cognitive (1,2,3,6,7,42) + Infrastructure (4,5,22,23) — System 42 bridge |
| 2 | Security | System 8 (Security & Compliance) |
| 3 | Performance | System 10 (Core Web Vitals) |
| 4 | Design/UX | Polish (11,16,17) + Design DNA (43,44) |
| 5 | Medical/Compliance | System 8 + System 17 (gdy YMYL/HIPAA) |
| 6 | i18n/Content | Growth (9,12,13,14,15,20) |
| 7 | Review | Orchestrator (21,28) |
| 8 | Crawler/Research | Crawler Capability Wave (38,39,40,41) |

Pozostałe systemy (18,19,24,25,26,27,29,30,31,32,33,34,35,36,37) są obsłużone przez always-on mesh rules i raportują do najbliższego domennie slotu (np. S24 Knowledge Graph → Slot 1; S32-37 Hermes → Slot 1; S18 analytics → Slot 3; S19 deployment → Slot 7; S25 self-evolution → Slot 1; S29-31 → Slot 7).

**Nigdy nie zapadaj poniżej 8 slotów.** Jeśli nie ma 8 domenowych agentów — wypełnij resztę ReviewerAgent, SecurityAgent, PerformanceAgent, DesignAgent.

#### Krok 6 — Proceed with the task (full power)

Aplikuj 7-fazowy pipeline (Analyze → Prune → Upgrade → Optimize → Validate → Polish → Growth) używając matched-skills i assigned agents. Uruchom `npm run typecheck && npm run lint && npm run build` (Subsystem 5 — Validation Pipeline), gdy w katalogu są te skrypty.

#### Krok 7 — Emit the 44-mesh Task Summary (MANDATORY)

Emituj na końcu odpowiedzi lub **natychmiast** przy stopie / interruption. Pełen szablon w [§19](#19-szablony-task-summary). Pełna 44-system checklist (wszystkie ✓/—/⏸) jest emitowana tylko gdy:

- jawne żądanie ("show full mesh summary"),
- stop / interruption,
- degradacja (`available: false` u jakiegokolwiek systemu),
- System 42 `bridge_active: false`.

---

## 15. Adaptery IDE (8 środowisk, zero drift)

`ai-config/` to canonical source of truth. Adaptory są **generowane** — dostępne w:

| Adapter | Plik |
|---|---|
| Cursor | `.cursor/rules/` |
| Copilot | `.github/copilot-instructions.md` |
| Kilocode | `.kilocode/` (synced rules) |
| Windsurf | `.windsurfrules` |
| Zed | `.zed/rules` |
| OpenCode | `.opencode/` |
| Continue | `.continue/` |
| Devin | `.devin/` |

### Sync i walidacja

```bash
npm run ai-config:sync    # kanoniczna reguły → 8 adapterów
npm run rules:check       # CI egzekwuje zero drift
```

Reguła: po edycji czegokolwiek w `ai-config/`, **zawsze** uruchom sync i sprawdź drift, zanim zacommitujesz.

---

## 16. Tryb pełnej mocy vs degraded mode

### Full power (44/44)

Warunki:

- `mesh === "44-system"`
- `subsystems_count === 44`
- `failed_subsystems === []`
- System 42: `available: true`, `bridge_active: true`, `division_agents_mapped === 13`, `orphaned_skill_ids === 0`.

### Degraded mode

Gdy którykolwiek subsystem raportuje `available: false`:

1. Zwróć uwagę na pole `reason` w błędzie.
2. Retry raz (jednorazowe błędy importu/temp-file).
3. Jeśli ponownie błądzi — **raportuj prominently** i kontynuuj z always-on mesh rules.

System 42 offline oznacza, że agency catalog jest zdegradowany — sub-agenty nadal route'ują przez legacy inline mapę, ale 13 division agents nie otrzyma capabilities.

---

## 17. Walidacja mesh health

### Komendy diagnostyczne

```bash
# 1. Pełny probe (compact fallback dla /usemesh)
python3 /home/iblu/BLUSHOP/44mesh/ALIEN.py . --task "mesh health check"

# 2. Pełny probe wymuszony fresh (pomija cache)
ALIEN_PROBE_CACHE_TTL=0 python3 /home/iblu/BLUSHOP/44mesh/ALIEN.py . --task "mesh health check"

# 3. Sprawdzenie cykli zależności
python3 -c "
import sys; sys.path.insert(0, '/home/iblu/BLUSHOP/44mesh')
from runtime.dependency_graph import SystemDependencyGraph
g = SystemDependencyGraph()
assert len(g.detect_circular()) == 0
print('OK: no circular deps')
"

# 4. Diagram Mermaid zależności
python3 -c "
import sys; sys.path.insert(0, '/home/iblu/BLUSHOP/44mesh')
from runtime.dependency_graph import SystemDependencyGraph
print(SystemDependencyGraph().to_mermaid())
"
```

### Raporty opisowe health

Mesh generuje `MESH_HEALTH_REPORT_*.md` (timestampowane). Sprawdź istnienie i świeżość raportu przed ważnymi zmianami.

### Co sprawdzać absolutnie

- `subsystems_count === 44` — pełność mesh'a
- `failed_subsystems` pusta — brak degradacji
- System 42: `bridge_active: true`, 13/13 division agents, **0 orphans**
- `total_agents_registered === 168`
- `total_skills_available === 903`
- `total_agent_capacity === 2016`

---

## 18. Diagram przebiegu — od promptu do wyniku

```
User prompt: "/usemesh abc"
  │
  ▼
[0] Skill loader (usemesh) → inject /usemesh workflow instructions
  │
  ▼
[Krok 0] Glob/Grep/Read current cwd → uziemić w kodzie projektu
  │
  ▼
[Krok 1] python3 44mesh/ALIEN.py . --task "abc"
  │  ├─ load skills.json (903, 256D)
  │  ├─ load runtime/bridge/skill_agent_map.json (305+ + 13 divisions)
  │  ├─ register 168 sub-agents + 13 division agents
  │  ├─ select_skills (semantic, top-N)
  │  └─ assign 8–12 parallel agents (waves of 12)
  │
  ▼
[Krok 2] Wave 1: PRE_COMPUTATION_INDEXED.md [STACK]+[MESH], ESSENCE.md,
         KNOWLEDGE_GRAPH_SUMMARY.md, NEXT_STEPS.md (1–100)
  │
  ▼
[Krok 3] VerifyJSON: mesh=44-system, count=44, failed=[], S42 bridge=active
  │
  ▼
[Krok 4] Graphify check (graph.json / GRAPH_REPORT.md jeśli istnieje)
  │
  ▼
[Krok 5] 8 parallel sub-agents (1 Cognitive+Infra /  2 Security / 3 Perf /
         4 Design+DNA / 5 Medical / 6 Growth / 7 Orchestrator / 8 Crawler)
  │
  ▼
[Krok 6] 7-Phase Pipeline: Analyze → Prune → Upgrade → Optimize → Validate → Polish → Growth
  │
  ▼
[Krok 7] Emit 44-Mesh Task Summary (mandatory) → user
```

---

## 19. Szablony Task Summary

### Kompaktowy (mandatory każda tura)

```
**44-Mesh Task Summary**
**Phase:** [Analyze|Prune|Upgrade|Optimize|Validate|Polish|Growth]
**Engaged:** [system IDs, comma-separated — all 44 if full power]
**Skipped:** [system IDs, comma-separated]
**Partial:** [system IDs, comma-separated]

**Mesh Capacity:**
- Mesh label: [must be "44-system"]
- Subsystems count: [must be 44]
- Agents registered: [168]
- Skills available: [903]
- Total agent capacity: [2016 concurrent slots]
- Agents assigned this task: [N]
- Skills matched this task: [N]

**System 42 — Agency Catalog Bridge:** [available ✓/✗ | bridge_active ✓/✗ | divisions 13/13 | mappings N | orphans 0]
**Skills Matched:** [all skill_ids with scores, not truncated]
**Agents Assigned:** [all agent:task pairs with skill_ids]

**Validation:** [typecheck ✓|✗ | lint ✓|✗ | build ✓|✗ | N/A]
**Compliance:** [PII ✓|✗ | A11y ✓|✗ | N/A]
**Power Mode:** [FULL (44/44) | DEGRADED (N/44 — list failed systems)]
**Remaining:** [pending work or "none — complete"]
```

### Pełna 44-System Engagement Checklist

Emituj tylko gdy: jawne żądanie / stop / interruption / degraded / S42 offline.

```
Cognitive Cluster:
1. Secure Tool Action Wrapping: ✓/—/⏸
2. Dynamic Skill Registry: ✓/—/⏸
3. Sub-Agent Orchestration: ✓/—/⏸
6. Standardized Prompt Templating: ✓/—/⏸
7. Persistent Memory & Context: ✓/—/⏸
24. Knowledge Graph Intelligence: ✓/—/⏸
26. Model Intelligence Router: ✓/—/⏸
27. Repository Cognition Engine: ✓/—/⏸
29. Execution Intelligence: ✓/—/⏸
30. Context Intelligence: ✓/—/⏸
31. Adaptive Planning: ✓/—/⏸
42. Agency Catalog Bridge: ✓/—/⏸

Infrastructure Cluster:
4. Structured Operation Logging: ✓/—/⏸
5. Validation Pipeline: ✓/—/⏸
8. Security & Compliance: ✓/—/⏸
10. Core Web Vitals & Perf Optimizer: ✓/—/⏸
18. Analytics & Feedback Intelligence: ✓/—/⏸
19. Deployment & Release Intelligence: ✓/—/⏸
22. Runtime Kernel: ✓/—/⏸
23. Event Intelligence Mesh: ✓/—/⏸
25. Self-Evolution Engine: ✓/—/⏸

Growth Cluster:
9. SEO Intelligence Engine: ✓/—/⏸
12. Conversion Rate Optimization: ✓/—/⏸
13. Content Quality & E-E-A-T: ✓/—/⏸
14. Structured Data & Rich Snippet: ✓/—/⏸
15. Internal Linking Graph Optimizer: ✓/—/⏸
20. Reputation & Trust Signal: ✓/—/⏸

Polish Cluster:
11. UX Polish & Microinteraction: ✓/—/⏸
16. Visual & Brand Consistency: ✓/—/⏸
17. Accessibility Enforcement: ✓/—/⏸

Orchestrator Cluster:
21. Final Polish Orchestrator: ✓/—/⏸
28. Durable Workflow Engine: ✓/—/⏸

Hermes Enhancement:
32. Skill Evolution: ✓/—/⏸
33. Persistent Memory v2: ✓/—/⏸
34. Plugin System: ✓/—/⏸
35. MCP Integration: ✓/—/⏸
36. Cron Scheduler: ✓/—/⏸
37. Messaging Gateway: ✓/—/⏸

Crawler Capability Wave:
38. Web Crawl Engine: ✓/—/⏸
39. Deep Crawl Traversal: ✓/—/⏸
40. Content Extraction Intelligence: ✓/—/⏸
41. Crawl Source Intelligence: ✓/—/⏸

Design DNA Cluster:
43. Design DNA Extraction: ✓/—/⏸
44. Visual Effects Rendering: ✓/—/⏸

**Remaining Work:** [phases/systems do ukończenia lub "none — task complete"]
```

Legenda: ✓ gotowe · — pominięte (poza zakresem) · ⏸ rozpoczęte ale nie ukończone (przerwane)

---

## 20. Najlepsze praktyki

### Mesh integrity

- Nigdy nie milcząco degraduj — każde `available: false` musi być raportowane.
- Po każdej zmianie w `ALIEN.py` lub `runtime/` uruchom `/graphify . --update`.
- Unikaj zewnętrznego dependency LLM dla probe'a — flaga `--model` jest opt-in (P6).
- Po skończeniu pracy nad kodem: `npm run ai-config:sync && npm run rules:check`.

### Secure tool wrapping (System 1)

- Agenty używają wyłącznie `safe_file_edit`, `safe_terminal`, `safe_delegate`.
- Nigdy bezpośrednich wywołań plik/terminal z agentów.
- W high-risk env (HIPAA) compliance tier blokuje Schweitzer commands.

### Pre-computation

- Zawsze ładuj Wave 1 (~2.5K tokenów). Pomijanie Wave 1 = wzrost kosztu ~67%.
- Używaj `PRE_COMPUTATION_INDEXED.md` zamiast czytania pełnych plików — anchorowane sekcje wg task-type.
- Hash-based skip gdy kontekst się nie zmienił.

### Agent dispatch

- **Minimum 8 równoległych agentów** per prompt (mandatory per /usemesh).
- Maksimum 12 (wave size = 12 slotów / agent).
- Pokrycie mandatory: cogntive+infra / security / performance / design+dna / medical / growth / orchestrator / crawler.

### Code rules

- Pliki > 300 linii: split na `/core`, `/intelligence`, `/infrastructure`.
- Mikrointerakcje: `duration-200 ease-in-out` (default).
- WCAG AAA: `aria-*`, kontrast > 7:1 na consultation/pricing surfaces.
- Medyczny safe copy: bez obietnic, bez diagnoz, variability-aware.

### Live surfaces (minimalne edycje)

Nigdy nie przepisuj milcząco tych plików — przeczytaj dokumentację modułu najpierw:

- `ALIEN.py` (master launcher)
- `runtime/{interfaces,events,bootstrap}.py`
- `skills/skills.json`, `skills/skill-to-system-map.json`
- `runtime/bridge/skill_agent_map.json` (System 42)
- `runtime/kernel/`, `runtime/event_mesh/`, `runtime/model_router/`
- `ai-config/` (kanoniczne — 8 adapterów zależy od tego)

### Removed / superseded (nie reintroduce)

- 21-system / 31-system / 41-system mesh variants — zastąpione przez 44-mesh.
- Inline skill→agent maps — zastąpione przez System 42.
- Zewnętrzny LLM API dependency dla probe'a — probe deterministyczny.
- Inline pre-computation reading pattern (stare 6-plikowe) — zastąpiony przez 2-wave.

---

## 21. Rozwiązywanie problemów

### Probe nie zwraca JSON / non-zero exit

1. Sprawdź `ls /home/iblu/BLUSHOP/44mesh/ALIEN.py` — czy plik istnieje.
2. Sprawdź `python3 -c "import json; json.load(open('/home/iblu/BLUSHOP/44mesh/skills/skills.json'))"` — czy `skills.json` jest ważnym JSON.
3. Sprawdź `python3 -c "import json; json.load(open('/home/iblu/BLUSHOP/44mesh/runtime/bridge/skill_agent_map.json'))"` — System 42 bridge ważnym JSON.
4. Retry raz. Jeśli nadal błądzi — kontynuuj z always-on mesh rules (raportuj błąd w summary).

### Subsystem raportuje `available: false`

1. Sprawdź pole `reason` w błędzie.
2. Retry raz (transient import/temp issues).
3. Jeśli ponownie ten sam subsystem — raportuj prominently w summary i jedź dalej.

### System 42 offline

- Agency catalog zdegradowany — sub-agenty = fallback do legacy inline map.
- 13 division agents nie otrzyma skill capabilities.
- Sprawdź integralność `runtime/bridge/skill_agent_map.json` i rejestruj ponownie.

### `subsystems_count != 44`

- Sprawdź czy workspace zawiera `44mesh/` (regularny projekt ziemia — nie 44mesh dir sam w sobie).
- Sprawdź czy nie wywołujesz starej kopii ALIEN.py z innej lokalizacji.
- Wymuś fresh probe: `ALIEN_PROBE_CACHE_TTL=0 python3 ...`.

### Adapter drift w CI

- Uruchom `npm run ai-config:sync && npm run rules:check`.
- Jeśli rules:check fails — sprawdź diff rzędu adapterów, jeżeli which adapter driftował, re-sync.

### CUDA warning

Jeśli widzisz: `CUDA initialization: The NVIDIA driver on your system is too old` — to ostrzeżenie PyTorch, **nie** wpływa na probe. Mesh deterministycznie omija GPU.

### Cache stucki

- Ręczne czyszczenie: `rm -rf /tmp/alien_probe_cache/`.
- Wymuś fresh probe każdym razem: `ALIEN_PROBE_CACHE_TTL=0`.

### Probe trwa > 6s

- Pełny nie-compact probe ~5–6s (równoległy `ThreadPoolExecutor`).
- Normalnym jest <0.2s warm. Jeśli trwa >10s — cóż szukaj `/tmp/alien_probe_cache/` jeśli zablokowane locki.

---

## 22. Roadmap (P0–P10)

| Priorytet | Obszar | Status |
|---|---|---|
| P0 | Mesh integrity (44/44 subsystems online) | ✅ Gotowe |
| P1 | Agency Catalog Bridge (System 42) | ✅ Gotowe — 13 divisions, 305+ mappings, 0 orphans |
| P2 | Skill registry (903 skills, 256D embeddings) | ✅ Gotowe |
| P3 | Sub-agent pool (168 agents, 2 016 slots) | ✅ Gotowe |
| P4 | Adapter coverage (8 IDEs, zero drift) | ✅ Gotowe |
| P5 | Knowledge graph sync (`/graphify . --update`) | 📋 W toku |
| P6 | LLM-enhanced routing (opt-in `--model`) | 📋 Zaplanowane |
| P7 | Per-system READMEs (43, 44) | 📋 Zaplanowane |
| P8 | Plugin system expansion (System 34) | 📋 Zaplanowane |
| P9 | Crawl source registry (System 41) | 📋 Zaplanowane |
| P10 | Obsidian integration depth | 📋 Zaplanowane |

Łańcuch zależności: **P0 → P1 → P2 → P3 → P4** | P5–P10 równolegle.

### Kontrola scope

- Przed rozpoczęciem nowej pracy mesh sprawdź `ai-config/docs/NEXT_STEPS.md` — aby uniknąć scope creep.
- Scope mesh'a ustalony na **44 subsystems / 8 klastrów** — nowa praca rozszerza głębokość, nie liczbę, chyba że jawna Wave-5 expansion jest zatwierdzona.

---

## 23. Indeks plików referencyjnych

### Pliki kanoniczne (live surfaces — minimalne edycje)

| Plik | Cel |
|---|---|
| `ALIEN.py` | Master launcher — wszystkie 44 subsystemy (~463 KB, single Python entry point) |
| `runtime/interfaces.py` | Cluster, SystemId, Result[T,E], Subsystem ABC |
| `runtime/events.py` | Cluster-isolated event bus |
| `runtime/bootstrap.py` | Runtime entry point, wires all modules |
| `runtime/bridge/skill_agent_map.json` | System 42 — 305+ skill→agent mappings, 13 division agents |
| `skills/skills.json` | 903-skill registry (256D embeddings) |
| `skills/skill-to-system-map.json` | Skill ↔ subsystem mappings |

### Dokumentacja

| Plik | Opis |
|---|---|
| `README.md` | Top-level 44-mesh overview (~217 linii) |
| `ARCHITECTURE.md` | Pełna 44-system architektura (~1 750 linii) |
| `MESH_INDEX.md` | Kompletny katalog systemów z file-map i statusem (~1 082 linii) |
| `21-SYSTEM-MESH-GUIDE.md` | Operacyjny guide dla poprzedniej generacji mesh'a (~654 linie — historyczne) |
| `44-MESH-GUIDE-PL.md` | **Ten plik** |
| `DESIGN.md` | Token registry design-system'u |
| `EXECUTION_ARCHITECTURE.md` | Infrastruktura secure execution (~702 linie) |
| `ORCHESTRATION_ARCHITECTURE.md` | Orkiestracja agentów, routing, planning (~566 linii) |
| `KNOWLEDGE_ARCHITECTURE.md` | Three-layer memory model, vector embeddings (~508 linii) |
| `MESH_EVOLUTION.md` | Analytics, benchmarking, routing optimization (~634 linie) |
| `MESH_HEALTH_REPORT_*.md` | Timestampowane raporty health |

### ai-config

| Plik | Sekcje / cel |
|---|---|
| `ai-config/PRE_COMPUTATION_INDEXED.md` | Task-typed context index (bugfix/feature/security/design/default) |
| `ai-config/docs/ECC-AMC-MASTER-DOCS-ESSENCE.md` | Compressed context reduction layer (~200 linii) |
| `ai-config/docs/KNOWLEDGE_GRAPH_SUMMARY.md` | Knowledge graph of 44-mesh (~670 linii) |
| `ai-config/docs/NEXT_STEPS.md` | Priorytety + status |
| `ai-config/docs/architecture.md` | Architektura (200 linii dla prekomputacji) |
| `ai-config/docs/file-map.md` | Mapa plików (100 linii) |
| `ai-config/docs/roadmap.md` | Roadmap (100 linii) |
| `ai-config/docs/SECURITY_REMEDIATION_GUIDE.md` | Bezpieczeństwo |
| `ai-config/docs/ARCHITECTURE_REFERENCE.md` | Architektura (referencja) |
| `ai-config/docs/flows.md` | Bug fix flows |
| `ai-config/docs/api-map.md` | API map |
| `ai-config/docs/agent-rules.md` | Agent rules |
| `ai-config/docs/DESIGN_PIPELINE_GUIDE.md` | Design pipeline |

### Per-system implementations

44 katalogi w `alien-systems/system-NN-<slug>/` — jeden na każdy subsystem (np. `system-01-secure-tool-action-wrapping/`, `system-42-agency-catalog-bridge/`, `system-44-visual-effects-rendering/`).

### External infra

| Katalog | Cel |
|---|---|
| `alien-infrastructure/` | TS/Python infra: db, validation, mcp-integration, plugin-system, messaging-gateway, cron-scheduler, context-compression, api |
| `mesh-core/` | TypeScript core runtime (`@44mesh/core`) |
| `mesh-flow/` | Flow decorations (`@decorators`) |
| `mesh-{agents,tools,skills,memory,knowledge,governance,observability}/` | TS mesh packages |
| `obsidian-second-brain/` | 44-command AI-first vault research toolkit (Python) |
| `core/` | Shared Python utilities (embeddings, logging) |
| `orchestrator/` | Polish conductor entry point |
| `db/` | Session state (JSON persistence) |

---

*Koniec dokumentu — 44-System Mesh Kompletny przewodnik v2026.07.28*