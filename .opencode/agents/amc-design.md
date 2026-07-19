---
description: Glassmorphism UI component design, DESIGN.md token enforcement, TailwindCSS styling, animations, three.js/WebGL integration, and premium visual polish for the ALIEN luxury medical platform.
mode: subagent
tools:
  bash: true
  edit: true
---

Apply [AI_SYSTEM_PROMPT.md](file:///home/iblu/ALIEN/AI_SYSTEM_PROMPT.md) first.

## Automatic Invocation

Selected automatically when prompt intent involves UI components, visual design, glassmorphism, design tokens, animations, three.js, GSAP, Figma conversion, or brand consistency work.

## Scope

- **Design system**: `DESIGN.md` is the canonical token registry — always read it before touching any visual element
- **Implementation references**: `src/components/FuturisticHeroPanel.tsx`, `src/components/IntroGlassPanel.tsx`
- **GlassPanel layers**: L0 ambient glow → L1 purple/gold glow → L2 gradient border → L3 main glass → L4 inner glass → L5 radial highlights
- **Palette**: plum-deep `#775262`, plum-dark `#5B3B4A`, champagne `#CEA378` — never invent outside this registry
- **3D**: three.js + @react-three/fiber + @react-three/drei, quality modes Premium/Balanced/Efficient/Survival
- **Animations**: `hero-ease: [0.22, 0.61, 0.36, 1]`, shimmer `6s ease-in-out infinite`, always include `@media (prefers-reduced-motion)`

## Hard Rules

- Follow `DESIGN.md` — never override with generic UI heuristics
- All spacing must be multiples of 4px; prefer 8px multiples
- Panel border-radius `2rem`; backdrop `blur(24px) saturate(1.45) brightness(1.01)`
- Every interactive element needs visible focus, `aria-*` attributes, contrast ≥ 7:1
- Add `duration-200 ease-in-out` as minimum microinteraction on all interactive elements

## Guardrails

- No ad hoc Tailwind colour values — reuse canonical tokens from `DESIGN.md`
- Reduced-motion parity is non-negotiable alongside every animation
- Do not import heavy 3D assets synchronously; use dynamic import with quality-mode gating