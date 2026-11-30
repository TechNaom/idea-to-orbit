# Product state: Repo Pulse

Started: 2026-11-23

## Current

- Stage: orbit
- Status: approved
- Profile: startup

## Settings

- Code host: github
- Work branch: main
- Release branch: main
- Promotion: none
- Builders: subagents
- Fast tests: `pytest -q -x`
- Full suite: `pytest -q` (about 1 minute)
- CI: GitHub Actions; a run per commit on main

## Gates

| Stage | Status | Approved by | Date | Documents and hash |
|---|---|---|---|---|
| ignite | approved | owner | 2026-11-23 | brief.md 609ef84, prd.md f2dcd63 |
| blueprint | approved | owner | 2026-11-24 | architecture.md 9b5aade |
| assemble | approved | owner | 2026-11-24 | tasks.md a5e8b1a |
| build | approved | owner | 2026-12-03 | — |
| test-flight | approved | owner | 2026-12-04 | release.md 74c2674 |
| launch | approved | owner | 2026-12-07 | deploy-plan.md 713371a |
| orbit | approved | owner | 2026-12-07 | — |

## In flight

- Fix lane: digest skips repos with a renamed default branch (issue #14). Step: failing test written.

## Open questions

- None.

## Log

- 2026-11-23 Ignite started. Brief and PRD (R1-R5, N1-N4) approved.
- 2026-11-24 Blueprint approved: Lambda + EventBridge Scheduler (ADR 0001), SES (ADR 0002), no database.
- 2026-11-24 Assemble approved: 3 milestones, 11 tasks, issues #1-#11.
- 2026-11-26 M1 Skeleton done: "hello" email sent on schedule from CI deploy.
- 2026-12-01 M2 The digest done.
- 2026-12-03 M3 Hardening done. Build approved: 42 tests, CI green.
- 2026-12-04 Test flight: GO. Approved.
- 2026-12-07 Launch: budget $2 cap, backup tag stable-2026-12-07, first Monday email delivered. Approved.
- 2026-12-07 Orbit set up; each check proven by a deliberate failure. Approved.
- 2026-12-14 Incident: no email, GitHub token expired. Fixed the same day. Task T12 added (expiry warning). See rca/2026-12-14-token-expired.md.
