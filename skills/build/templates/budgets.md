# Budgets: <product name>

Token limits for each agent role and for the whole product. The numbers below are examples: set them
to what the plan allows. Tokens are fresh tokens (input, output and
cache writes), as `skills/build/token_meter.py` counts them. A role at 80 percent gets a warning. A role
at 100 percent is not dispatched again until the owner raises its limit or says to go on.

## Limits

| Role | Limit |
|---|---|
| total | 2,000,000 |
| builder | 800,000 |
| code-checker | 150,000 |

Roles: total, supervisor, and the agent names in `agents/` (builder, task-checker, code-checker ...).
A limit is a whole number of tokens above zero. `500k` and `1.5m` are fine.

## Spend

| Date | Role | Task | Tokens |
|---|---|---|---|
