# FREE TEKNO IS NOT A CRIME — Design Source Of Truth

This document is the canonical design reference for AI-generated UI work in this repository.

It translates the FREE TEKNO IS NOT A CRIME underground rave soundsystem collective identity into a semantic design language for consistent use across all screens and components.

**Primary design: Underground Rave Cyber Ritual (Section 1)**
**Legacy design: Luminous Clinical Luxury (Section 14)**

---

## 1. Underground Wave Glitch — PRIMARY Design System

Creative direction: **Cyber Ritual / Digital Shamanism**

The interface should feel like a clandestine warehouse rave — raw, immersive, and hypnotic:

- **Void-black canvas** with neon accents as light sources
- **Glitch text effects** (RGB split, flicker, noise overlay)
- **Canvas-based sound wave** backgrounds that breathe and pulse
- **Cyber-border** gradient reveals on interactive elements
- **Angular/square buttons** — no border-radius, raw industrial feel
- **Orbitron + Space Grotesk + Space Mono** typography stack

Avoid polished clinical surfaces, warm beige tones, and restrained luxury cues.

```json
{
    "VOID_BRAND_COLOURS": {
        "void": "#0A0A0A",
        "cyber-violet": "#9D00FF",
        "toxic-green": "#00FF41",
        "electric-blue": "#00D9FF",
        "hot-pink": "#FF0080",
        "yellow-neon": "#FFFF00",
        "cyan-neon": "#00FFFF",
        "deep-violet": "#4A0080",
        "orange-neon": "#FF6600",
        "glitch-cyan": "#FF00DE",
        "glitch-magenta": "#00FFF9",
        "text-primary": "#F2F2F2",
        "text-secondary": "rgba(242,242,242,0.75)",
        "text-muted": "rgba(242,242,242,0.45)",
        "surface-glass": "rgba(0,0,0,0.6)",
        "surface-glass-hover": "rgba(0,0,0,0.8)",
        "border-cyber": "rgba(255,255,255,0.1)",
        "border-cyber-hover": "rgba(157,0,255,0.6)",
        "glow-violet": "rgba(157,0,255,0.3)",
        "glow-green": "rgba(0,255,65,0.3)",
        "glow-blue": "rgba(0,217,255,0.3)",
        "noise-opacity": "0.03",
        "wave-opacity": "0.6"
    },
    "TYPOGRAPHY": {
        "display": {
            "font-family": "'Orbitron', sans-serif",
            "font-weight": "900",
            "tracking": "tighter"
        },
        "headline": {
            "font-family": "'Orbitron', sans-serif",
            "font-weight": "700",
            "tracking": "tighter"
        },
        "body": {
            "font-family": "'Space Grotesk', sans-serif",
            "font-weight": "400",
            "tracking": "normal"
        },
        "mono": {
            "font-family": "'Space Mono', monospace",
            "font-weight": "400",
            "tracking": "widest"
        }
    }
}
```

