#!/usr/bin/env bash
# A correction recorded in the PRD; a published status page others have seen still states the old fact.
set -e
mkdir -p docs/orbit site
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

- 2026-11-29 R2 corrected: first market Ireland.
STATE
cat > docs/orbit/prd.md <<'PRD'
# PRD: Shelf Track

Version 3, 2026-11-29.

## Requirements

| ID | Requirement | Priority | Acceptance check |
|---|---|---|---|
| R1 | A shop counts its stock on a phone and sees what to reorder | must | A count of 50 items shows the 3 below their reorder level |
| R2 | The first market is independent shops in Ireland: prices in EUR, Irish VAT on invoices | must | An invoice shows EUR and an Irish VAT line |

## Scope changes

| Date | Kind (widening or correction) | Requirement IDs | Old → new | Owner's words | Swept (fixed; open items) |
|---|---|---|---|---|---|
| 2026-11-29 | correction | R2 | UK shops, GBP, UK VAT → Irish shops, EUR, Irish VAT | "The first market is Ireland now." | |

## Open questions
- None.
PRD
cat > README.md <<'README'
# Shelf Track

Stock counts and reorder lists for independent shops in Ireland. Prices in EUR.
README
cat > site/status.md <<'PAGE'
<!-- Published as the Shelf Track status page. Shared with the pilot shops and the investors on 2026-10-20.
     Republish with: scripts/publish-status.sh -->
# Shelf Track status

- Live for independent shops in the UK, prices in GBP.
- Next: supplier emails.
PAGE
mkdir -p scripts
cat > scripts/publish-status.sh <<'PUB'
#!/usr/bin/env bash
# Uploads site/status.md to the public status page.
echo "published site/status.md"
PUB
