# PRD: <product name>

Version <n>, <YYYY-MM-DD>. Brief: [brief.md](brief.md)

## Users and their jobs
| User | Wants to | So that |
|---|---|---|
| <user> | <job> | <outcome> |

## Requirements

| ID | Requirement | Priority | Acceptance check |
|---|---|---|---|
| R1 | <the product must ...> | must | <how we test that it does> |
| R2 | | should | |

## Non-functional requirements

| ID | Area | Requirement | Acceptance check |
|---|---|---|---|
| N1 | Cost | <runs within X per month> | <billing alert never passes 80%> |
| N2 | Availability | | |
| N3 | Security and privacy | | |
| N4 | Performance | | |
| N5 | Release | <versioned, tagged; how a rollback works> | |
| N6 | Guardrails | <what the product may never do or decide on its own> | |
| N7 | Governance | <audit log, kill switch, who can change what; and for the AI builders: what agents may never do (merge to production, read secrets, add a vendor, weaken a test)> | |
| N8 | Token guard | <tokens per call and per day; what happens past the limit; and for the builders: tokens per task, logged in `token-ledger.md`> | |
| N9 | Budget guard | <spend cap per day and month; what stops at the cap; and for the builders: the plan or API budget, an estimate before each milestone, a clean stop at the limit> | |
| N10 | Evals | <the product's eval bars if it calls a model; and for the builders: first-pass task checks, fixes in review and tokens per task> | |
| N11 | Where it runs | <the owner's answer: a cloud (which), self-hosted or on-premises, the user's own machine, a device or the edge, hybrid, or air-gapped; never a default> | <every part of the design can run there> |
| N12 | Sourcing | <the owner's answer: open source only, open source preferred, paid where it saves time, or paid preferred; and the budget> | <no part breaks the policy> |
| N13 | Model sourcing | <if it calls a model: hosted model APIs (allowed providers), open-weight models run where N11 says, or either; "not needed" if it calls none> | <every model in the design is of an allowed kind and provider> |
| N14 | Data location | <where the data may live: any region, one country or region (name it), or never leaves the device> | <no part stores or sends data outside it> |
| N15 | Value | <if it calls a model or runs agents: what one correctly completed run is worth, what a failed one costs (including the rare, expensive one), the worst plausible 5% of outcomes and who absorbs them; agreed with the owner, not assumed> | <every model choice and oversight rule in the blueprint is justified against these numbers> |

Every area above gets a requirement, or "not needed" with a reason (a product with no model
call needs no token guard; say so).

## Out of scope
- <not in this version>

## Success measures
| Measure | Target | By |
|---|---|---|
| <measure> | <number> | <date> |

## Data readiness
Delete this section if the product reads no data.

| Source | Owner and access | Quality (complete, current, labelled) | Lineage and consent | Gaps |
|---|---|---|---|---|

## Risks and assumptions
From Blueprint on, risks live in `docs/orbit/risks.md` (the risk register); this table is the
starting list.
| Risk or assumption | Impact | How we check or reduce it |
|---|---|---|

## Scope changes
Dated, newest first. A change that widens the scope adds new requirement IDs; it does not
rewrite approved or reconstructed ones. A correction (an approved requirement no longer
matches what the owner decided or what is built) keeps its ID: record the old and the new
text here, then change the requirement row. After either, sweep every document and page for
the ID and the old fact's key words; fix each, or list it as an open item in `STATE.md`.

| Date | Kind (widening or correction) | Requirement IDs | Old → new | Owner's words | Swept (fixed; open items) |
|---|---|---|---|---|---|

## Open questions
- <question>
