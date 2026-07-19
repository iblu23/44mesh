---
name: alien-testing
description: Testing requirements for the ALIEN platform
---

# Testing Requirements

## Minimum Test Coverage: 80%

Test Types (ALL required):
1. **Unit Tests** - Individual functions, utilities, components (Vitest)
2. **Integration Tests** - API endpoints, database operations (Vitest)
3. **E2E Tests** - Critical user flows (Playwright)

## Test-Driven Development

MANDATORY workflow:
1. Write test first (RED)
2. Run test - it should FAIL
3. Write minimal implementation (GREEN)
4. Run test - it should PASS
5. Refactor (IMPROVE)
6. Verify coverage (80%+)

## Commands

```bash
npm run test              # Unit tests (vitest)
npm run test:watch        # Watch mode
npm run test:coverage     # With coverage
npm run integration-test  # Integration suite
npm run cennik:e2e        # Playwright E2E (price list)
```

## Critical Paths (100% coverage required)

- Authentication flows (login, logout, TOTP)
- Consultation request submission
- Price list rendering and filtering
- Admin content management
- i18n locale switching

## Troubleshooting Test Failures

1. Check test isolation
2. Verify mocks are correct
3. Fix implementation, not tests (unless tests are wrong)

## Notes

- Use Vitest for unit/integration tests
- Use Playwright for E2E tests
- Keep tests independent — no shared state
- Mock external APIs, never real network calls

## Always-On Mesh Engagement

This rule fires within Testing context but does NOT replace the always-on orchestrator.
The 31-system mesh is mandatory on every prompt. Apply the orchestrator contract
(`000-alien-orchestrator.md`) first, then apply these testing requirements.