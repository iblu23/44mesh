---
name: obsidian-second-brain
description: 44-command vault for daily capture, thinking, research, and vault meta — second brain wired to the 31-system ALIEN mesh.
---

# Obsidian Second Brain Skill

## Automatic Invocation

Selected when prompt intent involves `obsidian-*`, `/obsidian-*`, vault operations, note-taking, personal knowledge management, research capture, idea synthesis, or `[[wikilinks]]` graph traversal.

## Vault Location

```
Obsidian Vault/.opencode/
├── AGENTS.md                    ← Operating manual + 44-command routing table
├── commands/<name>.md           ← 44 command instruction files
├── references/                  ← Schema, AI-first rules, folder map, templates
├── scripts/eval/                ← Retrieval eval harness
├── pyproject.toml               ← Python deps
```

## Command Categories

| Category | Count | Scope |
|----------|-------|-------|
| Vault | 15 | Daily writing, capture, find, save |
| Thinking | 13 | Synthesis, decisions, learning, review |
| Research | 9 | Web/Perplexity/Grok/X/YouTube/podcast |
| Meta | 7 | Init, health, export, visualize |

## AI-First Rules (non-negotiable)

All vault writes must follow `references/ai-first-rules.md`:
1. Self-contained context
2. `## For future Claude` preamble
3. Rich frontmatter (`type`, `date`, `tags`, `ai-first: true`)
4. Recency markers per external claim
5. Sources preserved verbatim
6. `[[wikilinks]]` mandatory
7. Confidence levels

## 31-System Integration

See `ai-config/platform/alien-context/shards/S11-obsidian-vault.md` for the complete wiring table mapping each of the 44 commands to the 31 ALIEN subsystems (Cognitive, Infrastructure, Growth, Polish, Orchestrator clusters).

## Bilingual Routing

EN + ES trigger phrases defined in `AGENTS.md` for all 44 commands.
