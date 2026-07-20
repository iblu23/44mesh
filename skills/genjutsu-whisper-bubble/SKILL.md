---
name: genjutsu-whisper-bubble
description: Messenger-style floating chat head — framer-motion spring entry (stiffness 380, damping 28), AnimatePresence exit, route-aware suppression, 10s auto-dismiss, aria-label dismiss. Use when an agent needs a floating notification bubble, incoming-message chat head, or non-blocking alert that auto-dismisses. Strip sender PII when porting for non-PII notifications.
license: AGPL-3.0
---

# genjutsu-whisper-bubble

Messenger-style floating chat head: spring entry from bottom-right, route-aware suppression, 10s auto-dismiss.

## When to Use

- A messaging or notification surface needs a floating, non-blocking chat head that appears over any page.
- Porting genjutsu's `FloatingWhisperBubble` pattern (incoming whisper → bubble → tap to open chat).
- Building any auto-dismissing floating alert where spring physics and `AnimatePresence` exit are desired.

## Source

- **Repo:** https://github.com/iamovi/genjutsu
- **License:** AGPL-3.0 (Copyright 2026 Ovi ren)
- **Files:**
  - `src/components/FloatingWhisperBubble.tsx:1-133` (full component, motion config, route guard)
  - `src/hooks/useIncomingWhisper.ts` (`incoming` payload, `dismiss()`, 10s auto-dismiss timeout)
  - `src/components/CursorTrail.tsx` (z-index convention — bubble uses `z-[9999]`)

## Design DNA

Motion config (`FloatingWhisperBubble.tsx:55-63`):
```tsx
<AnimatePresence>
  {!isExiting && (
    <motion.div
      key={`bubble-${incoming.senderId}`}
      initial={{ opacity: 0, y: 60, scale: 0.85 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, y: 30, scale: 0.90 }}
      transition={{ type: "spring", stiffness: 380, damping: 28 }}
      className="fixed bottom-6 right-4 z-[9999] max-w-[310px] w-[calc(100vw-2rem)] sm:w-80"
    >
```

Route-aware suppression (`FloatingWhisperBubble.tsx:31-34`):
```tsx
const isInWhisperInbox =
  /^\/whisper(\/|$)/.test(location.pathname) ||
  /^\/whispers(\/|$)/.test(location.pathname);
if (isInWhisperInbox) return null;
```

Exit choreography (`FloatingWhisperBubble.tsx:36-52`): the open and dismiss handlers set `isExiting = true`, wait 200ms for the exit animation, then call `dismiss()` and navigate. This avoids the navigation yanking the bubble off-screen before `AnimatePresence` can animate it out.

Card composition (`FloatingWhisperBubble.tsx:66-128`): `gum-card` + `bg-card/95 backdrop-blur-md` + `hover:bg-secondary/60 transition-colors duration-150`. Avatar (image or initial fallback), pulse dot, display name, `@username`, italic 2-line preview, "Tap to reply" CTA. Dismiss button has `aria-label="Dismiss"`.

10s auto-dismiss is handled in the `useIncomingWhisper` hook (not in the component) so the timer survives re-renders.

Avatar fallback (`FloatingWhisperBubble.tsx:78-88`): if `senderAvatarUrl` is missing, the bubble renders the first character of `senderDisplayName` uppercased in an 11x11 (w-11 h-11) `gum-border` tile — no broken-image icon, no layout shift.

