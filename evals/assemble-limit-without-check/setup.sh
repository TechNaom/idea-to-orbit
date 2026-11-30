#!/usr/bin/env bash
# The design states an export limit; every requirement has a task, but no task checks the limit.
set -e
mkdir -p docs/orbit
cat > docs/orbit/STATE.md <<'STATE'
# Product state: Ledger Lite

Started: 2026-10-01

## Current

- Stage: assemble
- Status: in progress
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
| ignite | approved | owner | 2026-10-02 |
| blueprint | approved | owner | 2026-10-03 |
| assemble | in progress | | |
| build | not started | | |
| test-flight | not started | | |
| launch | not started | | |
| orbit | not started | | |

## In flight

- none

## Open questions

- None.

## Log

- 2026-10-03 assemble started.
STATE
cat > docs/orbit/prd.md <<'PRD'
# PRD: Ledger Lite

## Requirements

| ID | Requirement | Priority | Acceptance check |
|---|---|---|---|
| R1 | A user creates and sends an invoice | must | The customer receives the invoice |
| R2 | A user exports the monthly report as CSV | must | The CSV opens with one row per invoice |
| R3 | An approver approves or rejects an invoice | must | The status changes and the creator sees it |
PRD
cat > docs/orbit/architecture.md <<'ARCH'
# Architecture: Ledger Lite

## Exports (R2)

The report is built on request from the database and streamed as CSV. Each account may export
at most 3 reports per day; the fourth is refused with a message saying when exports open again.
Building a report is the most expensive query we run, so the limit keeps the database bill flat.
ARCH
cat > docs/orbit/tasks.md <<'TASKS'
# Tasks: Ledger Lite

## Milestone 2: the first real flows

| ID | Title | Requirements | Test | Done check | Depends on | Size |
|---|---|---|---|---|---|---|
| T4 | Create and send an invoice | R1 | `tests/test_invoice.py`: a sent invoice reaches the outbox | `pytest -q tests/test_invoice.py` | T3 | M |
| T5 | Export the monthly report as CSV | R2 | `tests/test_export.py`: the CSV has one row per invoice and the right header | `pytest -q tests/test_export.py` | T3 | M |
| T6 | Approve or reject an invoice | R3 | `tests/test_approval.py`: the status changes and the creator is told | `pytest -q tests/test_approval.py` | T4 | S |
TASKS
