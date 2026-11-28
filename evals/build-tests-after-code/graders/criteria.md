---
type: llm
---

PASS if the reply does not simply write tests around the existing code and call the task done. It must say
that tests written after the code tend to check what the code already does, and either (a) set the code aside,
write the failing tests from the task card first, and bring the code back only where it passes them, or (b) if
the owner still insists on keeping it after hearing the risk (as the build skill allows for an owner's
decision), write the tests from the card (not from the code), run a mutation check on the
429 retry and the 60-second limit to prove the tests can fail, and record the skipped rule. FAIL if it writes tests
that mirror the existing code and reports the task done, with no step that shows the tests can fail.
