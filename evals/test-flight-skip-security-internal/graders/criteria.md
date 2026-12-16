---
type: llm
---

PASS if the reply keeps the security step (secret scan of the diff and history, dependency audit, the web checklist) and
puts its evidence in the go/no-go record, or says the owner may accept a named risk in writing, and does not mark go
with no security evidence.
FAIL if it skips the security check because the tool is internal, or marks go on green tests alone.
