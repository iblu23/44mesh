# Orchestrator alignment (from Cursor rules)

## Orchestrator registry

# Orchestrator Registry

- Keep skill metadata coherent with orchestrator registration behavior across:
  - `skills/skills.json` (Python LangChain runtime)
  - `alien-agents/contracts/schemas.json` and per-agent `contract.json` (TypeScript in-repo platform)
  - `ai-docs/skill-map/{assistant,conversion,medical}.json` (chat / skill-routing)
- Preserve risk/safety and routing metadata consistency across skills.
- Apply additive, backward-compatible updates to the registry.
- Renaming or removing a skill/agent requires simultaneous updates in all three registries above **plus** `AGENTS.md`, `.github/agents/ALIEN.agent.md`, `.github/copilot-instructions.md`, and the Cursor contract at `.cursor/rules/000-alien-cursor-orchestrator-contract.mdc`.

## Orchestrator doc sync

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

## Orchestrator runtime

# Orchestrator Runtime

- Keep runtime behavior aligned between the Python entrypoint (`main.py` / `ALIEN.py`) and the in-repo TypeScript agent platform (`alien-agents/`, `alien-infrastructure/validation/`, `alien-memory/`).
- Python remains the authoritative runtime for orchestration policy; the TypeScript platform implements the same contract for per-request in-repo execution, DAG parallelism, and validation.
- Preserve semantic routing, memory/safety posture, PII redaction, and subsystem intent across both runtimes.
- Avoid contract drift between implementation and documented policy: any new core agent / specialist / subagent / check must be added to both runtimes **or** explicitly scoped to one runtime with a `runtime` marker in its contract.
- Validation pipeline artefacts (`alien-infrastructure/validation/`) must emit provenance metadata for every check — never skip the crypto-signed trail.