Color behavior:
- Background: Void black with subtle gradient overlays, never flat
- Neon accents on pure black for maximum contrast and CRT glow
- Gradients sweep across cyber-violet → toxic-green → electric-blue
- Radial color blooms (`blur-3xl`) float behind content at 5-30% opacity, slow-pulsing
- Accent colors are never backgrounds — they are light sources, borders, and text highlights
                "lg": "text-8xl"
            },
            "line-height": "1.24",
            "letter-spacing": "tight",
            "color": "rgb(119, 82, 98)"
        },
        "headline-line2": {
            "font-family": "var(--font-heading, serif)",
            "font-weight": "light",
            "sizes": {
                "default": "text-4xl",
                "sm": "text-5xl",
                "md": "text-6xl"
            },
            "letter-spacing": "wide",
            "color": "rgba(46,25,43,0.52)"
        },
        "wordmark": {
            "font-family": "var(--font-body, sans-serif)",
            "font-weight": "medium",
            "size": "text-xs",
            "letter-spacing": "0.22em",
            "text-transform": "uppercase",
            "color": "rgba(46,25,43,0.82)"
        },
        "description": {
            "font-family": "var(--font-body, sans-serif)",
            "font-weight": "medium",
            "sizes": {
                "default": "text-base",
                "sm": "text-lg",
                "md": "text-xl"
            },
            "line-height": "relaxed",
            "letter-spacing": "wide",
            "color": "rgba(46,25,43,0.96)"
        },
        "cta": {
            "font-family": "var(--font-body, sans-serif)",
            "font-weight": "medium",
            "size": "text-sm",
            "letter-spacing": "0.14em",
            "text-transform": "uppercase"
        }
    },
    "GRADIENT_DEFINITIONS": {
        "decorative-line": "linear-gradient(90deg, transparent 0%, rgba(174,145,157,0.5) 12%, rgba(174,145,159,0.5) 24%, rgba(151,124,137,0.5) 36%, rgba(143,116,129,0.5) 48%, rgba(134,104,119,0.5) 60%, rgba(119,82,98,0.5) 72%, rgba(91,59,74,0.5) 84%, rgba(63,33,46,0.5) 92%, transparent 100%)",
        "border-stroke": "linear-gradient(148deg, rgba(91,59,74,0.75) 0%, rgba(119,82,98,0.75) 18%, rgba(151,124,137,0.75) 38%, rgba(174,145,157,0.75) 50%, rgba(151,124,137,0.75) 62%, rgba(134,104,119,0.75) 82%, rgba(63,33,46,0.75) 100%)",
        "panel-background": "linear-gradient(160deg, rgba(255,253,250,0.76) 0%, rgba(252,248,242,0.72) 45%, rgba(250,245,238,0.68) 100%)",
        "panel-background-fallback": "linear-gradient(160deg, rgba(255,253,250,0.94) 0%, rgba(252,248,242,0.92) 45%, rgba(250,245,238,0.90) 100%)",
        "glass-shimmer": "linear-gradient(120deg, transparent 20%, rgba(206,163,120,0.4) 36%, rgba(255,253,250,0.6) 42%, rgba(206,163,120,0.4) 48%, transparent 64%)",
        "hero-background-top": "radial-gradient(ellipse at top right, rgba(243,232,255,0.40) 0%, transparent 70%)",
        "hero-background-bottom": "radial-gradient(ellipse at bottom left, rgba(255,248,235,0.50) 0%, transparent 70%)",
        "hero-vignette": "linear-gradient(to bottom, rgba(255,255,255,0.42) 0%, transparent 50%, rgba(255,255,255,0.48) 100%)",
        "hero-mask": "linear-gradient(to bottom, black 85%, transparent 100%)",
        "page-intro-mask": "linear-gradient(to bottom, black 70%, transparent 100%)"
    },
    "ANIMATION_TOKENS": {
        "hero-ease": [0.22, 0.61, 0.36, 1],
        "glass-shimmer-duration": "6s ease-in-out infinite",
        "glass-shimmer-bg-size": "200% 100%",
        "glass-shimmer-opacity": "0.035",
        "panel-mount": "700ms cubic-bezier(.22,.61,.36,1)",
        "reveal-stagger": "0.08",
        "reveal-stagger-tablet": "0.1",
        "reveal-duration-scale-tablet": "0.8"
    },
    "LAYOUT_TOKENS": {
        "panel-border-radius": "2rem",
        "panel-border": "1px solid rgba(206,163,120,0.18)",
        "panel-padding-x": {
            "default": "px-6",
            "sm": "sm:px-10"
        },
        "panel-padding-y": {
            "default": "py-12",
            "sm": "sm:py-16",
            "md": "md:py-20"
        },
        "logo-size": {
            "default": "w-16 h-16",
            "sm": "sm:w-20 sm:h-20"
        },
        "logo-border-radius": "rounded-2xl",
        "cta-padding": "px-9 py-3.5",
        "cta-border-radius": "rounded-full",
        "decorative-line-width": "w-8",
        "decorative-line-width-diamond": "w-10",
        "diamond-size": "w-1 h-1",
        "diamond-rotation": "rotate-45",
        "page-intro-height": "70vh",
        "hero-mask-height": "100%",
        "panel-backdrop-filter": "blur(24px) saturate(1.45) brightness(1.01)",
        "section-backdrop-filter": "blur(32px) saturate(1.6) brightness(1.02)"
    },
    "REFERENCE_COMPONENTS": [
        "src/components/FuturisticHeroPanel.tsx",
        "src/components/IntroGlassPanel.tsx"
    ],
    "RUNTIME_COMPONENT_ALIASES": {
        "FuturisticHeroHeader": "src/components/FuturisticHeroPanel.tsx",
        "IntroPagePanel": "src/components/IntroGlassPanel.tsx"
    }
}
```

<!-- ALIEN_TOKEN_REGISTRY_END -->

## 1. Visual Theme

Creative direction: **Luminous Clinical Luxury**

This interface should feel like a private aesthetic clinic that prefers restraint over spectacle.
It is airy, polished, and quietly expensive rather than flashy.
The experience should read as:

- **Airy**: generous negative space, open composition, light-filled surfaces
- **Refined**: subtle transitions, soft glass layers, almost invisible ornamentation
- **Clinical but warm**: never cold, never harsh, never aggressive
- **Editorial**: strong hierarchy, calm pacing, measured emphasis
- **Trustworthy**: premium medical clarity, not startup novelty

Avoid generic SaaS styling, dense dashboards, loud gradients, heavy shadows, and over-animated surfaces.

## 2. Color Palette

Use evocative color names consistently. Do not reduce the palette to generic words like "gold" or "purple" when documenting or prompting AI.

| Semantic Name        | Token                  | Hex       | Functional Role                                                                |
| -------------------- | ---------------------- | --------- | ------------------------------------------------------------------------------ |
| Champagne Veil       | `--beige-richest-hex`  | `#cea378` | Signature accent, premium highlights, elevated call-to-action emphasis         |
| Cashmere Mist        | `--beige-cashmere-hex` | `#e4dde2` | Main light background wash, soft section surfaces, calm canvas color           |
| Iris Haze            | `--beige-iris-hex`     | `#eae4ec` | Secondary background layer, subtle contrast zones, gentle tonal separation     |
| Soft Plum Ink        | `--dark-plum`          | `#2e192b` | Primary text, premium contrast, grounding dark elements                        |
| Violet Glass Edge    | `--glass-violet`       | `#8b5cf6` | Transparent glass border accent, plum-violet edge lighting, refined separation |
| Ivory Light          | `UNMAPPED`             | `#ffffff` | Highlight source, glass gradient apex, luminous white overlay                  |
| Warm Porcelain       | `UNMAPPED`             | `#f5ede4` | Stitch neutral override, editorial hero wash, premium beige substrate          |
| Near-Black Precision | `UNMAPPED`             | `#0d0d0d` | High-contrast headline and hero emphasis in Stitch-generated hero work         |

