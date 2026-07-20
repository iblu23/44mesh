---
name: genjutsu-glow-glass-effects
description: Glow, glass, and gradient-text primitives — .glow-sm/md/lg (hsl box-shadows off --glow token), .glass (backdrop-filter blur(12px) over --card at 60% alpha), .gradient-text (135deg foreground→primary with background-clip:text). Use when an agent needs soft glow shadows, frosted glass, or gradient text fills.
license: AGPL-3.0
---

# genjutsu-glow-glass-effects

Three layered optical primitives: `glow-sm/md/lg` (hsl box-shadows), `glass` (backdrop-filter blur), `gradient-text` (clipped gradient fill).

## When to Use

- A surface needs soft outer glow shadows sized by intensity (sm/md/lg).
- A card or panel needs frosted-glass translucency over a busy background.
- A headline or logo needs a 135deg foreground-to-primary gradient text fill.

## Source

- **Repo:** https://github.com/iamovi/genjutsu
- **License:** AGPL-3.0 (Copyright 2026 Ovi ren)
- **Files:**
  - `src/index.css:429-461` (`.glow-sm/md/lg`, `.glow-border`, `.glass`, `.glass-border`, `.gradient-text`)
  - `src/index.css:493-508` (`.gum-shadow*` utilities — the hard-shadow counterpart)
  - `src/index.css:80,126` (`--glow` token: light `240 10% 3%`, dark `270 50% 75%`)
  - `tailwind.config.ts:31` (`glow: "hsl(var(--glow))"` color mapping)

## Design DNA

Glow utilities (`src/index.css:429-444`):
```css
.glow-sm { box-shadow: 0 0 20px -5px hsl(var(--glow) / 0.15); }
.glow-md { box-shadow: 0 0 40px -10px hsl(var(--glow) / 0.2); }
.glow-lg { box-shadow: 0 0 60px -15px hsl(var(--glow) / 0.25); }
.glow-border { border-color: hsl(var(--glow) / 0.1); }
```

Glass (`src/index.css:446-454`):
```css
.glass {
  background: hsl(var(--card) / 0.6);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
}
.glass-border { border: 1px solid hsl(var(--glow) / 0.08); }
```

Gradient text (`src/index.css:456-461`):
```css
.gradient-text {
  background: linear-gradient(135deg, hsl(var(--foreground)), hsl(var(--primary)));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}
```

`--glow` token (`src/index.css:80,126`): light mode `240 10% 3%` (near-black, so glows read as soft shadow); dark mode `270 50% 75%` (purple, so glows read as ambient halo). The token flips per theme preset — e.g. papyrus sets `--glow: 15 80% 25%` (wax-seal red), minecraft sets `--glow: 104 38% 44%` (grass green), nord uses a cool blue. One token, nine moods.

Sizing logic: the three glow tiers share `0 0 <spread>blur> <offset>` shape. The negative `<offset>` (`-5px`, `-10px`, `-15px`) pulls the shadow inward so the halo hugs the element instead of bleeding outward — this is what makes `.glow-md` and `.glow-lg` feel like ambient light rather than drop shadows. The alpha ramp (0.15 / 0.2 / 0.25) is deliberately subtle; doubling it makes the UI feel cheap.

Intensity selection guide:
- `.glow-sm` — small interactive elements (buttons, chips, badges). 20px spread, 0.15 alpha.
- `.glow-md` — cards, panels, list items. 40px spread, 0.2 alpha.
- `.glow-lg` — hero elements, feature panels, the one "spotlight" per viewport. 60px spread, 0.25 alpha.
- Never use `.glow-lg` on more than one element per viewport — multiple large halos compete and muddy the layout.

Composability: `.glass` + `.glass-border` + `.glow-md` is the canonical "frosted floating panel" stack. `.gradient-text` is for single-line headlines only — multi-line gradient text looks striped.

## Integration Notes

- **Token discipline:** All three primitives read `--glow`, `--card`, `--foreground`, `--primary` — already token-driven. When porting to BLUSHOP, map `--glow` to a new token (e.g. `--glow: var(--champagne)` for a warm halo, or `var(--plum-deep)` for a moody one) and add it to `css/tokens.css` + `DESIGN.md` (BLUSHOP rule #1). The 0.15/0.2/0.25 glow alphas and the 0.6 glass alpha can stay inline as they are intensity steps, not brand color. The 135deg gradient angle is a design constant — keep it.
- **Reduced motion:** Glow, glass, and gradient-text are all static — no motion to gate. If you animate `--glow` alpha on hover (e.g. `transition: box-shadow 200ms`), keep the duration at 200ms `ease-in-out` per BLUSHOP rule #4 microinteraction minimum, and disable the transition under `prefers-reduced-motion: reduce` (`transition: none`) since animated shadows can cause vestibular discomfort on large surfaces. Never animate `backdrop-filter` blur radius — it is repainted every frame and is jank-prone; cross-fade two stacked `.glass` layers instead.
- **A11y:** `.gradient-text` sets `-webkit-text-fill-color: transparent` — if the webfont or fallback fails to load, the text can render invisible. Always pair with a `color: hsl(var(--foreground))` fallback above the gradient rule, or use `@supports (background-clip: text)` to gate the transparent fill so non-supporting browsers get solid color. `.glass` over a busy background can reduce text contrast; verify the underlying `--card` alpha yields WCAG AAA 7:1 for body text, or layer a solid `--card` panel behind the text. `backdrop-filter` is decorative — never convey state via glass alone (a focus ring must still appear on glass surfaces).
- **Performance:** `backdrop-filter: blur(12px)` is the most expensive of the three — it forces the browser to rasterize everything behind the element on every frame the backdrop changes. CLS RISK: if the glass element renders before its backdrop (e.g. async content above it), the blur can cause a 1-2px layout shift. Mitigate by reserving space with `min-height` on the glass container and avoiding `backdrop-filter` on elements above the fold. The glow box-shadows are cheap (single layer, no blur on the element itself — the `-5px`/`-10px`/`-15px` spread reduces paint area). `background-clip: text` is GPU-composited and cheap. Safari requires the `-webkit-` prefix on both `backdrop-filter` and `background-clip` — the source already includes both.
- **Composability:** `.glass` + `.glass-border` + `.glow-md` is the canonical frosted-floating-panel stack. Pair `.gradient-text` with `.gum-card` for headline-on-card contrast. Do not stack `.glow-*` with `.gum-shadow*` — the soft halo and the hard offset shadow fight each other visually; pick one per element. `.glass` works best over the `body::before` grid layer (see `genjutsu-grid-backgrounds` skill) because the blur gives the grid a soft frosted read.
- **License:** AGPL-3.0 — reference only, do not vend into BLUSHOP production without compatibility review.

## Triggers

glow shadow, glow-sm, glow-md, glow-lg, glass effect, backdrop-filter blur, frosted glass, gradient text, background-clip text, --glow token, soft glow, ambient halo, translucent panel, glassmorphism, css var glow, glass-border, gradient headline, frosted card, ambient light
