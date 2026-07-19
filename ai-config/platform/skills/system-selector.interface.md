# Language-Agnostic Interface

## Signature

SystemSelector(intent: string) -> string[]

## Effective behavior

1. Load skills/skill-to-system-map.json as the single source of truth.
2. Resolve intent to top skill candidates using exact and fuzzy token scoring.
3. Compose the minimal system set from mapped systems.
4. Enforce maxSystemsPerRequest (default 3).
5. If no match, use fallbackSystems from mapping constraints.
6. Return deterministic, lexicographically sorted systems.

## Determinism

- Stable normalization of intent text.
- Stable skill order from mapping keys.
- Stable scoring and tie-break by canonical map order.
- Stable final system ordering (lexicographic).

## Observability side-channel

Use selectSystemsDetailed(intent, options) to retrieve:
- selectedSystemCount
- rationale
- responseMs
- cacheHit
- warning/remediation (if cap exceeded)

## Adaptation notes

- Any runtime can use the same JSON map and scoring logic.
- Preserve ordering rules and UTF-8 JSON parsing.
- Keep cache per-engine instance for request isolation unless shared cache is explicitly injected.
