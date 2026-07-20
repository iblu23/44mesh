---
name: genjutsu-grid-backgrounds
description: Four background grid modes — blueprint (40px linear), dotted (24px radial), scanlines (4px horizontal), none — applied via html[data-grid] attribute on a fixed body::before layer at z-index 0, tinted with --primary. Minecraft preset overrides with a 7-layer GPU-heavy background. Use when an agent needs a decorative grid, blueprint grid, or scanline overlay.
license: AGPL-3.0
---

# genjutsu-grid-backgrounds

Four decorative background grid modes driven by `html[data-grid]` on a fixed `body::before` layer, tinted with `--primary`.

## When to Use

- A surface needs a decorative blueprint grid, dotted grid, scanline overlay, or no grid at all.
- Porting genjutsu's `data-grid` attribute pattern (blueprint / dotted / scanlines / none).
- Building any primary-color-tinted background texture that must sit behind content but never intercept pointer events.

## Source

- **Repo:** https://github.com/iamovi/genjutsu
- **License:** AGPL-3.0 (Copyright 2026 Ovi ren)
- **Files:**
  - `src/index.css:296-359` (default `body::before` + four `data-grid` variants + minecraft 7-layer override + win95 disable)
  - `src/index.css:397-401` (`#root { position: relative }` so content sits above the grid)
  - `src/components/theme-provider.tsx:232` (`root.setAttribute("data-grid", grid)`)
  - `src/index.css:1191-1199` (terminal preset scanline override with `z-index: 40`)

## Design DNA

Base layer (`src/index.css:296-308`):
```css
body::before {
  content: "";
  position: fixed; inset: 0;
  z-index: 0;                       /* behind content, above body color */
  pointer-events: none;
  background-image:
    linear-gradient(hsl(var(--primary) / 0.07) 1px, transparent 1px),
    linear-gradient(90deg, hsl(var(--primary) / 0.07) 1px, transparent 1px);
  background-size: 40px 40px;
}
```

Four grid modes (`src/index.css:310-329`):
```css
html[data-grid="blueprint"] body::before {
  background-image:
    linear-gradient(hsl(var(--primary) / 0.07) 1px, transparent 1px),
    linear-gradient(90deg, hsl(var(--primary) / 0.07) 1px, transparent 1px);
  background-size: 40px 40px;
}

html[data-grid="dotted"] body::before {
  background-image: radial-gradient(hsl(var(--primary) / 0.2) 1.5px, transparent 1.5px);
  background-size: 24px 24px;
}

html[data-grid="scanlines"] body::before {
  background-image: linear-gradient(transparent 50%, hsl(var(--primary) / 0.05) 50%);
  background-size: 100% 4px;
}

html[data-grid="none"] body::before { background-image: none; }
```

Content stays above the grid (`src/index.css:397-401`):
```css
#root { position: relative; }
```

Minecraft 7-layer override (`src/index.css:331-342`) — dirt, grass top, block seams, 64px grid, 8px noise, two repeating gradients at 8px. Dark variant at `344-355`. Win95 disables the grid entirely (`357-359`).

## Integration Notes

- **Token discipline:** All grids are tinted with `hsl(var(--primary) / alpha)` — already token-driven. When porting to BLUSHOP, `--primary` maps to plum-deep `#775262`; either keep the HSL conversion in a parallel token (`--primary-hsl`) or convert the alpha-bearing gradients to use `color-mix(in srgb, var(--plum-deep) 7%, transparent)` so no hex leaks in (BLUSHOP rule #1). The minecraft override uses hardcoded HSL dirt colors (`hsl(106 42% 40%)` etc.) — these are preset-specific brand colors and should become tokens if reused: `--minecraft-grass`, `--minecraft-dirt`, etc., documented in `DESIGN.md`.
- **Reduced motion:** The grids are static (no animation), so `prefers-reduced-motion` is satisfied by default. The terminal preset scanline layer is also static. The only motion risk is if a future preset adds a scrolling/parallax grid — that MUST be gated with `@media (prefers-reduced-motion: no-preference)` (BLUSHOP rule #4).
- **A11y:** Grids are `pointer-events: none` and purely decorative — no keyboard/AT impact. Verify the grid alpha (0.05–0.2) does not reduce body text contrast below WCAG AAA 7:1 against the background; if it does, lower the alpha or switch to `data-grid="none"` on text-heavy pages.
- **Performance:** `position: fixed` + `inset: 0` + `z-index: 0` keeps the grid on a single GPU layer that never re-paints on scroll — cheap. WARNING: the minecraft 7-layer `background-image` stack (`src/index.css:331-342`) is GPU-heavy on low-end devices and can cause jank on integrated GPUs; the terminal preset scanline at `z-index: 40` (`src/index.css:1196`) sits above cards, so it does repaint on scroll — prefer the `body::before` z-0 pattern instead.
- **License:** AGPL-3.0 — reference only, do not vend into BLUSHOP production without compatibility review.

## Triggers

grid background, blueprint grid, dotted grid, scanlines, data-grid attribute, body::before layer, decorative grid, primary-tinted grid, minecraft 7-layer background, retro grid, css grid texture, background texture