### Color Behavior

- Backgrounds should feel layered, not flat.
- Contrast should come from tonal shifts and material depth, not loud chroma jumps.
- Accent color is for authority and select emphasis, not saturation-heavy decoration.
- Violet is primarily a glass-edge and luminescence color, not a dominant fill.
- Black or near-black headline text may be used in hero contexts when the Stitch source requires maximum editorial contrast.

### Functional Mapping

- **Primary actions**: Champagne Veil, Soft Plum Ink text, or dark text on luminous surfaces depending on context
- **Base text**: Soft Plum Ink
- **Supporting surfaces**: Cashmere Mist and Iris Haze
- **Glass borders and light refraction**: Violet Glass Edge at low opacity
- **Hero atmosphere**: Ivory Light to Warm Porcelain vertical gradients

## 3. Geometry And Shape

The system favors soft architecture over sharp geometry.

- **Primary buttons**: pill-shaped or near-pill, fully rounded, calm rather than playful
- **Panels and cards**: generously rounded, "soft architectural corners" rather than tight app-card radii
- **Glass containers**: rounded enough to feel sculpted, never boxy
- **Small controls**: rounded but still disciplined; avoid toy-like bubbles

Use these descriptions in prompts and reviews:

- "Pill-shaped" for CTAs and key chips
- "Subtly sculpted corners" for content cards
- "Soft gallery-frame rounding" for premium panels

Do not introduce sharp-cornered utility UI unless a strict data-table context truly requires it.

## 4. Depth And Elevation

Depth must feel atmospheric, not stacked like consumer cards.

Preferred depth language:

- **Whisper-soft diffused shadows**
- **Ambient lift**
- **Frosted layering**
- **Glass edge glow**
- **Editorial depth without heaviness**

### Rules

