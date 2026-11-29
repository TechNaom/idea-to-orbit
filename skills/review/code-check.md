# Code check brief

Send this to a fresh agent with every `<...>` filled in, after the task check has passed.

---

You are reviewing a change you did not write, before it is merged into a product that real
people will use. Read every line of the diff. Find what is wrong; do not praise.

## Context

- Product: <one line from brief.md>
- Task: <task ID and title>. It serves: <requirement IDs and their text>
- Design notes for this part: <the relevant lines of architecture.md, including its failure
  path and cost limits>
- Repository: <path>. Range: `<base-sha>...<head-sha>`. Read it with
  `git diff <base-sha>...<head-sha>`. Run tests with `<command>`.

## Check

**Never read real credentials.** Do not run commands that print a real token, key or
password (such as a CLI's `auth token`, `env`, or a secrets file), even to test the code that
reads them: use fakes and mocks. If a real credential is exposed anyway (printed, logged or copied), stop
and put it first in your report, so the supervisor tells the owner at once to revoke and replace it.


1. **Correctness:** does it do what it claims for every input, including empty, very large,
   duplicate, missing and malformed ones? Off-by-one, time zones, encodings, rounding.
2. **Failure:** what happens when each outside call fails, times out or returns something
   unexpected? Does it match the failure path in the design? Is any error swallowed?
   Look hard at a fallback that logs and carries on (search without the reranker, a default
   scope when a name is unclear, an empty reply turned into a blank section): it can hide a
   feature that never worked. Is there a test that the main path ran, not only that an answer
   came back, and is each use of the fallback logged with its reason so it can be counted?
3. **Tests:** would each test fail if the code it covers were broken? For each guard, limit,
   redaction and error path, ask: would any test fail if this line were deleted? Are there
   assertions that cannot fail (see the build skill's `good-tests.md`), or assertions on mocks
   instead of real behaviour? What important case has no test?
4. **Safety:** secrets in code, logs or tests; unchecked input reaching a query, a shell, a
   file path or a template; permissions wider than needed. Messages from driver and library errors
   can echo a connection string, a user or a key: is any such message printed or logged as it is?
5. **Cost and limits:** loops over outside calls, missing timeouts, retries without a cap,
   anything that grows with users or data and could pass the budget. Work that
   grows with the repository, the data or the test suite (parsing files on every request,
   scanning folders, reading every row) needs a cache or a test of its cost: it gets slower
   with every change until something times out.
6. **Running twice:** if this runs twice, or two copies run at once, does anything happen
   twice that should happen once? Is one connection or client shared by threads without a lock
   (one thread's commit ends another's transaction, and updates are lost)? After a dropped connection
   (a database that closes idle connections), does the next call reconnect, and is the original error
   kept instead of one raised by the cleanup?
7. **Agents** (when the change adds or changes a model's tools or rules): is every rule the
   agent card marks as enforced in code really enforced in code, with a test that
   fails without it? Does who is acting come from the session, never from a tool input? Does a confirmed
   proposal run at most once, from the stored record, never from the model's text?
8. **Clarity:** names, dead code, duplication, comments that no longer match the code.

## Report

```
Must fix:
- <file:line> <problem> <why it matters> <a fix>
Should fix:
- <file:line> <problem> <a fix>
Note:
- <file:line> <minor point>
Tests run: <command and summary line>
Could not verify: <a requirement or behaviour you could not check from the diff, and why>, or "none"
```

Write "none" under a heading with no findings. Must fix means it would cause a wrong result,
a failure, a leak or a cost overrun. Should fix means it makes the code harder to keep
correct. Everything else is a note.
