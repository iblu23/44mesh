---
trigger: model_decision
description: ALIEN orchestrator contract sync across policy and docs
globs: "{ai-docs/skill-routing.md,ai-docs/NEXT_STEPS.md,ai-docs/roadmap.md,ai-docs/INDEX.md,ai-docs/COMPLETED_WORK.md,ai-docs/agent-platform.md,ai-docs/observability/**,.github/copilot-instructions.md,.cursor/rules/000-alien-cursor-orchestrator-contract.mdc,.cursor/rules/alien-current-delivery-focus.mdc,AGENTS.md,CLAUDE.md,ALIEN_AGENT.md,.github/agents/ALIEN.agent.md,alien-agents/contracts/schemas.json,skills/skills.json}"
---

# Orchestrator Doc Sync

- Keep orchestrator contract synchronized across all declared mirror files.
- Reflect sub-agent or routing changes consistently in docs and packaging.
- Do not update one contract file in isolation when sync files are affected.
- When the current delivery focus changes (new shipped surface / removed surface), update in order:
  1. `.github/copilot-instructions.md` (canonical)
  2. `.cursor/rules/000-alien-cursor-orchestrator-contract.mdc`
  3. `.cursor/rules/alien-current-delivery-focus.mdc`
  4. `AGENTS.md#Current Delivery Focus`
  5. `ai-docs/NEXT_STEPS.md#Recent Delivery`
  6. `ai-docs/roadmap.md#Current Focus`
  7. `ai-docs/COMPLETED_WORK.md#Recent Major Changes`
  8. Run `npm run rules:materialize` and `npm run rules:check`.