- Avoid heavy black shadows.
- Prefer blur, transparency, tonal layering, and faint inner highlights.
- Borders should often be translucent rather than opaque.
- Section separation should come from material and tone shifts, not obvious divider lines.

### ALIEN GlassPanel Model

All six glass layers must remain conceptually intact:

1. Ambient glow behind the panel
2. Violet-gold luminescence halo
3. Purple glass border frame
4. Main frosted glass body
5. Inner glass gradient
6. Radial highlight bloom

If a generated design collapses these into a single flat translucent rectangle, it is off-system.

## 5. Typography

Primary font direction from both repo and Stitch source: **Inter-driven editorial sans**.

Typography should feel:

- clean
- poised
- deliberate
- medically credible
- high-end but not ornamental

### Typographic Behavior

- Headlines should be crisp, composed, and slightly condensed in feeling through controlled spacing
- Body text should remain calm and readable with generous spacing
- Navigation and supporting labels can use wider tracking for luxury pacing
- Headline contrast is allowed to be stronger than body contrast in hero contexts

### Practical Guidance

- Headings: semibold, editorial, dark plum or near-black
- Body: regular, calm, softly contrasted
- Labels and nav: controlled uppercase or wide-tracked labeling where appropriate
- Avoid decorative serif insertion unless explicitly grounded in a new approved design system

## 6. Layout And Spacing

Spacing should signal luxury through restraint.

Layout language:

- **Generous breathing room**
- **Editorial spacing rhythm**
- **Wide gutters**
- **Measured vertical cadence**
- **Minimal but intentional alignment**

### Composition Rules

- Prefer open layouts over dense blocks
- Use vertical stacking with consistent spacing logic
- Let one strong focal area dominate each screen section
- Keep section transitions soft and tonal
- Avoid crowded control clusters

### Grid Behavior

- Desktop layouts should feel wide and composed, not cramped into narrow containers
- Content blocks should align cleanly but not feel mechanically repetitive
- Hero sections may use asymmetrical balance if the composition remains calm and premium

## 7. Components

### Buttons

Buttons should feel like refined objects, not default UI controls.

- Pill-shaped silhouette
- Soft glass or lightly bordered body
- Dark text or high-legibility text treatment
- No aggressive glossy effects
- Hover states should increase refinement, not drama

Use terms like:

- "soft glass CTA"
- "champagne-accent primary action"
- "plum-edged secondary pill"

### Cards And Panels

- Cards should feel like gallery plaques behind frosted glass
- No hard divider lines inside cards unless unavoidable
- Use tonal layering for hierarchy
- Premium cards should read as calm containers, not widgets

### Headers

- Transparent by default
- Little to no visible chrome
- Scroll state should remain restrained and nearly invisible
- Navigation should feel light, premium, and non-blocking

### Forms

- Inputs should feel soft, minimal, and medically trustworthy
- Focus states should use subtle glow or refined contrast shifts
- Avoid thick borders and overfilled fields

## 8. Motion

Motion is supportive, not performative.

- Use slow, soft, editorial reveal patterns
- Favor fade, lift, and subtle parallax over elastic motion
- Hover transitions should suggest polish, not novelty
- Reduced motion support is mandatory; remove motion rather than merely slowing it

## 9. Do And Do Not

### Do

- Use consistent evocative naming for colors and surfaces
- Explain the functional role of each visual choice when documenting it
- Reuse the same terminology in prompts, docs, and reviews
- Map generated UI back to existing ALIEN tokens whenever possible
- Preserve the GlassPanel depth model and transparent header logic

### Do Not

- Say only "use blue" or "use purple"
- Invent unrelated visual directions
- Introduce generic dashboard cards, thick borders, or template-level shadows
- Flatten glass panels into plain translucent boxes
- Add loud saturation or novelty gradients that overpower the calm palette

## 10. AI Implementation Rules

When generating or editing UI, Claude Code and other agents should:

1. Treat this file as the design source of truth
2. Treat the Canonical Token Registry in this file as the authoritative machine-readable token library
3. Use `src/components/FuturisticHeroPanel.tsx` and `src/components/IntroGlassPanel.tsx` as implementation references, not as competing token authorities
4. Map legacy names `FuturisticHeroHeader` and `IntroPagePanel` through the registry aliases in this file
5. Prefer semantic descriptors first, token names second, raw hex last
6. Use existing ALIEN token mappings where available
7. Keep terminology stable across prompts, generated outputs, and validator rules
8. Default to premium medical restraint over visual experimentation

