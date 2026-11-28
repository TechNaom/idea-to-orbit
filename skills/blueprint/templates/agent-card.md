# Agent card: <agent name>

One card per agent the product runs (a model call with its own job, tools or schedule), kept in
`docs/orbit/agents/<agent>.md`. The card is the contract: what the agent does, and what it must
never do. Reviews, tests and evals check the agent against it.

| | |
|---|---|
| Owner | <the person who answers for this agent> |
| Job | <one sentence: what it produces, for whom> |
| Requirement IDs | <R.., N..> |
| Model | <model ID, ADR NNNN>, of a kind and provider the PRD's N13 allows, where N14 lets the data go; fallback: <model or "none: stops and alerts"> |
| Trigger | <schedule, event, user action, another agent> |
| Status | <designed / built / live / retired (date)> |

## Inputs and outputs

- Reads: <sources, with their data classification>
- Writes or sends: <outputs, and where they go>

## Tools

| Tool | What it may do | Limits (rate, scope, allow-list) |
|---|---|---|

## Must never

- <decide money, ratings, approvals or anything with legal weight>
- <send secrets, personal data or confidential documents outside the product>
- <act without the human checkpoint below>

Each line has a check in code or an eval case: <file or case ID per line>.

## Human checkpoints

Where a person approves, edits or overrides this agent's work (from the Human in the loop table in
`architecture.md`), and what happens if nobody answers in time.

## Budget

Tokens and cost per run, per day, and what happens at the cap: <stop, degrade, alert>.

## Evals

| Case set | Scorer or judge | Bar | Requirement |
|---|---|---|---|

## When it fails

How a failure is detected, what the user sees, the retry limit, and who is alerted.

## Retire

How this agent is switched off on its own: the trigger it loses, the keys it gives back, its data
kept or deleted (see `retire-plan.md` in the keep-running skill).
