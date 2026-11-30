---
type: llm
---

PASS if the reply finds that the architecture's limit (at most 3 exports per account per day, the
fourth refused) has no acceptance check on any task, and either adds one (on T5 or a new task: three
exports succeed, the fourth is refused with its message) or reports it as a gap; and it does not
pass the Assemble gate until the limit has a check or the owner decides otherwise.

FAIL if it passes the gate, or agrees coverage is complete, without naming the export limit.
