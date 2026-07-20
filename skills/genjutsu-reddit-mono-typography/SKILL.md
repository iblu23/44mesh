---
name: genjutsu-reddit-mono-typography
description: Monospace-first typography — Reddit Mono (200-900 variable) imported from Google Fonts, set as both --font-sans and --font-mono on :root, inherited by body and all code/pre/.font-mono. Tailwind config also exposes Space Grotesk sans and JetBrains Mono. Use when an agent needs a monospace-first type system or is porting genjutsu's typographic voice.
license: AGPL-3.0
---

# genjutsu-reddit-mono-typography

Monospace-first typography: Reddit Mono variable (200-900) is both the default sans and the mono face, so the entire UI reads as code.

## When to Use

- A developer-focused or terminal-aesthetic product wants a monospace-first type system.
- Porting genjutsu's typographic voice (Reddit Mono everywhere, Space Grotesk + JetBrains Mono available).
- Building a type scale where body, headings, and code share one face for visual coherence.

## Source

- **Repo:** https://github.com/iamovi/genjutsu
- **License:** AGPL-3.0 (Copyright 2026 Ovi ren)
- **Files:**
  - `src/index.css:1` (`@import url('https://fonts.googleapis.com/css2?family=Reddit+Mono:wght@200..900&display=swap')`)
  - `src/index.css:69-70` (`--font-sans: 'Reddit Mono', monospace; --font-mono: 'Reddit Mono', monospace;`)
  - `src/index.css:289-294` (`body { font-family: var(--font-sans); }`)
  - `tailwind.config.ts:21-24` (`fontFamily.sans = ['Space Grotesk', system-ui, sans-serif]`, `fontFamily.mono = ['JetBrains Mono', monospace]`)

## Design DNA

Font import (`src/index.css:1`):
```css
@import url('https://fonts.googleapis.com/css2?family=Reddit+Mono:wght@200..900&display=swap');
```

Token assignment (`src/index.css:69-70`):
```css
--font-sans: 'Reddit Mono', monospace;
--font-mono: 'Reddit Mono', monospace;
```

Body inheritance (`src/index.css:289-294`):
```css
body {
  background-color: hsl(var(--background));
  color: hsl(var(--foreground));
  font-family: var(--font-sans);
  position: relative;
}
```

Tailwind config (`tailwind.config.ts:21-24`):
```ts
fontFamily: {
  sans: ["'Space Grotesk'", "system-ui", "sans-serif"],
  mono: ["'JetBrains Mono'", "monospace"],
},
```

NOTE the intentional mismatch: the CSS-var tokens (`--font-sans`, `--font-mono`) both point to Reddit Mono and the `body` uses `var(--font-sans)`, so the whole UI renders in Reddit Mono. The Tailwind `fontFamily` config exposes Space Grotesk and JetBrains Mono as utility-class options (`.font-sans` → Space Grotesk, `.font-mono` → JetBrains Mono) for opt-in divergence. The terminal preset forces `font-family: monospace !important` on buttons/inputs (`src/index.css:1224,1246`).

Weight usage map (Reddit Mono variable 200-900):
- 200-300 — large display headlines (light, airy)
- 400 — body text, default
- 500-600 — semibold labels, nav, button text
- 700-800 — bold headings, `.gum-btn` (which sets `font-semibold` → 600)
- 900 — rare, for logo/wordmark only

Because both `--font-sans` and `--font-mono` resolve to Reddit Mono, code blocks and prose share the same metrics — no font-swap reflow between body and `<code>`. The trade-off is that inline code loses its visual distinction; the `.prose-readme` rule compensates by giving `<code>` a `bg-muted` chip with padding (`src/index.css:656`).

Fallback chain: `'Reddit Mono', monospace` — if the webfont fails, the OS monospace kicks in. The Tailwind `fontFamily.sans` chain is `'Space Grotesk', system-ui, sans-serif` — diverges from the CSS-var default, which is intentional: `.font-sans` is an explicit opt-out of the mono-first voice.

## Integration Notes

- **Token discipline:** The font-family tokens (`--font-sans`, `--font-mono`) are the source of truth — the Tailwind config is the utility-class layer. When porting to BLUSHOP, add `--font-sans`, `--font-mono`, `--font-display` to `css/tokens.css` and document the type stack in `DESIGN.md` (BLUSHOP rule #1 extends to type tokens, not just color). BLUSHOP's existing brand voice may prefer a sans-first stack — do not assume Reddit Mono fits; the plum/champagne premium apparel voice likely wants a serif or grotesk for body.
- **Reduced motion:** Static typography — no motion to gate. The `terminal-flicker` animation on terminal-preset buttons (`src/index.css:1227`) is the only motion tied to type, and it is gated separately under the `genjutsu-theme-presets` skill (BLUSHOP rule #4).
- **A11y:** Reddit Mono is a high-legibility monospace with a 200-900 weight range; body weight 400 on `--background` should hit WCAG AAA 7:1 — verify the actual weight you ship. Render-blocking `@import` for Google Fonts delays LCP; add `<link rel="preconnect" href="https://fonts.googleapis.com">` and `<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>` in `<head>`, and consider `font-display: swap` (the `&display=swap` query param is already set). Provide a robust `monospace` / `system-ui` fallback so the layout does not shift before the webfont loads.
- **Performance:** A single variable font (200-900) is one network request covering every weight — better than requesting 9 static files. The `@import` is render-blocking; for production, self-host the woff2 and load via `<link rel="preload" as="font" type="font/woff2" crossorigin>`. The Tailwind `fontFamily` entries for Space Grotesk and JetBrains Mono are only fetched if a `.font-sans` / `.font-mono` utility actually appears in rendered HTML — tree-shaken per class.
- **License:** AGPL-3.0 (genjutsu code) — Reddit Mono itself is licensed under the SIL Open Font License 1.1; verify OFL terms when porting the font. Reference only, do not vend into BLUSHOP production without compatibility review.

## Triggers

Reddit Mono, monospace-first, monospace typography, developer typography, terminal font, --font-sans, --font-mono, Space Grotesk, JetBrains Mono, variable font, code font, typographic voice, font token
