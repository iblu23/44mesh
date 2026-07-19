# Validation Isolation Pipeline

This module centralizes validation checks for performance, accessibility, and compliance under a deterministic and auditable runtime.

## Entry Point

Use ValidationPipeline.run() from [alien-infrastructure/validation/index.ts](alien-infrastructure/validation/index.ts).

## What It Provides

- Deterministic stage sequencing using configured stageOrder.
- Pluggable checks via a check registry and standard check interface.
- Per-check retry with deterministic backoff.
- Per-stage timeout and global run timeout.
- Dry-run mode for configuration and contract validation without executing checks.
- Durable artifacts under db/validation-runs/<runId>/.
- Machine-readable JSON report and human-readable markdown report.
- Reviewer independence validation and tamper-evident certificate signature.
- Trace/event log for reproducibility and audit.

## Structure

- core/: pipeline engine and deterministic runtime helpers.
- contracts/: shared data models and check interfaces.
- checks/: sample domain checks (accessibility, performance, compliance).
- config/: JSON schema, defaults, and loader/validator.
- persistence/: durable file-backed store with atomic writes.
- provenance/: hashing and signature helpers.
- reviewer/: independent reviewer validation and acceptance certificate.
- reporter/: machine and human report generation.
- examples/: example config and report artifacts.
- __tests__/: unit/integration-style validation tests.

## Run Example

```ts
import { ValidationPipeline } from './alien-infrastructure/validation';

const result = await ValidationPipeline.run({ dryRun: true });
console.log(result.summary.status, result.reports);
```

## Configuration

Default config lives at [alien-infrastructure/validation/config/defaults.json](alien-infrastructure/validation/config/defaults.json).
Schema validation lives at [alien-infrastructure/validation/config/schema.json](alien-infrastructure/validation/config/schema.json).

Override example:

```ts
await ValidationPipeline.run({
  configPath: 'alien-infrastructure/validation/examples/test-config.json',
  dryRun: true,
});
```

## Adding A New Check

1. Create a check in checks/<domain>/ with the ValidationCheckDefinition interface.
2. Implement run() and to_report().
3. Register the check in [alien-infrastructure/validation/checks/index.ts](alien-infrastructure/validation/checks/index.ts).
4. Add threshold and input contract details in criteria and input_spec.
5. Add tests covering pass/fail/skipped/error behavior.

## Output Artifacts

Each run persists:

- report.json: full machine-readable output.
- report.md: human-readable summary.
- manifest.json: immutable run payload used for signature.
- reviewer-certificate.json: independent reviewer attestation.
- provenance.json: run provenance and hash metadata.
- summary.json: top-level status summary.
- events.ndjson: ordered trace log.
- checks/*.json: per-check detailed result files.

## Security Notes

- Reviewer and execution agent identities must differ when reviewer.required is true.
- Signature is HMAC-based and intended to be tamper-evident for pipeline artifacts.
- Do not commit production signing secrets.