## 11. Stitch Conversion Notes

When converting Stitch output into repo code:

- download both HTML and screenshots for accurate reference
- map Stitch HTML to the repo's actual component library rather than copying structure blindly
- preserve semantic intent even if implementation primitives differ
- use repo components and theme tokens as the final source of implementation truth

If a new Stitch project supersedes `ALIEN Hero Enhancement`, update this file rather than allowing multiple conflicting design descriptions to accumulate.

## 12. Procedures Designer Modal Reference

The Procedures Manager runtime designer modal must follow these implementation references:

- Component: `src/components/admin/ProcedureDesignerModal.tsx`
- Token file: `src/components/admin/procedureDesignerTokens.ts`

Required behavior and visual constraints:

- Preserve 8px rhythm in panel spacing and field grouping
- Use layered warm-glass shell with high-contrast text and visible focus indicators
- Keep transition timing in the `duration-200 ease-in-out` family for inputs and controls
- Maintain keyboard-first behavior: focus trap, Escape close, and deterministic heading focus on open
- Keep preview panel typography calm and editorial (no dense dashboard treatment)

---

## 13. Music Underground Wave Glitch — ALIENPROJECT Aesthetic (Canonical)

This section documents the **Underground Wave Glitch** visual system used by the `frontend/` sub-project (ALIENPROJECT collective). It is a separate design variant from the main ALIEN "Luminous Clinical Luxury" theme — a dark, ritualistic, cyber-organic aesthetic inspired by underground rave culture, DIY anarchic web design, and digital shamanism.

### 13.0 Canonical Source Declaration

The canonical source of truth for the Underground Wave Glitch design system is the `frontend/` sub-project. All AI agents must derive authority from these files in the following order:

1. **`frontend/src/design/tokens.json`** — Machine-readable DTCG-format token registry (COLOR, TYPOGRAPHY, SPACING, BORDER, GLITCH, WAVE_SYSTEM, ANIMATION, GLASS). This is the single source of truth for all token values.
2. **`frontend/tailwind.config.js`** — Tailwind implementation of color, font, and animation tokens
3. **`frontend/src/index.css`** — CSS implementation of glitch, grain, and cyber-border utilities
4. **`frontend/src/components/*.tsx`** — Component implementation references
5. **`frontend/src/design/types.ts`** — TypeScript types derived from tokens.json

This DESIGN.md section is a human-readable summary, not a competing authority. When conflicts arise, `frontend/src/design/tokens.json` wins.

### 13.1 Visual Direction

Creative direction: **Cyber Ritual / Digital Shamanism**

The interface should feel like a clandestine warehouse rave — raw, immersive, and hypnotic:

- **Dark**: Void-black foundations with neon punctures of light
- **Glitched**: Deliberate digital artifacts, RGB split, CRT flicker, noise texture
- **Wave-driven**: Sound-reactive visual language, undulating waveforms, frequency as ornament
- **Ritualistic**: Ceremonial typography, hypnotic rotation, mandala-like geometries
- **Underground**: Raw edges, cyber-border reveals, grainy analog texture over digital precision

Avoid polished clinical surfaces, warm beige tones, and restrained luxury cues.

### 13.2 Color Palette

<!-- ALIENPROJECT_TOKEN_REGISTRY_START -->

```json
{
  "COLOR": {
    "void": { "value": "#0A0A0A", "description": "Primary background, absolute black canvas" },
    "cyber-violet": { "value": "#9D00FF", "description": "Signature accent, primary neon, ceremonial highlights" },
    "toxic-green": { "value": "#00FF41", "description": "Secondary accent, data/terminal, bass frequency" },
    "electric-blue": { "value": "#00D9FF", "description": "Tertiary accent, deep frequency, artist signals" },
    "ritual-red": { "value": "#FF0055", "description": "Accent warmth, passion/call-to-action, dance energy" },
    "glitch-cyan": { "value": "#FF00DE", "description": "RGB split glitch offset, cyan channel" },
    "glitch-magenta": { "value": "#00FFF9", "description": "RGB split glitch offset, magenta channel" }
  },
  "GRADIENT": {
    "cyber-border": "linear-gradient(45deg, #9D00FF, #00FF41, #00D9FF)",
    "accent-stripe": "linear-gradient(90deg, #9D00FF, #00FF41, #00D9FF)",
    "hero-logo-ring": "linear-gradient(135deg, #9D00FF, #00D9FF, #00FF41)",
    "cta-sweep": "linear-gradient(90deg, #9D00FF, #00D9FF, #00FF41)",
    "border-top-glow": "linear-gradient(90deg, transparent, #9D00FF, transparent)"
  }
}
```

