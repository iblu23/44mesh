---
trigger: model_decision
description: ALIEN orchestrator runtime alignment for core entrypoints (Python + TypeScript)
globs: "{main.py,ALIEN.py,alien-agents/core/**/*.ts,alien-agents/core/ParallelExecutionEngine/**,alien-agents/specialists/**/*.ts,alien-agents/subagents/**/*.ts,alien-infrastructure/validation/**/*.ts,alien-memory/src/**/*.ts}"
---

# Orchestrator Runtime

- Keep runtime behavior aligned between the Python entrypoint (`main.py` / `ALIEN.py`) and the in-repo TypeScript agent platform (`alien-agents/`, `alien-infrastructure/validation/`, `alien-memory/`).
- Python remains the authoritative runtime for orchestration policy; the TypeScript platform implements the same contract for per-request in-repo execution, DAG parallelism, and validation.
- Preserve semantic routing, memory/safety posture, PII redaction, and subsystem intent across both runtimes.
- Avoid contract drift between implementation and documented policy: any new core agent / specialist / subagent / check must be added to both runtimes **or** explicitly scoped to one runtime with a `runtime` marker in its contract.
- Validation pipeline artefacts (`alien-infrastructure/validation/`) must emit provenance metadata for every check — never skip the crypto-signed trail.
