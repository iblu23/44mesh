---
name: genjutsu-theme-presets
description: Nine-theme preset engine — default/minecraft/win95/papyrus/hackernews/winxp/gameboy/nord/terminal — swapped at runtime via html[data-theme-preset] attribute and CSS var overrides. Use when an agent needs multi-theme support, retro OS skins, or attribute-driven CSS var swaps.
license: AGPL-3.0
---

# genjutsu-theme-presets

Nine-theme preset engine driven by a single `data-theme-preset` attribute on `<html>`.

## When to Use

- A project needs runtime-swappable themes (default purple mono, minecraft, win95, papyrus, hackernews, winxp, gameboy, nord, terminal).
- Porting genjutsu's "appearances" settings panel pattern (preset + grid + cursor trail toggles).
- Building retro OS skins or any attribute-driven CSS variable swap system.

## Source

- **Repo:** https://github.com/iamovi/genjutsu
- **License:** AGPL-3.0 (Copyright 2026 Ovi ren)
- **Files:**
  - `src/index.css:130-1262` (per-preset `:root[data-theme-preset="..."]` blocks + primitive overrides)
  - `src/index.css:16-30` (preset-scoped `html` background-color rules)
  - `src/components/theme-provider.tsx` (`ThemePreset` union, `presetValues`, attribute setter, localStorage)
  - `tailwind.config.ts:25-71` (HSL CSS-var color mapping)

## Design DNA

Type contract (`theme-provider.tsx`):
```ts
export type ThemePreset =
  | "default" | "minecraft" | "win95" | "papyrus"
  | "hackernews" | "winxp" | "gameboy" | "nord" | "terminal";
```

Apply mechanism:
```ts
root.setAttribute("data-theme-preset", preset);
```

Each preset redefines the full HSL token block on `:root[data-theme-preset="<name>"]` plus a dark variant. Example, papyrus (`src/index.css:690-720`):
```css
:root[data-theme-preset="papyrus"] {
  --background: 40 40% 80%;
  --foreground: 30 50% 10%;
  --primary: 15 80% 25%;      /* Wax Seal Red */
  --radius: 0px;
  --shadow-gum: 2px 2px 0px rgba(0,0,0,0.1);
  --glow: 15 80% 25%;
}
```

Per-preset primitive overrides are scoped with `!important` so preset identity beats utility classes. Example, terminal (`src/index.css:1218-1228`):
```css
html[data-theme-preset="terminal"] .gum-btn {
  background-color: transparent !important;
  border: 1px solid #00ff41 !important;
  color: #00ff41 !important;
  text-shadow: 0 0 5px #00ff41 !important;
  animation: terminal-flicker 0.1s infinite alternate !important;
}
```

The nine presets at a glance (each redefines the full HSL token block):
- `default` — purple mono, `--primary: 270 30% 63%`, `--radius: 3px`, gum shadow `hsl(0 0% 5%)`.
- `minecraft` — dirt/grass palette, `--primary: 103 44% 38%` (grass green), 7-layer `body::before` background.
- `win95` — teal desktop `#008080`, `--radius: 0px`, inset bevel shadows replace `--shadow-gum`.
- `papyrus` — wax-seal red `--primary: 15 80% 25%`, `--radius: 0px`, SVG noise texture on `.gum-card::after`.
- `hackernews` — orange-on-beige, minimal shadow, Verdana-leaning stack (`src/index.css:803-878`).
- `winxp` — Luna blue + meadow green, gradient title bars on `.gum-card:not(button)::before` (`src/index.css:930-948`).
- `gameboy` — 4-shade green monochrome, `--radius: 0px`, dot-matrix feel (`src/index.css:980-1063`).
- `nord` — polar night + frost blue, `--primary: 213 32% 39%`, hover gradients on cards (`src/index.css:1065-1156`).
- `terminal` — phosphor green `#00ff41` on black, `terminal-flicker` animation on buttons, scanline `body::before` at `z-index: 40` (`src/index.css:1185-1262`).

Storage: `localStorage["genjutsu-appearance-preset"]`, validated against `presetValues` via `oneOf()` so a corrupt value falls back to `"default"` — never crashes on bad input.

`data-grid` (blueprint/dotted/scanlines/none) and `data-shadow-walk` (privacy mode) attributes ride the same root effect, so appearance is one attribute mutation, one style recalc, zero JS re-render.

## Integration Notes

- **Token discipline:** BLUSHOP `tokens.css` is hex-based (plum/champagne); genjutsu uses HSL space-separated triples. To port, either (a) convert each preset's HSL to hex and add a `data-theme-preset` block in `tokens.css`, or (b) introduce a parallel HSL token file. Every new preset color must be a token and documented in `DESIGN.md` (BLUSHOP rule #1) — never invent outside the registry.
- **Reduced motion:** The `terminal` preset runs `terminal-flicker 0.1s infinite alternate` on every `.gum-btn` — a 10Hz continuous animation that violates WCAG 2.3.1 and reduced-motion parity. Wrap it: `@media (prefers-reduced-motion: no-preference) { html[data-theme-preset="terminal"] .gum-btn { animation: terminal-flicker 0.1s infinite alternate !important; } }`. Default the rule OFF; enable only when the user has not requested reduced motion (BLUSHOP rule #4). Same gate for any preset parallax.
- **A11y:** gameboy (4-shade green) and terminal (green-on-black) cannot hit WCAG AAA 7:1 for body text. Treat them as opt-in novelty modes, never as the default. Surface a contrast warning in the appearance UI.
- **Performance:** One attribute mutation cascades all CSS vars in a single style recalc — no JS re-render. The `!important` per-preset overrides are a readability tax; keep them but document why (preset identity must beat utility classes).
- **License:** AGPL-3.0 — reference only, do not vend into BLUSHOP production without compatibility review.

## Triggers

theme preset, data-theme-preset, runtime theme swap, minecraft theme, win95 theme, papyrus theme, hackernews theme, winxp theme, gameboy theme, nord theme, terminal theme, retro OS skin, appearance settings, multi-theme, css var swap
