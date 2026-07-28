# 44-Mesh — 10 kroków od odpalenia IDE do wyniku

> **Companion do:** `44-MESH-GUIDE-PL.md` (pełna referencja)  
> **Cel:** Minimalna, akcyjna ścieżka od uruchomienia IDE do wyemitowania Task Summary  
> **Wymaganie wstępne:** `ALIEN.py` w `/home/iblu/BLUSHOP/44mesh/`, skill `/usemesh` zainstalowany w IDE

---

## Krok 1 — Uruchom IDE i otwórz workspace projektu

Otwórz **Cursor / Copilot / Kilocode / Windsurf / Zed / OpenCode / Continue / Devin** z katalogiem **projektu** (nie katalogiem 44mesh).

```bash
# W terminalu lub w GUI IDE:
cursor /home/iblu/BLUSHOP           # jeśli BLUSHOP to Twój projekt
# lub po prostu otworzy projekt przez "File → Open Folder"
```

- Skill `/usemesh` jest już instalowany w `~/.config/opencode/skills/`, `~/.claude/skills/`, `~/.agents/skills/` → restart IDE za pierwszym razem był wymagany, teraz jest pod stockingiem.
- Adaptery reguł (`.cursor/rules/`, `.github/copilot-instructions.md`, `.windsurfrules`, `.zed/rules`, `.opencode/`, `.continue/`, `.devin/`, `.kilocode/`) są wygenerowane z `ai-config/` — weryfikuje je `npm run rules:check`. Jeśli drift → `npm run ai-config:sync && npm run rules:check`.

---

## Krok 2 — Sanity check mesh health (przed pierwszym zadaniem)

W terminalu IDE (lub w bash toolu agenta) odpal deterministyczny probe bez opisu zadania:

```bash
python3 /home/iblu/BLUSHOP/44mesh/ALIEN.py . --task "audit health mesh"
```

**W JSON envelope sprawdź (mandatory):**

| Pole | Spodziewana wartość | If fail |
|---|---|---|
| `mesh` | `"44-system"` | Konfiguracja — patrz [Rozwiązywanie problemów §21 w GUIDE-PL] |
| `subsystems_count` | `44` | Probe uruchomiony ze złej lokalizacji |
| `failed_subsystems` | `[]` | Raportuj prominently, retry raz |
| `mesh_capacity.total_agents_registered` | `168` | — |
| `mesh_capacity.total_skills_available` | `903` | — |
| `mesh_capacity.total_agent_capacity` | `2016` | — |

**System 42 (Agency Catalog Bridge) — krytyczne:**

```
available            ✓
bridge_active        ✓
division_agents_mapped    13 / 13
total_mappings_loaded    305+
orphaned_skill_ids      0
```

Jeśli System 42 offline → kontynuuj z always-on mesh rules, ale **jawnie raportuj degraded** w summary.

> **Po przejściu sanity check możesz używać mesh do realnych zadań.**

---

## Krok 3 — Wpisz `/usemesh` z opisem zadania

W oknie chatu IDE (lub agentic panelu) wpisz:

```
/usemesh <opis zadania w 1-2 zdaniach>
```

Przykłady:

```
/usemesh refactor cart checkout service with Drizzle ORM
/usemesh audit security of /api/admin endpoints for RBAC gaps
/usemesh add JSON-LD Schema.org MedicalProcedure to /procedures pages
```

Skill `/usemesh` wstrzykuje do konwersacji **workflow instructions** (8 kroków przebiegu, poniżej kroki 4–10).

Jeśli opis pominiesz (`/usemesh` bez argumentów) — mesh przyjmie **bieżący kontekst konwersacji jako task**.

---

## Krok 4 — Krok 0 workflow: uziemię probe w kodzie projektu (Glob/Grep/Read)

Zanim probe ruszy, agent przeszuka bieżący katalog roboczy pod kątem plików relevant do zadania. **Nie zakładaj layout'u projektu.** Narzędzia:

- `Glob` — znajdź pliki wg pattern (`**/*.ts`, `src/components/**/*.tsx`)
- `Grep` — wyszukaj treści (`const.*MedicalProcedure`, `TODO.*auth`)
- `Read` — przeczytaj konkretne sekcje (z `offset`/`limit` dla dużych plików)

Cel: uziemić semantic matching probe'a w **realnym kodzie**, nie w ogólnych założeniach.

---

## Krok 5 — Krok 1 workflow: uruchom 44-mesh probe z opisem zadania

Agent wykonuje:

```bash
python3 /home/iblu/BLUSHOP/44mesh/ALIEN.py . --task "<opis zadania z kroku 3 verbatim>"
```

- Pierwszy `.` = bieżący cwd (workspace projektu).
- `ALIEN.py` jest **absolutny** — niezależnie od cwd canonical mesh zostaje znaleziony.
- Cache 60s TTL w `/tmp/alien_probe_cache/`. Wymuś fresh: `ALIEN_PROBE_CACHE_TTL=0`.
- Opcjonalnie LLM-enhanced routing (P6, opt-in): `--model "copilot"` lub `--model "cursor/claude-3.5-sonnet"`.

**Co dzieje się pod maską:**

```
load skills.json (903, 256D embeddings)
  → load runtime/bridge/skill_agent_map.json (305+ mappings, 13 divisions)
    → register 168 sub-agents + 13 division agents
      → select_skills (semantic, top-N)
        → assign 8–12 parallel agents (waves of 12 slots)
          → execute safe tool calls (safe_file_edit / safe_terminal / safe_delegate)
            → emit JSON envelope + assignment table
```

---

## Krok 6 — Krok 2–3 workflow: załaduj prekomputację i zweryfikuj wyjście

### Krok 2 — Wave 1 prekomputacji (~2.5K tokenów, zawsze)

Agent czyta:

1. `ai-config/docs/ECC-AMC-MASTER-DOCS-ESSENCE.md` (~200 linii — esencja)
2. `ai-config/docs/KNOWLEDGE_GRAPH_SUMMARY.md` (graf wiedzy 44-mesh)
3. `ai-config/docs/NEXT_STEPS.md` (pierwsze 100 linii)

**Skipped file (brak w workspace projektu) → zgłoś raz, jedź dalej.**

Wave 2 (na żądanie): `architecture.md`, `file-map.md`, `roadmap.md` wg task typu (patrz tabela w §13 GUIDE-PL).

### Krok 3 — Weryfikacja mandatoriów z JSON envelope

| Pole | Wymagane | Reagowanie |
|---|---|---|
| `mesh` | `"44-system"` | Full power — go |
| `subsystems_count` | === `44` | Inaczej — degraded, raportuj |
| `failed_subsystems` | `[]` (pusta) | Inaczej — degraded, ×2 retry |
| `mesh_capacity.total_agents_registered` | `168` | — |
| `mesh_capacity.total_skills_available` | `903` | — |
| `mesh_capacity.total_agent_capacity` | `2016` | — |
| `skills_matched` | lista `[{id, score}]` | Wypisz w summary (bez obcinania) |
| `agents_assigned` | lista `[{agent_name, task_id, skill_ids}]` | Wypisz w summary |
| `recommended_shards` | dynamic shards | Ładuj na żądanie |
| **System 42** | `available/bridge_active: true`, 13/13, 0 orphans, 305+ mappings | Offline → fallback do legacy inline mapy |

---

## Krok 7 — Krok 4 workflow: graphify check (jeśli graf już istnieje)

Agent sprawdza czy w cwd istnieje `graphify-out/graph.json`.

- **Jeśli tak** → czyta `graphify-out/GRAPH_REPORT.md` przed jakimkolwiek szukaniem plików (god-node detection, community clusters, dependencies). To drastycznie skraca czas dotarcia do właściwego modułu.
- **Jeśli nie** → note'uje i idzie dalej (mesh działa bez grafu).

> **Po skończeniu kodu** w Kroku 9 uruchom `/graphify . --update`, aby graf był świeży przed następnym promptem.

