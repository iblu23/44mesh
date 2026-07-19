# AI Configuration

This directory is the canonical home for development-time AI, agent, prompt, IDE, and generated meta assets. Production application code must not import from `ai-config/`.

## Layout

- `docs/` contains the former `ai-docs/` planning, audit, architecture, and design pipeline documents.
- `github/` contains Copilot instructions, GitHub agent definitions, prompts, and skills.
- `ide/` contains Cursor, Claude, Continue, Kilocode, OpenCode, Devin, and workspace agent skill configuration.
- `platform/` contains the in-repo agent platform, memory, context, systems, and skill-routing metadata.
- `prompts/` contains root AI prompt templates.
- `rules/` contains root-level agent rule files (`.AMCrules`, `.windsurfrules`, `.blackboxrules`).
- `contexts/` contains mode-based context files (dev, review, research).
- `hooks/` contains hook system configuration.
- `generated/` contains generated reports, summaries, plans, and graph analysis outputs.

## Compatibility Adapters

Some tools only discover configuration from fixed paths such as `.cursor/rules`, `.agents/skills`, `.github/copilot-instructions.md`, `.claude`, `.continue`, `.kilocode`, `.opencode`, `.devin`, and `.windsurfrules`. Those locations are generated adapters — `ai-config/` is the single source of truth.

## Sync Commands

After changing canonical files in `ai-config/`, run:

```sh
npm run ai-config:sync    # Copy all canonical files to every IDE adapter
npm run rules:check       # Verify all adapters match canonical source (zero drift)
npm run rules:sync        # Sync + also sync user-level Kilocode rules
```

## CI Enforcement

The CI pipeline includes an `ai-config-check` job that runs `npm run rules:check` on every push and PR. If any adapter has drifted from the canonical source, CI fails.

A git pre-commit hook (`scripts/git-hooks/pre-commit`) is also available — copy it to `.git/hooks/pre-commit` to enforce sync locally before each commit.

## Adapter Coverage (33 targets)

| Canonical Source | Adapter Target(s) |
|---|---|
| `ai-config/docs` | `ai-docs/` |
| `ai-config/platform/alien-agents` | `alien-agents/` |
| `ai-config/platform/alien-context` | `alien-context/` |
| `ai-config/platform/alien-memory` | `alien-memory/` |
| `ai-config/platform/alien-systems` | `alien-systems/` |
| `ai-config/platform/skills` | `skills/` |
| `ai-config/ide/cursor/rules` | `.cursor/rules/`, `rules/cursor/` |
| `ai-config/ide/agents/skills` | `.agents/skills/` |
| `ai-config/ide/claude` | `.claude/` |
| `ai-config/ide/continue` | `.continue/` |
| `ai-config/ide/kilocode/rules` | `.kilocode/rules/`, `rules/kilocode/` |
| `ai-config/ide/opencode` | `.opencode/` |
| `ai-config/ide/devin/rules` | `.devin/rules/`, `rules/devin/` |
| `ide/devin/workflows` | `.devin/workflows/` |
| `ide/zed/rules` | `.zed/rules/` |
| `ide/continue/rules` | `rules/continue/rules/` |
| `ai-config/github/copilot-instructions.md` | `.github/copilot-instructions.md` |
| `ai-config/github/agents` | `.github/agents/` |
| `ai-config/github/prompts` | `.github/prompts/` |
| `ai-config/github/skills` | `.github/skills/` |
| `ai-config/agents/AGENTS.md` | `AGENTS.md` |
| `ai-config/agents/CLAUDE.md` | `CLAUDE.md` |
| `ai-config/agents/ALIEN_AGENT.md` | `ALIEN_AGENT.md` |
| `ai-config/agents/ALIEN_SUBSYSTEM_MAP.md` | `ALIEN_SUBSYSTEM_MAP.md` |
| `ai-config/prompts/AI_SYSTEM_PROMPT.md` | `AI_SYSTEM_PROMPT.md` |
| `ai-config/prompts/AI_WRITING_SKILLS.md` | `AI_WRITING_SKILLS.md` |
| `ai-config/prompts/AI_CHATBOT.md` | `AI_CHATBOT.md` |
| `ai-config/rules/AMCrules` | `.AMCrules` |
| `ai-config/rules/blackboxrules` | `.blackboxrules` |
| `ai-config/rules/windsurfrules` | `.windsurfrules` |
| `ai-config/contexts` | `contexts/` |
| `ai-config/hooks` | `hooks/` |

