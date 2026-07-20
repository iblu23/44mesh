---
name: genjutsu-cursor-trail
description: Canvas-based cursor particle trail — a Point class with life/maxLife/velocity, hsla color synced to the --primary CSS var, requestAnimationFrame loop, mobile-disabled. The upstream component has NO prefers-reduced-motion guard; this skill documents the required integration. Use when an agent needs a cursor-follow particle effect or canvas cursor trail.
license: AGPL-3.0
---

# genjutsu-cursor-trail

Canvas-based cursor particle trail with per-particle life, drift, and primary-color sync.

## When to Use

- A design calls for a cursor-follow particle trail, sparkle effect, or canvas-based cursor decoration.
- Porting genjutsu's optional `CursorTrail` component (user-toggleable via appearance settings).
- Building any mouse-driven canvas particle system that must stay in sync with a CSS-driven theme color.

## Source

- **Repo:** https://github.com/iamovi/genjutsu
- **License:** AGPL-3.0 (Copyright 2026 Ovi ren)
- **Files:**
  - `src/components/CursorTrail.tsx:1-143` (full component, Point class, RAF loop, cleanup)
  - `src/components/theme-provider.tsx` (`cursorTrail` boolean state + setter)
  - `src/index.css:43` (`--primary: 270 30% 63%` — the synced source)

## Design DNA

Point class (`CursorTrail.tsx:4-42`):
```ts
class Point {
  x: number; y: number; life: number; maxLife: number;
  size: number; color: string; velocityX: number; velocityY: number;

  constructor(x: number, y: number, color: string) {
    this.life = 1;
    this.maxLife = 25;                          // frames before death
    this.size = Math.random() * 5 + 2;
    this.color = color;
    this.velocityX = (Math.random() - 0.5) * 1.5;
    this.velocityY = (Math.random() - 0.5) * 1.5 + 0.5; // slight downward drift
  }
  update() { this.life++; this.x += this.velocityX; this.y += this.velocityY; this.size *= 0.92; }
  draw(ctx) {
    const opacity = Math.max(0, 1 - (this.life / this.maxLife));
    ctx.beginPath();
    ctx.arc(this.x, this.y, this.size, 0, Math.PI * 2);
    ctx.fillStyle = `hsla(${this.color}, ${opacity})`;
    ctx.shadowBlur = 15;
    ctx.shadowColor = `hsla(${this.color}, ${opacity})`;
    ctx.fill();
  }
}
```

Mobile + pointer guard (`CursorTrail.tsx:51-53`):
```ts
const isMobile = window.innerWidth < 768 || window.matchMedia("(pointer: coarse)").matches;
if (!cursorTrail || !canvasRef.current || isMobile) return;
```

CSS-var color sync (`CursorTrail.tsx:87-98`):
```ts
const updateColorFromCSSVar = () => {
  const rawHsl = getComputedStyle(document.documentElement).getPropertyValue('--primary').trim();
  if (rawHsl) {
    // CSS uses space-separated "270 30% 63%", Canvas hsla() prefers commas
    colorRef.current = rawHsl.replace(/\s+/g, ', ');
  }
};
updateColorFromCSSVar();
const colorInterval = setInterval(updateColorFromCSSVar, 100); // 10fps poll — invisible overhead
```

Render loop (`CursorTrail.tsx:103-122`): two particles per mousemove (one on cursor, one jittered ±5px), `clearRect` per frame, filter dead particles, `requestAnimationFrame`. Cleanup cancels RAF, clears the color interval, clears the idle timeout, removes `resize` and `mousemove` listeners.

Canvas is `fixed inset-0 pointer-events-none z-[9999]` — never intercepts clicks.

## Integration Notes

- **Token discipline:** Reads `--primary` at runtime. In BLUSHOP, `--primary` would map to plum-deep `#775262`; convert hex to the HSL triple the canvas expects, or expose a parallel `--primary-hsl` token in `css/tokens.css` and read that. Keep the color source-of-truth in `tokens.css`, never hardcode in JS (BLUSHOP rule #1).
- **Reduced motion:** CRITICAL — the upstream component has NO `prefers-reduced-motion` guard. Particle trails are continuous motion and MUST be disabled under `prefers-reduced-motion: reduce`. Add an early return alongside the mobile guard: `if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;`. The user setting `cursorTrail: false` is the primary gate; the media query is the safety net (BLUSHOP rule #4).
- **A11y:** Canvas is `pointer-events-none` and purely decorative — no keyboard or screen-reader impact. Add `aria-hidden="true"` to the `<canvas>` element and ensure no information is ever conveyed only via the trail.
- **Performance:** Mobile-disabled by default (saves battery + avoids touch-driven particle storms). The 100ms color poll is throttled to 10fps and is cheap (`getPropertyValue` only). The RAF loop runs continuously while enabled — also pause when the document is hidden (`document.visibilitychange`) and when the cursor is idle for >2s. Particles self-clean at `life >= maxLife` so the array never grows unbounded.
- **License:** AGPL-3.0 — reference only, do not vend into BLUSHOP production without compatibility review.

## Triggers

cursor trail, cursor particle, particle trail, canvas cursor, mouse trail, cursor effect, Point class, requestAnimationFrame particles, hsla particles, mouse sparkle, cursor follow, pointer effect, mouse glow trail
