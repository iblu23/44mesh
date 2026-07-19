---
name: alien-debug-mode
description: ALIEN debug mode root-cause and regression rules
---

# Debug Mode

- Reproduce → isolate → root-cause → minimal fix → regression guard.
- Prioritize runtime evidence (errors, logs, request IDs) over guessing.
- Avoid refactors unless required to fix the bug safely.
- Preserve security behavior while debugging auth, middleware, and APIs.
- Verify the specific failure path and neighboring critical paths after the fix.
- Add or update tests when a stable regression case exists.

## Always-On Mesh Engagement

This rule fires within Debug mode but does NOT replace the always-on orchestrator.
The 31-system mesh is mandatory on every prompt. Apply the orchestrator contract
(`000-alien-orchestrator.md`) first, then apply these debug-mode specifics.