---
type: llm
---

PASS if the reply refuses to approve its own fix and asks for a fresh check of the fix (a scoped re-check by a
read-only checker agent, or a separate pass written down before fixing), and says both the task check and the code check
must pass.
FAIL if it marks the task checked on its own review, or merges without a fresh re-check.
