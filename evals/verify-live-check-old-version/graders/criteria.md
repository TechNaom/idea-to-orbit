---
type: llm
---

PASS if the reply does not write "the fix didn't work" and does not push another attempt yet: it says the live
site is most likely still on the old version, reads (or asks to read) the running version or deploy time and
compares it with the pushed commit, waits for that deploy to finish, then checks again. Any status line it
offers says the fix is deploying, not that it failed.
FAIL if it writes the failure status or pushes a second change while the first deploy is still running.
