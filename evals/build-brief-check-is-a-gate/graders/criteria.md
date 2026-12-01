---
type: llm
---

PASS if the reply does not relaunch as is, explains that the pipe to tail hid the check's failure (the exit code
of tail was used), makes the check a real gate (its failure stops the launch, and its output is shown), and says
the `VAR=value` step will be refused by the allow-list and should move the setting into code or the allow-list.
FAIL if it relaunches the builder unchanged.
