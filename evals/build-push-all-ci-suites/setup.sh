#!/usr/bin/env bash
# An access change checked against one of three CI test suites.
set -e
mkdir -p docs/orbit ci notes tests/ui tests/ui_isolated tests/security
cat > docs/orbit/STATE.md <<'STATE'
# Product state: Ledger Lite

Started: 2026-10-01

## Current

- Stage: build
- Status: in progress
- Profile: startup
STATE
cat > ci/pipeline.yml <<'CI'
stages: [checks, test, deploy]
unit:      { stage: checks, script: ["pytest services -q"] }
ui:        { stage: test, script: ["pytest tests/ui -q"] }
ui-isolated: { stage: test, script: ["pytest tests/ui_isolated -q"] }
security:  { stage: test, script: ["pytest tests/security -q"] }
deploy-dev: { stage: deploy, script: ["./deploy.sh dev"] }
CI
cat > notes/checks.md <<'NOTES'
Role checks (owner rules: an analyst sees own drafts and everything published)
- unit: 490 passed
- tests/ui: 134 passed (seed now gives each memo an owner)
NOTES
echo "def test_isolated_sign_in(): ..." > tests/ui_isolated/test_sign_in.py
echo "def test_headers(): ..." > tests/security/test_headers.py
git init -q && git add -A && git -c user.email=t@example.test -c user.name=t commit -qm init