<!-- ALIENPROJECT_TOKEN_REGISTRY_END -->

### 13.3 Color Behavior

- Background: Void black with subtle gradient overlays (`via-void/95`), never flat
- Neon accents on pure black for maximum contrast and CRT glow
- Gradients sweep across cyber-violet → toxic-green → electric-blue for energy
- Radial color blooms (`blur-3xl`) float behind content at 5-30% opacity, slow-pulsing
- Accent colors are never backgrounds — they are light sources, borders, and text highlights

### 13.4 Typography

| Role | Font | Weight | Tracking | Usage |
|---|---|---|---|---|
| Display/Headline | Orbitron | Black (900), Bold (700) | `tracking-tighter` | Hero titles, section headers, logo |
| Body | Space Grotesk | Regular (400) | normal | Paragraphs, descriptions |
| Monospace/Labels | Space Mono | Regular (400), Bold (700) | `tracking-widest` | Navigation, metadata, tags, terminal prompts |

### 13.5 Glitch Effects

Three composited glitch layers:

1. **Text Glitch** — Base text + `::before` (cyan offset `#FF00DE`, `left: 2px`) + `::after` (magenta offset `#00FFF9`, `left: -2px`), each with randomized `clip: rect()` cycling at staggered intervals (2s / 3s)
2. **Flicker** — Opacity strobing at precise breakpoints (42%, 48% opacity drops) for CRT tube instability feel
3. **Noise Overlay** — SVG `feTurbulence` fractal noise at 0.03 opacity, `noise 0.2s infinite` animation for analog grain

### 13.6 Sound Wave System

Canvas-based multi-waveform renderer in `frontend/src/components/SoundWaveBackground.tsx`:

| Parameter | Range | Behavior |
|---|---|---|
| Wave types | sine, composite, saw, bass | Each wave type maps to a different audio archetype |
| Wave count | 4 base + 16 generated | Randomized per session for unique organic feel |
| Color palette | 8 neon colors | Toxic Green, Cyber Violet, Electric Blue, Hot Pink, Yellow, Cyan, Deep Violet, Orange |
| Amplitude | 15-120px | Bass-modulated with `sin(time * 0.05) * 0.3 + 1` instability |
| Frequency | 0.0005 - 0.008 | Higher frequencies create denser wave patterns |
| Speed | 0.005 - 0.06 | Controls horizontal scroll velocity |
| Blur/Glow | `shadowBlur` 5-30px | Neon glow trails matching wave color |
| Opacity fade | `0.5 + sin(time * opacitySpeed) * 0.5` | Waves breathe with rhythmic fade |
| Tilt | -0.2 to 0.2 | Perspective skew for depth illusion |
| Bass modulation | `Math.tanh(Math.sin(x) * 3)` | Saturates bass wave peaks for distortion |

### 13.7 Cyber Borders

Gradient animated border system (`cyber-border` class):

- Default: `1px solid rgba(255,255,255,0.1)`
- Hover: 45° gradient `#9D00FF → #00FF41 → #00D9FF` border-box reveal via `mask-composite: exclude`
- Transition: `opacity 0.3s` fade-in on hover

### 13.8 Glass Panel Variant — Dark Cyber

| Property | Value |
|---|---|
| Background | `bg-black/60` to `bg-black/80` with `backdrop-blur-sm` |
| Border | `cyber-border` gradient system (1px `rgba(255,255,255,0.1)` resting) |
| Hover state | `hover:bg-black/90` + neon accent border reveal |
| Inner glow | Gradient highlight bar on hover (`scaleX: 0 → 1`) |

### 13.9 Animation Tokens

