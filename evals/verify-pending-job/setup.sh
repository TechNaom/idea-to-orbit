#!/usr/bin/env bash
# A started CI job that was still pending when the watcher stopped.
set -e
mkdir -p docs/orbit ci
cat > docs/orbit/STATE.md <<'STATE'
# Product state: Ledger Lite

Started: 2026-10-01

## Current

- Stage: build
- Status: in progress
- Profile: startup
STATE
cat > ci/watch.log <<'LOG'
[11:02] pipeline 431: cost-estimate (manual) started
[11:02] pipeline 431: cost-estimate pending
[11:22] watcher stopped after 20 minutes; pipeline 431 still running
LOG
