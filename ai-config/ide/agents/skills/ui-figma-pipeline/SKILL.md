---
name: ui-figma-pipeline
description: UI component extraction from the ALIEN codebase, Tailwind token normalisation, Figma frame creation via Stitch MCP, versioned design snapshot management, and post-enhancement glassmorphism fidelity verification.
---

# UI-Figma Pipeline Skill

Apply [AI_SYSTEM_PROMPT.md](../../../AI_SYSTEM_PROMPT.md) first.

## Automatic Invocation

Selected automatically when prompt intent involves Figma synchronisation, design token export, Stitch MCP operations, UI-to-design-file conversion, or versioned snapshot diffs.

## Governing Principle

This skill is a **design system compiler**, not a generative designer.

- Map existing tokens — never invent values
- Structure reusable components with normalised variants and Auto Layout
- Return `UNMAPPED` instead of guessing a missing token binding
- Follow `DESIGN.md` for all semantic palette, geometry, depth, typography, and spacing decisions

## Pipeline Steps

```
1. Extract   → Read component source; identify Tailwind tokens
2. Normalise → Map tokens to DESIGN.md primitives (palette, spacing, radius, shadow)
3. Detect    → Identify reusable component boundaries and variant axes
4. Snapshot  → Save raw snapshot (pre-enhancement) with version label
5. Sync      → Push frames to Figma via Stitch MCP tools
6. Apply     → Set ALIEN design system (colours, typography, shape, GlassPanel layers)
7. Enhance   → Apply glassmorphism fidelity (backdrop blur, gradient borders, shimmer)
8. Snapshot  → Save enhanced snapshot (post-enhancement) with version label
9. Validate  → Confirm completeness; list any UNMAPPED tokens
```

## Token Normalisation Reference

| Tailwind Class                    | DESIGN.md Token        |
| --------------------------------- | ---------------------- |
| `bg-[#775262]`                    | `brand-plum-deep`      |
| `border-[rgba(206,163,120,0.18)]` | `border-glass`         |
| `backdrop-blur-[24px]`            | GlassPanel L3 backdrop |
| `rounded-[2rem]`                  | panel border-radius    |
| `p-8` / `gap-4`                   | 8px grid (32px / 16px) |

## Hard Rules

- Always call Stitch MCP tools in sequential pipeline order
- Never skip token normalisation — partial mapping blocks downstream fidelity
- Always save both pre- and post-enhancement snapshots with version labels
- Never overwrite an existing Figma frame without a version label on both old and new
- Retry failed steps with corrected input; never proceed with incomplete data

## Guardrails

- Only map to tokens present in `DESIGN.md` — no ad hoc values
- Glassmorphism enhancement must not re-introduce non-canonical colours
- Medical content in frames must follow the same compliance constraints as production copy