---

## Krok 8 — Krok 5 workflow: przypisz 8 równoległych sub-agentów

**Mandatory 8 slotów** — pełne pokrycie 44 systemów. Nigdy nie zapadaj poniżej 8.

| Slot | Agent | Coverage (system IDs) |
|---|---|---|
| 1 | **Engineering** | Cognitive (1,2,3,6,7,42) + Infrastructure (4,5,22,23) — System 42 bridge route |
| 2 | **Security** | System 8 (Security & Compliance) |
| 3 | **Performance** | System 10 (Core Web Vitals) |
| 4 | **Design/UX** | Polish (11,16,17) + Design DNA (43,44) |
| 5 | **Medical/Compliance** | System 8 + System 17 (gdy YMYL/HIPAA relevant) |
| 6 | **i18n/Content** | Growth (9,12,13,14,15,20) |
| 7 | **Review** | Orchestrator (21,28) |
| 8 | **Crawler/Research** | Crawler Capability Wave (38,39,40,41) |

Pozostałe systemy (18,19,24,25,26,27,29,30,31,32,33,34,35,36,37) obsługiwane są przez always-on mesh rules i raportują do najbliższego domenie slotu.

**Brak 8 domenowych agentów dla tego promptu?** Wypełnij resztę `ReviewerAgent`, `SecurityAgent`, `PerformanceAgent`, `DesignAgent` jako default multi-perspective reviewers.

---

## Krok 9 — Krok 6 workflow: wykonaj 7-fazowy Pipeline

Pełna moc mesh'a wykonuje sekwencyjnie:

```
1. Analyze    → System 7     (memory; przeczytaj architecture / roadmap / NEXT_STEPS)
2. Prune      → System 1     (usuń martwy kod, nieużywane importy, orphan files)
3. Upgrade    → Systems 9,10 (sprawdź wpływ SEO/Perf; weryfikuj kompatybilność deps)
4. Optimize   → System 10    (O(n) analiza; profil render; CWV compliance)
5. Validate   → System 5     (npm run typecheck && npm run lint && npm run build)
6. Polish     → Systems 11,16,17 (UX microinteractions, 8px grid, WCAG AAA)
7. Growth     → Systems 14,15 (Schema.org injection, internal links, E-E-A-T verify)
```

### UI Completion Gate (Faza 6 — blokuje, jeśli FAIL)

```
┌─────────────────────────────────────────────────┐
│ UI COMPLETION GATE                              │
├─────────────────────────────────────────────────┤
│ System 16 (8px Spacing):   [PASS / FAIL]        │
│ System 17 (WCAG AAA):      [PASS / FAIL]        │
│ Gate Result: [PASS → complete | FAIL → blocked] │
└─────────────────────────────────────────────────┘
```

### Po kodzie → uruchom `/graphify . --update`

Jeśli w Krokach 1–7 pipeline'u były jakiekolwiek zmiany w kodzie — uruchom `/graphify . --update`, aby `graphify-out/graph.json` był świeży przed następnym promptem.

---

## Krok 10 — Krok 7 workflow: wyemituj 44-Mesh Task Summary (mandatory)

Na końcu odpowiedzi (lub **natychmiast** przy stopie / interruption) wyemituj:

```
**44-Mesh Task Summary**
**Phase:** [Analyze|Prune|Upgrade|Optimize|Validate|Polish|Growth]
**Engaged:** [system IDs, comma-separated — all 44 if full power]
**Skipped:** [system IDs, comma-separated]
**Partial:** [system IDs, comma-separated]

**Mesh Capacity:**
- Mesh label: 44-system
- Subsystems count: 44
- Agents registered: 168
- Skills available: 903
- Total agent capacity: 2016 concurrent slots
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

Pełna 44-system checklist (wszystkie ✓/—/⏸) emitowana tylko gdy: jawne żądanie, stop/interruption, degraded, lub System 42 offline. Szablon w `44-MESH-GUIDE-PL.md` §19.

---

## Diagram cudzoziemca — 10 kroków w pigułce

```
[1] Otwórz IDE + workspace projektu
       │
       ▼
