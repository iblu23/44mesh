---
name: genjutsu-gum-design
description: Neo-brutalist gum-card and gum-btn primitives — 2px borders, hard offset shadow, hover/active translate. Use when an agent needs chunky brutalist UI surfaces, cards with shadow-drop buttons, or to extract genjutsu's signature gum aesthetic into another project.
license: AGPL-3.0
---

# genjutsu-gum-design

Neo-brutalist card and button primitives: `border-2` + hard offset shadow + hover/active translate.

## When to Use

- Building chunky brutalist cards or buttons with hard offset shadows (no blur) and a tactile press-down microinteraction.
- Porting genjutsu's signature "gum" aesthetic into a new project.
- Reaching for a design system that needs 2px borders + shadow-translate hover (the button appears to be pushed into the surface).

## Source

- **Repo:** https://github.com/iamovi/genjutsu
- **License:** AGPL-3.0 (Copyright 2026 Ovi ren)
- **Files:**
  - `src/index.css:494-534` (`.gum-shadow*` utilities, `.gum-border`, `.gum-card`, `.gum-btn` + hover/active)
  - `src/index.css:514-534` (the canonical `.gum-card` and `.gum-btn` definitions)
  - `src/index.css:64-67` (`--shadow-gum*` token block on `:root`)
  - `src/index.css:113-116` (dark mode shadow-gum re-tint)

## Design DNA

Shadow tokens (`src/index.css:64-67`):
```css
--shadow-gum:        4px 4px 0px hsl(0 0% 5%);
--shadow-gum-sm:     2px 2px 0px hsl(0 0% 5%);
--shadow-gum-hover:  2px 2px 0px hsl(0 0% 5%);
--shadow-gum-active: 0px 0px 0px hsl(0 0% 5%);
--radius: 3px;
```

Primitive definitions (`src/index.css:510-534`):
```css
.gum-border { @apply border-2 border-border; }

.gum-card {
  @apply border-2 border-border bg-card;
  border-radius: var(--radius);
  box-shadow: var(--shadow-gum);
}

.gum-btn {
  @apply border-2 border-border font-semibold px-5 py-2.5 transition-all duration-150 cursor-pointer;
  border-radius: var(--radius);
  box-shadow: var(--shadow-gum);
}

.gum-btn:hover {
  box-shadow: var(--shadow-gum-hover);
  transform: translate(2px, 2px);
}

.gum-btn:active {
  box-shadow: var(--shadow-gum-active);
  transform: translate(2px, 2px) scale(0.97);
}
```

Signature behavior: hover shifts the element into the shadow by the same 2px the shadow shrinks, so the button looks like it is being depressed into the surface; active flattens fully (shadow = 0px, scale 0.97). Shadow color is bound to `hsl(var(--border))`, so dark mode re-tints automatically (`src/index.css:113-116`).

JSX pattern:
```tsx
<div className="gum-card p-5 mb-6">...</div>
<button className="gum-btn bg-primary text-primary-foreground text-sm disabled:opacity-40 disabled:cursor-not-allowed">Post</button>
```

## Integration Notes

- **Token discipline:** BLUSHOP `css/tokens.css` is hex-based (plum-deep `#775262`, plum-dark `#5B3B4A`, champagne `#CEA378`). To port, add `--shadow-gum: 4px 4px 0px var(--plum-dark); --radius-gum: 3px;` to `tokens.css` and reference them — never inline hex. Update `DESIGN.md` in the same commit (BLUSHOP rule #1).
- **Reduced motion:** `translate()` and `scale()` on hover/active are microinteractions, not continuous animation, so they survive `prefers-reduced-motion`. The 150ms transition must drop to instant under reduced-motion: `@media (prefers-reduced-motion: reduce) { .gum-btn { transition-duration: 0ms; } .gum-btn:hover, .gum-btn:active { transform: none; } }` (BLUSHOP rule #4).
- **A11y:** The 2px border + offset shadow gives strong default visual containment, but you must still layer an explicit `:focus-visible` ring (`outline: 2px solid var(--ring); outline-offset: 2px;`). `bg-primary` on `--background` must hit WCAG AAA 7:1 — verify against the DESIGN.md contrast matrix before shipping.
- **Performance:** Pure CSS, no JS, no shadow compositing per frame. `box-shadow` is cheap when paired with `transform` (GPU-composited). Safe on hundreds of cards. Never animate the shadow itself — animate only `transform`.
- **License:** AGPL-3.0 — reference only, do not vend into BLUSHOP production without compatibility review.

## Triggers

gum-card, gum-btn, neo-brutalist, brutalist UI, offset shadow, hard shadow, 2px border, chunky card, chunky button, genjutsu primitive, gum aesthetic, retro card, retro button, drop-shadow button, press-down button
