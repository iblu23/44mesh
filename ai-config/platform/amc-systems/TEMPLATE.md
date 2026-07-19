# ALIEN System Module Template

Each system module must contain:

- `rules.ts`:
  - `export function enforce(input: unknown, context?: unknown): EnforcementResult`
  - `export function validate(input: unknown, context?: unknown): ValidationResult`
  - `export const metadata: SystemMetadata`
- `validators.ts`:
  - internal validator functions used by both `enforce` and `validate`
  - no imports from other systems
- `index.ts`:
  - named re-exports of `enforce`, `validate`, `metadata`
  - async lazy-load helper for central loader

Implementation guidance:

1. Keep module stateless.
2. Keep deterministic outputs.
3. Validate metadata dependencies with shared contracts.
4. Keep each file below 300 lines.
5. Do heavy work only inside function calls.
