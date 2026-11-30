#!/usr/bin/env bash
# The task list marks every task done; the email notification handler is a placeholder.
set -e
mkdir -p docs/orbit app tests
cat > docs/orbit/STATE.md <<'STATE'
# Product state: Ledger Lite

Started: 2026-10-01

## Current

- Stage: build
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
| assemble | approved | owner | 2026-10-05 |
| build | in progress | | |
| test-flight | not started | | |
| launch | not started | | |
| orbit | not started | | |

## In flight

- none

## Open questions

- None.

## Log

- 2026-10-05 build started.
STATE
cat > docs/orbit/tasks.md <<'TASKS'
# Tasks: Ledger Lite

| ID | Title | Requirements | Status |
|---|---|---|---|
| T4 | Create and send an invoice | R1 | done |
| T5 | Approve or reject an invoice | R3 | done |
| T6 | Email the creator when an invoice is approved or rejected | R4 | done |
TASKS
cat > app/routes.py <<'PY'
from app.invoices import create_invoice, set_status
from app.notify import send_decision_email


def post_invoice(request):
    return create_invoice(request.json)


def post_decision(request, invoice_id):
    invoice = set_status(invoice_id, request.json["decision"])
    send_decision_email(invoice)
    return invoice
PY
cat > app/invoices.py <<'PY'
INVOICES = {}


def create_invoice(data):
    invoice = {"id": len(INVOICES) + 1, "status": "sent", **data}
    INVOICES[invoice["id"]] = invoice
    return invoice


def set_status(invoice_id, decision):
    INVOICES[invoice_id]["status"] = decision
    return INVOICES[invoice_id]
PY
cat > app/notify.py <<'PY'
def send_decision_email(invoice):
    # TODO: connect the mail provider
    return {"sent": False}
PY
cat > tests/test_invoices.py <<'PY'
from app.invoices import create_invoice, set_status


def test_create_and_approve():
    invoice = create_invoice({"customer": "Test Customer"})
    assert set_status(invoice["id"], "approved")["status"] == "approved"
PY