[2] Sanity:  python3 44mesh/ALIEN.py . --task "audit health mesh"
       │       weryfikuj: mesh=44-system, count=44, failed=[], S42 active
       ▼
[3] Wpisz:  /usemesh "<opis zadania>"
       │       skill wstrzykuje workflow (Kroki 0-7)
       ▼
[4] [K0] Glob/Grep/Read cwd → uziemić w realnym kodzie
       │
       ▼
[5] [K1] python3 44mesh/ALIEN.py . --task "..."  (cache 60s, optional --model)
       │       → emit JSON envelope + assignment table
       ▼
[6] [K2-3] Wave 1 prekomputacji + weryfikuj mandatoria JSON
       │       (44/44, S42 bridge, 168/903/2016)
       ▼
[7] [K4] Graphify check (graph.json / GRAPH_REPORT.md jeśli istnieje)
       │
       ▼
[8] [K5] 8 równoległych sub-agentów (Engineering/Security/Perf/Design/Medical/Growth/Review/Crawler)
       │
       ▼
[9] [K6] 7-Phase Pipeline: Analyze → Prune → Upgrade → Optimize → Validate → Polish → Growth
       │       + npm run typecheck && lint && build (jeśli skrypty obecne)
       │       + /graphify . --update po zmianach kodu
       ▼
[10] [K7] Emit 44-Mesh Task Summary (mandatory, kompaktowy)
```

---

## Najczęstsze warianty

| Scenariusz | Co się zmienia |
|---|---|
| **Szybki audit (bez zmian kodu)** | Pomiń Krok 9 (Pipeline Phase 2–7); Krok 10 w fazie `Analyze` |
| **Bug fix** | Wave 2 ładuje `flows.md` + `api-map.md`; Pipeline zaczyna od `Prune → Upgrade → Validate` |
| **New feature** | Wave 2 ładuje `NEXT_STEPS.md` + `agent-rules.md`; pełny 7-Phase |
| **Security audit** | Wave 2 ładuje `SECURITY_REMEDIATION_GUIDE.md`; Slot 2 (Security) jest primary |
| **UI / Design** | Wave 2 ładuje `DESIGN_PIPELINE_GUIDE.md` + `runtime/design_dna/`; Slot 4 primary |
| **Crawl zewnętrznych danych** | Slot 8 (Crawler) primary; wczytaj `runtime/crawler_wave/` |
| **LLM-enhanced routing** | Dodaj `--model "cursor/claude-3.5-sonnet"` do probe w Kroku 5 (opt-in P6) |
| **Wymusz fresh probe** | `ALIEN_PROBE_CACHE_TTL=0 python3 ...` — omija cache 60s |

---

## Czego NIE robić

- **Nie pomijaj** sanity check w Kroku 2 — degraded mesh musi być jawnie raportowany.
- **Nie zapadaj poniżej 8 agentów** w Kroku 8 — mesh projektowany pod 8-way parallel.
- **Nie uruchamiaj probe z katalogu 44mesh** — workspace musi być **projektem usera**, nie mesh'em samym.
- **Nie modyfikuj milcząco** Live Surfaces (`ALIEN.py`, `runtime/{interfaces,events,bootstrap}.py`, `skills/skills.json`, `runtime/bridge/skill_agent_map.json`, `ai-config/`) — czytaj docs modułu najpierw.
- **Nie reintroduce** 21-system / 31-system / 41-system variants — zastąpione przez 44-mesh.
- **Nie pomijaj** `/graphify . --update` po zmianach w `ALIEN.py` lub `runtime/`.
- **Nie używaj** inline skill→agent maps — zastąpione przez System 42.

---

*Koniec — 10 kroków od odpalenia IDE do wyemitowania Task Summary.*  
*Pełna referencja: `44-MESH-GUIDE-PL.md` w tym samym katalogu.*