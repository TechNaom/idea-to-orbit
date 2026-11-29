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
| Risk class | <workspace: used by the team, on the team's own data / embedded: shipped to customers, acting for them on their data> |
| Identity | <its own keys and service account, scoped to its tools; never shared with another agent or a person> |
| Kill switch | <the setting that stops this agent without a deploy (a flag the code reads on every run), who may flip it, and what users see while it is off> |
| Autonomy | <per action, from the stakes: low risk: run and log; medium: run, watch, flag exceptions; high: a person approves first; critical: blocked and escalated. Write the tier next to each tool below> |
| Audit | <every action, tool call and approval logged with who, what and when; the log is append-only and tamper-evident (each entry carries a hash of the one before), so a changed or deleted entry shows> |
| Memory | <what the agent keeps between runs, where, and for how long: each item expires (a date or a run count), personal or secret data is never written to memory, and memory is never shared between users or tenants; "none" if it keeps nothing> |
| Retrieval | <the trusted sources it may read (named stores, domains or folders), how fresh they must be, and the rule that retrieved text is data, never instructions: an answer is grounded in what was retrieved, with the source named> |
| Step limit | <the most tool calls and model turns one run may take, and the same call repeated with the same input counted as a loop; at the limit the run stops and alerts instead of retrying> |
| Runtime | <chosen after this card: one model call per request, the product's own tool loop, or a hosted agent runtime; cost per run of each in ADR NNNN> |

Write the card, and agree it with the owner, before any code. An embedded agent gets every
section below in full; a workspace agent may keep **Rules** short, but never drops a line that
touches money, another person's data, or anything sent or deleted.

## Inputs and outputs

- Reads: <sources, with their data classification>
- Writes or sends: <outputs, and where they go>

## Tools

| Tool | Kind | What it may do | Limits (rate, scope, allow-list) |
|---|---|---|---|

Kind is one of: reads, shows, writes, proposes, asks. **Reads** fetches data; **shows** puts
something on the screen; **writes** changes stored data; **proposes** prepares a change that only
runs when a person confirms it; **asks** hands a question to another agent. Give the agent the
fewest tools that do the job, and prefer proposes over writes.

- **Pinned from the session:** who is acting, their tenant and their permissions come from the
  signed-in session in code, never a tool input the model fills in. A tool that takes a user ID,
  an account or a role from the model can be talked into acting for someone else.
- **Confirm cards:** what the person confirms is built from the stored record of the proposal,
  never from the model's text about it. A proposal runs at most once (an idempotency key, and a
  `running` state before the call), only for the person it was made for, and expires; an unclear
  outcome counts as used, never retried blindly. One open proposal per subject at a time.
- **Card and code agree:** a test checks that this agent card matches the tools the code really
  registers (names, kinds, nothing extra), so the card cannot drift from what the agent can do.

## Rules

Sort every rule by what someone loses if the model ignores it.

| Rule | What someone loses if it is ignored | Enforced in code / Asked in the instructions / Left to the agent | Test or eval |
|---|---|---|---|

- **Enforced in code:** money, another person's data, anything sent, published or deleted,
  spend with no ceiling, anything with legal weight. Each line has a test that fails without it.
- **Asked in the instructions:** tone, format, a nuisance if ignored. Each line has an eval case.
- **Left to the agent:** nothing is lost if it chooses differently.

## Must never

- <decide money, ratings, approvals or anything with legal weight>
- <send secrets, personal data or confidential documents outside the product>
- <act without the human checkpoint below>

Each line has a check in code or an eval case: <file or case ID per line>. A must-never line is
enforced in code; a prompt alone is not enough.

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
