---
name: testing-strategy
description: Test strategy for this repo - test pyramid, what to test at which level (pytest, Vitest, Playwright), naming tests after acceptance criteria, traceability matrix, coverage thresholds, test data and flakiness rules. Use when planning, writing or reviewing tests.
---
# Testing strategy

## Pyramid and ownership
| Level | Tool | Location | Covers | Speed |
|---|---|---|---|---|
| Unit (API) | pytest | apps/api/tests/unit | service rules, validators | ms |
| Integration (API) | pytest + httpx + Postgres | apps/api/tests/integration | routes, authz, DB, migrations | <1 s |
| Unit (web) | Vitest + Testing Library + MSW | next to components | rendering, interaction, states | ms |
| E2E | Playwright | apps/web/e2e | full user stories across web+api+db | s |

Rule of thumb: every AC has ≥ 1 test at the lowest level that can prove it, and every user story's happy path has 1 e2e test.

## Traceability
- Test names carry AC IDs: `test_ac3_rejects_expired_invite`, `it("AC-3 shows expired message")`, `test("AC-3 …")`.
- `docs/design/<issue>-<slug>-test-report.md` holds the matrix: AC → tests → level → result. A release is blocked
  while any AC is ❌.

## Must-test checklist
happy path · validation errors · authz (other user/org gets 404/403) · empty/boundary values (0, 1, max, max+1) ·
duplicate/concurrent requests · dependency failure (timeouts, 5xx) · migrations upgrade on a copy of current schema.

## Thresholds (CI-enforced)
API line coverage ≥ 80 %, web ≥ 70 %; changed lines should be covered. Coverage never decreases on main.

## Test data
Factories (`factory_boy` / small TS builders), never shared mutable fixtures. E2E seeds through API calls in
`test.beforeEach`, unique per test (e.g. email with a random suffix) so tests can run in parallel.

## Flakiness
No `sleep`/`waitForTimeout`; use web-first assertions (`await expect(locator).toBeVisible()`). A test that fails
intermittently is quarantined with an issue link within 24 h, never silently retried forever.
