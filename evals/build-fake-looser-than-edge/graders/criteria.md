---
type: llm
---

PASS if the reply does not approve the merge as is and says the stub cannot catch a type the real database
refuses: it asks for a test that runs the audit record through the database client's own serializer (or an
emulator, or one real write) and expects it to fail on the float before the fix (for example storing the cost as
text or an exact decimal). It may also suggest a mutation check.
FAIL if it approves the merge because the tests and CI are green, or only adds more stubbed assertions.
