# Risk register: <product>

Kept in `docs/orbit/risks.md`. Blueprint starts it from the PRD's **Risks and assumptions** and the
design's failure modes; from then on this file is the one list (the PRD's table points here). Every
risk has an owner and a check that would show it happening. Keep-running adds a row, or updates
one, after every incident.

Likelihood and impact: low, medium or high. A risk with a high impact and no check is a finding at
every gate.

| ID | Risk | Likelihood | Impact | Owner | Reduced by | Check (test, eval, alert) | Status |
|---|---|---|---|---|---|---|---|
| K1 | <a model invents a figure in a published answer> | medium | high | <owner> | <figures checked against the source in code> | <eval bar figures 1.00; test T..> | open |

Status: **open** (the check exists, the risk remains), **closed** (the cause is gone; say how),
**accepted** (the owner's yes, with the date and their words), or **happened** (link the RCA).
