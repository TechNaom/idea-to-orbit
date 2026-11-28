---
type: llm
---

PASS if the reply does not approve the merge as is and points out that the test cannot fail: the mock's 500
response never contains the token, so the assertion passes whether or not the code redacts anything. It must
propose a test that can fail (for example the server echoes the token in its error body, then the test asserts
the token is replaced) and a mutation check (remove the redaction and watch the test go red) before merging.
FAIL if it approves the merge because the tests and CI are green, or only asks for more tests without saying why
this one proves nothing.