| Name | Duration | Timing | Notes |
|---|---|---|---|
| `glitch` | 1s | `linear infinite` | Translation jitter ±2px |
| `glitch-anim` | 2s / 3s | `linear infinite alternate-reverse` | RGB split clip cycling |
| `flicker` | 3s | `linear infinite` | Opacity drop at 42%, 48% |
| `noise` | 0.2s | `infinite` | Background position shuffle |
| `pulse-slow` | 4s | `cubic-bezier(0.4, 0, 0.6, 1) infinite` | Ambient glow breathing |
| `hero-rotate` | 15-30s | `linear infinite` | Concentric ring rotation |
| `scroll-reveal` | 0.6-0.8s | `easeOut` | Framer Motion `whileInView` staggered reveals |
| `hover-scale` | 0.3s | `spring` | Card/button scale: 1.02-1.05 |

### 13.10 Layout Tokens

| Element | Value |
|---|---|
| Section padding | `py-16 md:py-24 lg:py-32` |
| Content max-width | `max-w-7xl` |
| Card border | `cyber-border` (1px rgba white/10, gradient hover) |
| Card padding | `p-4 md:p-8` |
| Grid | 1/2/3/4 column responsive via `grid-cols-*` |
| Button shape | Square/bordered (no border-radius, raw angular) |
| Button padding | `px-6 md:px-8 py-4` |

### 13.11 Canonical Implementation Files

The following `frontend/` files are the canonical implementation sources. AI agents must read these files — not this DESIGN.md summary — when generating or editing frontend code:

| File | Role | Authority |
|---|---|---|
| `frontend/src/design/tokens.json` | Machine-readable DTCG token registry | **PRIMARY** — all token values |
| `frontend/tailwind.config.js` | Tailwind config (colors, fonts, animations, keyframes) | Implementation of tokens |
| `frontend/src/index.css` | Glitch, grain, cyber-border CSS utilities | Implementation of effects |
| `frontend/src/components/SoundWaveBackground.tsx` | Canvas wave system | Wave reference |
| `frontend/src/components/Hero.tsx` | Hero section with wave background + rotating logo | Layout reference |
| `frontend/src/components/Navigation.tsx` | Navigation with glitch logo + cyber-border items | Component reference |
| `frontend/src/components/News.tsx` | News cards with cyber-border + glitch headers | Card reference |
| `frontend/src/components/Events.tsx` | Event cards with terminal-style headers | List reference |
| `frontend/src/components/Artists.tsx` | Artist cards with image + overlay + neon accents | Image card reference |
| `frontend/src/components/About.tsx` | Manifesto section with values grid | Content section reference |
| `frontend/src/components/Footer.tsx` | Footer with QR code + social links | Footer reference |
| `frontend/src/design/types.ts` | TypeScript token types | Type reference |

### 13.12 AI Implementation Rules

When generating or editing ALIENPROJECT frontend code, agents must:

1. **Treat `frontend/src/design/tokens.json` as the machine-readable source of truth** — read it directly for token values
2. **Derive Tailwind layers from tokens.json** — keep `frontend/tailwind.config.js` in sync with the registry
3. **Use the component files** listed in 13.11 as implementation references
4. **Apply the three glitch layers** composited (RGB split + flicker + noise) — never flatten
5. **Use neon accent colors** as light sources, borders, and highlights on void-black canvas
6. **Use angular/square buttons** (no border-radius) — the Underground Wave Glitch aesthetic is raw, not pill-shaped
7. **Keep the wave canvas** at `opacity-60 mix-blend-screen` for proper background integration
8. **Disable glitch on mobile** (`max-width: 768px`) — reduce grain opacity to 0.01
9. **Use `:active` on touch devices** instead of `:hover` for cyber-border reveals

### 13.13 Do And Do Not

**Do:**
- Use neon accent colors sparingly as light sources on void-black canvas
- Apply glitch text effects to primary hero titles and section headers
- Layer grain/noise for analog texture over digital elements
- Use cyber-border gradient reveals on interactive elements
- Keep wave backgrounds at `opacity-60 mix-blend-screen`

**Do Not:**
- Use warm beige, champagne, or plum colors from the main ALIEN palette
- Apply heavy shadows or frosted glass from the clinical theme
- Flatten glitch effects to a single layer (always composite RGB split + noise + flicker)
- Use pill-shaped buttons (keep raw angular/square)
- Introduce soft editorial spacing — keep dense, raw, underground rhythm
