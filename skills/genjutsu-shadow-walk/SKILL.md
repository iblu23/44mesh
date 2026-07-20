---
name: genjutsu-shadow-walk
description: Privacy/shoulder-surf mode toggled by Ctrl+Shift+S — fixed radial vignette overlay, brightness/contrast dim on #root, blur on avatars and usernames. Visual obfuscation ONLY — the DOM still contains all PII. Use when an agent needs a panic-view mode or shoulder-surfing deterrent, never as a security boundary.
license: AGPL-3.0
---

# genjutsu-shadow-walk

Privacy/shoulder-surf obfuscation mode: vignette overlay + UI dim + avatar/username blur, toggled by `Ctrl+Shift+S`.

## When to Use

- A social or messaging surface needs a quick "boss key" / shoulder-surfing deterrent for public spaces.
- Porting genjutsu's `ShadowWalk` privacy UX pattern (ninja indicator + attribute-driven CSS filter layer).
- Building any panic-view mode where the user wants visual obfuscation on a hotkey — with the explicit understanding that this is NOT a security boundary.

## Source

- **Repo:** https://github.com/iamovi/genjutsu
- **License:** AGPL-3.0 (Copyright 2026 Ovi ren)
- **Files:**
  - `src/components/ShadowWalk.tsx:1-32` (key listener, toggle, ninja indicator)
  - `src/index.css:361-395` (vignette, brightness/contrast filter, avatar/username blur rules)
  - `src/components/theme-provider.tsx` (`shadowWalk` boolean state + setter)

## Design DNA

Keyboard shortcut (`ShadowWalk.tsx:8-18`):
```ts
useEffect(() => {
  const handleKeyDown = (e: KeyboardEvent) => {
    if (e.ctrlKey && e.shiftKey && e.key === "S") {
      e.preventDefault();
      setShadowWalk(!shadowWalk);
    }
  };
  window.addEventListener("keydown", handleKeyDown);
  return () => window.removeEventListener("keydown", handleKeyDown);
}, [shadowWalk, setShadowWalk]);
```

CSS layer — toggled by `html[data-shadow-walk="true"]` (`src/index.css:361-395`):
```css
/* Dark vignette overlay */
html[data-shadow-walk="true"] body::after {
  content: "";
  position: fixed; inset: 0;
  z-index: 9990;
  pointer-events: none;
  background: radial-gradient(ellipse at center, transparent 40%, rgba(0,0,0,0.6) 100%);
}

/* Dim the entire UI */
html[data-shadow-walk="true"] #root {
  filter: brightness(0.55) contrast(0.9);
  transition: filter 0.4s ease;
}

/* Blur all avatars */
html[data-shadow-walk="true"] img[alt],
html[data-shadow-walk="true"] [class*="avatar"] img {
  filter: blur(8px) grayscale(0.5) !important;
  transition: filter 0.3s ease;
}

/* Blur usernames and display names */
html[data-shadow-walk="true"] [class*="username"],
html[data-shadow-walk="true"] a[href*="/u/"],
html[data-shadow-walk="true"] [data-shadow-hide] {
  filter: blur(5px) !important;
  transition: filter 0.3s ease;
  user-select: none;
}
```

Indicator (`ShadowWalk.tsx:23-31`): fixed bottom-left ninja chip at `z-[9998]`, `pointer-events-none`, `backdrop-filter: blur(8px)`.

## Integration Notes

- **Token discipline:** The vignette uses a hardcoded `rgba(0,0,0,0.6)` and the blur magnitudes (8px / 5px) are inline. When porting, expose these as tokens: `--shadow-walk-vignette: 0 0% 0% / 0.6; --shadow-walk-blur-avatar: 8px; --shadow-walk-blur-text: 5px;` in `css/tokens.css` (BLUSHOP rule #1). The brightness/contrast (0.55 / 0.9) can stay inline as they are behavior, not brand color.
- **Reduced motion:** The `transition: filter 0.4s ease` on `#root` and `0.3s ease` on avatars/usernames is a one-shot transition (not continuous), so it survives reduced-motion. If the user has `prefers-reduced-motion: reduce`, drop the transition to instant: `@media (prefers-reduced-motion: reduce) { html[data-shadow-walk="true"] #root, html[data-shadow-walk="true"] img, html[data-shadow-walk="true"] [class*="username"] { transition-duration: 0ms; } }` (BLUSHOP rule #4).
- **A11y:** SECURITY WARNING — this is visual obfuscation only. The DOM still contains every avatar URL, every username, and every message body; screen readers, DevTools, view-source, and any assistive tech still read everything. Never present Shadow Walk as "private mode" — call it "shoulder-surf deterrent" in copy. The `Ctrl+Shift+S` shortcut MUST declare `aria-keyshortcuts="Ctrl+Shift+S"` on a documented control (a hidden button or the settings panel entry) so screen-reader users can discover it. The ninja indicator needs `role="status"` and `aria-live="polite"` so the toggle is announced.
- **Performance:** Two `filter` rules + one overlay = cheap. The `!important` on avatar/username blur is intentional so utility classes cannot override the deterrent. The 0.4s transition is GPU-composited. No JS work after toggle (attribute mutation only).
- **License:** AGPL-3.0 — reference only, do not vend into BLUSHOP production without compatibility review. Especially relevant here because privacy-claim code under AGPL has downstream obligations.

## Triggers

shadow walk, privacy mode, shoulder surf, panic view, boss key, Ctrl+Shift+S, vignette overlay, blur avatars, blur usernames, visual obfuscation, deterrent mode, ninja mode, shadow-walk attribute
