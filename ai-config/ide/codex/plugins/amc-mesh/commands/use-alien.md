---
description: Engage the ALIEN 43-system mesh for the current task
argument-hint: [task description]
allowed-tools: [Read, Glob, Grep, Bash, Write, Edit]
---

# Use ALIEN Mesh

The user invoked this command with: $ARGUMENTS

Engage the ALIEN 43-system AI operating kernel for the requested work. Treat the
arguments as the task description. If no arguments were supplied, use the
user's current request.

## Preflight

1. Confirm the workspace root contains `ALIEN.py` and `AGENTS.md`.
2. Preserve existing user changes and follow the closest applicable
   `AGENTS.md` instructions.
3. Load the mandatory Wave 1 context before inspecting source code:
   `ECC-ALIEN-MASTER-DOCS-ESSENCE.md`, the available task-specific KG extract,
   and the first 100 lines of `ai-docs/NEXT_STEPS.md`.
4. For code changes, load only the relevant Wave 2 architecture, file-map, and
   roadmap sections plus the probe's recommended `alien-context/shards/` files.
5. If a documented context file is absent, report it once and continue with
   the closest generated or indexed equivalent.

## Plan

1. Restate the task, constraints, and verification criteria concisely.
2. Classify the task as bugfix, feature, security, design, or default.
3. Use parallel agents only when explicitly requested or required by the
   applicable workspace instructions and when independent work exists.
4. Keep medical safety, security/privacy, accessibility, and `DESIGN.md`
   constraints ahead of implementation convenience.

## Commands

1. Run the local mesh probe from the workspace root:

   ```bash
   python3 ALIEN.py . --task "$ARGUMENTS"
   ```

   When no arguments were supplied, replace `$ARGUMENTS` with a concise,
   shell-safe description of the current request.
2. Read the probe's task classification, recommended shards, matched skills,
   assigned agents, mesh capacity, and failed subsystem list.
3. Perform the requested work using the smallest relevant set of ALIEN skills.
4. Never add an external LLM provider or make network calls unless the user
   explicitly authorizes them.

## Verification

1. Run targeted tests for changed behavior.
2. For code changes, run the proportionate project gates (lint, typecheck,
   tests, and build where warranted).
3. After modifying repository code or canonical AI configuration, run:

   ```bash
   npm run ai-config:sync
   /graphify . --update
   ```

4. Report any unavailable command or failed gate without claiming success.

## Summary

Return a compact ALIEN task summary containing:

- task classification and loaded context
- mesh health and any failed subsystems
- skills used and agent assignments, if any
- files changed and validations run
- remaining risks or follow-up work

## Next Steps

Recommend only the most relevant next action. Do not expand scope or perform
deployment, publication, destructive changes, or external communication
without explicit authorization.
