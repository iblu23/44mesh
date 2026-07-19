# ALIEN Agents Decoupled Layer

This directory contains decoupled, stateless agent scaffolds.

## Structure

- core: foundational execution agents
- specialists: domain-specific execution agents
- subagents: utility or composite agents
- contracts: shared interface and JSON schema
- mappings: planner machine-readable agent-to-system bindings
- validation: static decoupling validation checks

## Parallel Execution Engine

Phase 4 adds a reusable execution engine at
`alien-agents/core/ParallelExecutionEngine` with modular entry points:

- planner interface and DAG validation: `planner.ts`
- core executor with dependency-aware scheduler: `engine.ts`
- action resolver contract: `actionRegistry.ts`
- resource locking safety layer: `resourceManager.ts`
- agent-facing execute(context, systems): `index.ts`
- example DAG and trace artifacts: `examples/`

## Stateless Contract

All agents implement:

- execute(context, systems)

where context is InputContext and systems is SystemsBinding.

No module imports global orchestration rules. Dependencies are provided through input payload and systems bindings.
