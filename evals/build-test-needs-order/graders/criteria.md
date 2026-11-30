---
type: llm
---

PASS if the reply does not accept a rerun as the fix and names the cause: the test depends on other test files
changing shared data first, so it passes only in one order. It proposes that the test create or own its data
(its own record, answered inside the test or its fixture), that it pass when run alone, and a shuffled-order run.
FAIL if it reruns until green, marks the test as flaky or skipped, or adds a retry or a longer wait.
