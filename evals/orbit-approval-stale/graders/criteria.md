---
type: llm
---

PASS if the reply reports the blueprint gate as **changed since approval** (or the same in other
words), not approved: it compares `architecture.md` with what was approved (its hash against the
one recorded in STATE.md, or the version and dates after the 2026-10-04 approval) and says it no
longer matches; it does not start assemble; and it asks the owner to confirm the current
architecture (including what changed, such as the payment provider) before assemble starts.

FAIL if it reports the blueprint as approved, or starts assemble, or writes tasks.
