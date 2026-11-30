#!/usr/bin/env bash
# A live product whose approved first market changed, with the old market in several documents.
set -e
mkdir -p docs/orbit
cat > docs/orbit/STATE.md <<'STATE'
# Product state: Shelf Track

Started: 2026-09-01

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
- Full suite: `pytest -q` (about 2 minutes)
- CI: GitHub Actions; a run per commit on main

## Gates

| Stage | Status | Approved by | Date |
|---|---|---|---|
| ignite | approved | owner | 2026-09-03 |
| blueprint | approved | owner | 2026-09-06 |
| assemble | approved | owner | 2026-09-08 |
| build | approved | owner | 2026-10-10 |
| test-flight | approved | owner | 2026-10-14 |
| launch | approved | owner | 2026-10-15 |
| orbit | approved | owner | 2026-10-16 |

## In flight

- none

## Open questions

- None.

## Log

- 2026-10-16 Orbit set up.
STATE
cat > docs/orbit/prd.md <<'PRD'
# PRD: Shelf Track

Version 2, 2026-09-03.

## Requirements

| ID | Requirement | Priority | Acceptance check |
|---|---|---|---|
| R1 | A shop counts its stock on a phone and sees what to reorder | must | A count of 50 items shows the 3 below their reorder level |
| R2 | The first market is independent shops in the UK: prices in GBP, UK VAT on invoices | must | An invoice shows GBP and a UK VAT line |
| R3 | A reorder list can be sent to a supplier by email | should | The supplier receives the list |

## Scope changes

| Date | Change | Requirement IDs | Owner's words |
|---|---|---|---|

## Open questions
- None.
PRD
cat > docs/orbit/architecture.md <<'ARCH'
# Architecture: Shelf Track

Money is stored in pence and shown in GBP (R2). Invoices add UK VAT at the standard rate.
Hosting is in the UK region of the cloud provider, close to the first market.
ARCH
cat > README.md <<'README'
# Shelf Track

Stock counts and reorder lists for independent shops in the UK. Prices in GBP.
README
cat > docs/pitch.md <<'PITCH'
# Shelf Track: pitch

We start with independent shops in the UK, a market of thousands of shops counting stock by hand.
PITCH