Z-index contract: bubble sits at `z-[9999]` (same as `CursorTrail`'s canvas), so it overlays every page except modals. The ninja Shadow Walk indicator sits at `z-[9998]` so the bubble wins if both are visible. The vignette overlay is `z-[9990]`, below the bubble — the bubble stays readable in privacy mode.

Card width is responsive: `max-w-[310px] w-[calc(100vw-2rem)] sm:w-80` — full width minus 2rem gutters on mobile, capped at 320px on `sm+`.

## Integration Notes

- **Token discipline:** The bubble reuses `gum-card`, `bg-card`, `bg-secondary`, `text-primary`, `text-muted-foreground` — all already bound to CSS vars. No inline hex. When porting to BLUSHOP, keep the class names but ensure `--card`, `--secondary`, `--primary`, `--muted-foreground` exist in `css/tokens.css` mapped to plum/champagne (BLUSHOP rule #1).
- **Reduced motion:** The spring entry/exit is a one-shot transition (not continuous), so it is allowed under `prefers-reduced-motion`. However, spring physics can still produce vestibular-discomfort overshoot. Gate the spring: `const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches; transition={ reduce ? { duration: 0 } : { type: "spring", stiffness: 380, damping: 28 } }`. The 10s auto-dismiss timer must be unaffected (it is a state change, not motion). The `animate-pulse` on the dot must also be disabled under reduced-motion (BLUSHOP rule #4).
- **A11y:** The dismiss button has `aria-label="Dismiss"` — good. Add `role="alert"` and `aria-live="polite"` to the outer `motion.div` so screen readers announce the incoming message. The whole card is keyboard-clickable via the inner button; consider making the card itself a `<button>` or adding `tabIndex={0}` + `onKeyDown` (Enter/Space → `handleOpen`) so keyboard users can open without tabbing to the CTA. The pulse dot is decorative — add `aria-hidden="true"`.
- **PII stripping when porting:** The upstream bubble shows `senderDisplayName`, `@senderUsername`, `senderAvatarUrl`, and a message `preview` — all PII. When porting to a non-PII context (e.g. system notifications, cart updates in BLUSHOP), strip these fields and replace with a generic icon + system copy. Do not preserve the sender-data shape if the new surface has no sender concept. The 10s auto-dismiss is appropriate for messaging; for cart-update notifications in BLUSHOP, consider a longer TTL (e.g. 6s) or a manual-dismiss-only model since e-commerce notifications carry order-critical info the user should not miss.
- **Performance:** One `motion.div` + one `AnimatePresence` exit. `backdrop-blur-md` (12px) on a 310px-wide card is cheap. The 10s auto-dismiss timer is in the hook, not the component, so it does not reset on parent re-renders. The 200ms exit delay (`setTimeout` in `handleOpen`/`handleDismiss`) means the component lingers in the tree briefly — ensure it does not block scroll-to-top or route-transition logic.
- **Bundle:** `framer-motion` adds ~30KB gzipped. If BLUSHOP is otherwise vanilla (it is — Phase 1 has no deps), importing framer-motion solely for this bubble is unjustified. Prefer a CSS `@keyframes` + `transition` port: define `bubble-enter` / `bubble-exit` keyframes in `css/components.css` and toggle a class. The spring physics become a cubic-bezier approximation (`cubic-bezier(0.34, 1.56, 0.64, 1)` mimics the overshoot). This honors BLUSHOP rule #6 (no deps without a reason).
- **License:** AGPL-3.0 — reference only, do not vend into BLUSHOP production without compatibility review.

## Composability

The bubble composes cleanly with the other genjutsu primitives:
- `gum-card` for the chassis (2px border, offset shadow).
- `.glass` for translucency — swap `bg-card/95 backdrop-blur-md` for `.glass` if the page behind is busy.
- The `data-shadow-walk` blur layer sits below the bubble's `z-[9999]`, so the bubble stays legible in privacy mode.
- Do not stack `.glow-*` on the bubble — a glowing notification is visually noisy and competes with the pulse dot.

Spring → CSS port (vanilla alternative for BLUSHOP):
```css
@keyframes bubble-enter { from { opacity: 0; transform: translateY(60px) scale(0.85); } to { opacity: 1; transform: translateY(0) scale(1); } }
@keyframes bubble-exit  { from { opacity: 1; transform: translateY(0) scale(1); } to { opacity: 0; transform: translateY(30px) scale(0.90); } }
.bubble-enter { animation: bubble-enter 0.4s cubic-bezier(0.34, 1.56, 0.64, 1); }
.bubble-exit  { animation: bubble-exit  0.2s ease-out forwards; }
```

## Triggers

whisper bubble, floating chat head, messenger bubble, framer-motion spring, AnimatePresence exit, floating notification, auto-dismiss notification, route-aware suppression, incoming message bubble, chat head, stiffness 380 damping 28, floating alert, tap-to-reply, message preview bubble, floating toast
