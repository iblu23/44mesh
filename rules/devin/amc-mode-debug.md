---
trigger: model_decision
description: ALIEN debug mode root-cause and regression rules
globs: "**/*.{ts,tsx,js,jsx}"
---

# Debug Mode

- Reproduce -> isolate -> root-cause -> minimal fix -> regression guard.
- Prioritize runtime evidence (errors, logs, request IDs) over guessing.
- Avoid refactors unless required to fix the bug safely.
- Preserve security behavior while debugging auth, middleware, and APIs.
- Verify the specific failure path and neighboring critical paths after the fix.
- Add or update tests when a stable regression case exists.
