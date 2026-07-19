---
trigger: model_decision
description: ALIEN orchestrator skill and registry sync for metadata files
globs: "{skills/**/*.json,alien-agents/contracts/**/*.json,alien-agents/contracts/**/*.ts,alien-agents/core/**/contract.json,alien-agents/specialists/**/contract.json,alien-agents/subagents/**/contract.json,ai-docs/skill-map/**/*.json}"
---

# Orchestrator Registry

- Keep skill metadata coherent with orchestrator registration behavior across:
  - `skills/skills.json` (Python LangChain runtime)
  - `alien-agents/contracts/schemas.json` and per-agent `contract.json` (TypeScript in-repo platform)
  - `ai-docs/skill-map/{assistant,conversion,medical}.json` (chat / skill-routing)
- Preserve risk/safety and routing metadata consistency across skills.
- Apply additive, backward-compatible updates to the registry.
- Renaming or removing a skill/agent requires simultaneous updates in all three registries above **plus** `AGENTS.md`, `.github/agents/ALIEN.agent.md`, `.github/copilot-instructions.md`, and the Cursor contract at `.cursor/rules/000-alien-cursor-orchestrator-contract.mdc`.
