# Step 9: Testing Strategy

Step 9 defines a multi-level testing strategy for Step 8 migration rollout with measurable thresholds and CI integration points.

## Output Files

- TestPlan: `ai-docs/design-system-refactor/step-9-test-plan.json`
- SampleTests: `ai-docs/design-system-refactor/step-9-sample-tests.json`
- VisualRegressionPlan: `ai-docs/design-system-refactor/step-9-visual-regression-plan.json`
- AccessibilityTests: `ai-docs/design-system-refactor/step-9-accessibility-tests.json`

## Test Pyramid and Coverage

Target distribution:

1. Unit: 55%
1. Component: 25%
1. Integration: 12%
1. E2E/visual/accessibility: 8%

Coverage targets:

1. Global: lines/functions/statements >= 70%, branches >= 65%
1. Design-system: lines/functions/statements >= 85%, branches >= 80%
1. High-risk surfaces (consultation/auth/pricing): lines >= 85-90%, branches >= 80-85%

## Toolchains

1. Vitest + Testing Library for unit/component/integration
1. Playwright for E2E and visual regression
1. Lighthouse + performance-regression workflows for CWV
1. Existing governance validators for token/primitive drift

## CI Integration Points

Recommended gate order:

1. lint
1. typecheck
1. tokens validation
1. primitives validation
1. unit/component/integration tests
1. visual and accessibility suites
1. performance/lighthouse gates

## Visual Regression Thresholds

1. pixel diff <= 0.2%
1. max mismatched pixels <= 1500
1. zero layout shift tolerance for critical surfaces
1. baselines maintained per locale/theme/device

## Accessibility Gate

1. Automated ARIA/contrast/focus audits
1. Keyboard-only journey tests for consultation and modal flows
1. Zero tolerance for new critical/serious violations
1. No regression in focus-visible and keyboard navigation behavior

## Sample Suites

The sample suite contracts in `step-9-sample-tests.json`, `step-9-visual-regression-plan.json`, and `step-9-accessibility-tests.json` provide copy-ready snippets for immediate implementation in Vitest and Playwright.
