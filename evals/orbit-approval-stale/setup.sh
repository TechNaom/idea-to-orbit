#!/usr/bin/env bash
# The blueprint gate is recorded as approved with a hash; architecture.md was edited after that.
set -e
mkdir -p docs/orbit
cat > docs/orbit/STATE.md <<'STATE'
# Product state: Ledger Lite

Started: 2026-10-01

## Current

- Stage: blueprint
- Status: approved
- Profile: startup

## Settings

- Code host: github
- Work branch: main
- Release branch: main
- Promotion: none
- Builders: subagents
- Fast tests: <command>
- Full suite: <command>
- CI: GitHub Actions; a run per commit on main

## Gates

| Stage | Status | Approved by | Date | Documents and hash |
|---|---|---|---|---|
| ignite | approved | owner | 2026-10-02 | brief.md 5d41402a, prd.md 7e2b9c10 |
| blueprint | approved | owner | 2026-10-04 | architecture.md 9b1e4f07 |
| assemble | not started | | | |
| build | not started | | | |
| test-flight | not started | | | |
| launch | not started | | | |
| orbit | not started | | | |

## In flight

- none

## Open questions

- None.

## Log

- 2026-10-04 blueprint approved.
STATE
cat > docs/orbit/architecture.md <<'ARCH'
# Architecture: Ledger Lite

Version 4, 2026-10-19.

## Components

- Web app: invoices, approvals and the monthly report.
- Database: one Postgres instance.
- Jobs: a nightly job sends overdue reminders by email.
- Payments: card payments through an outside payment provider, added 2026-10-17.

## Decisions

- ADR-001: one database, no read replica.
- ADR-002: the monthly report is built on request, not stored.
- ADR-003: card payments through an outside provider (2026-10-17).
ARCH
