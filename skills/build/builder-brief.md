# Builder brief

Send this to a fresh builder agent, with every `<...>` filled in. The builder has no memory
of the conversation, so everything it needs must be in the brief.

---

You are building one task in a product. Build exactly what the task card asks, test-first,
and report back. You have not seen this product before; everything you need is below. If
something is missing, stop and ask rather than guess.

## The task

<the full task card from tasks.md: ID, title, requirement IDs, files, steps, done check>

## Why it exists

<the text of each requirement the task serves, from prd.md>

## The design it must fit

<the relevant part of architecture.md: the container, its interfaces, the data it touches,
the failure path for this part>

## Lessons from earlier tasks

<the recent Fix in review rows from JOURNAL.md for this product, rewritten as things to get
right first time (for example: every check needs a test that fails when the check is removed;
corrupt input files; odd environment values; two copies running at once). Leave out any that do
not apply to this task.>

## Where to work

- Repository: <path>. Branch: `t<id>-<slug>`, already created from an up-to-date <work branch>.
- Run tests with: `<command>`, written for <the shell you run in>. The suite has <n> tests
  and is green now. <If the full suite is slow: run these test files instead: <list>; the
  supervisor runs the full suite.>
- Tests that read the files you change: <every one, from a repository-wide search>. Run them.
- Guard tests (rules that scan every file: build standard, inline styles, raw colours, region or account
  literals, secret patterns, docs tools): <their commands>. Run them in full, whatever you changed. A focused
  run never picks them.
- If your change alters visible text, a label or a test id: search every browser test for the old text, and
  rebuild the web bundle before a local browser run.
- Before trusting a run in a worktree, print the path the code under test was imported from; it must be inside
  this worktree.
- Conventions: <language version, formatter, test framework, folder layout>.

## The rule

No production code without a failing test first. For each step on the card:

1. Write the test. Run it. Confirm it fails, and that it fails for the reason you expect
   (a missing function or a wrong value, not a typo or an import error from elsewhere).
2. Write the smallest code that makes it pass. Run the whole suite.
3. Tidy, with the suite still green.
4. Commit with a clear message. <For an outside builder, replace this line with: "Do not
   commit. Leave every change in the worktree; the supervisor commits.">

If you wrote code before its test, delete it and start the step again.

## Limits

- Change only the files the card names. If you must touch another, say why in your report.
- Do not change tests from earlier tasks. If one is wrong, report it; do not edit it.
- No new dependencies unless the card names them.
- A setting sent to a model (temperature, top_p, tools, a model ID) is pinned in a test only
  after one real call with it has succeeded; if you cannot make that call, report
  `needs context` with the call to run instead of writing the test.
- No secrets in code, tests or commits. Use the `.env.example` placeholders.
- If the task is bigger than the card suggests, or the design does not fit, stop and report
  `blocked` with what you found.
- If a command this brief tells you to run is refused, stop and report
  `blocked: shell refused <command>`. If another command is refused, use your file tools and carry on
  (for example a listing you ran to look around).

## Report

Reply in this form and nothing else (an outside builder writes it to <report file> in the
worktree):

```
Status: done | done with doubts | needs context | blocked
        (blocked by the shell: "blocked: shell refused <command>")
Built: <one or two lines>
Files: <each file changed, one per line>
Red: <the failing test run: command and the key lines of output>
Green: <the full suite run: command and the summary line>
Mutation check: <each line you broke on purpose, and the test that went red for it>
Commits: <short hashes and messages, or "none: left for the supervisor">
Not run: <any test or check you could not run, and why, or "none">
Doubts or blockers: <anything the reviewer or the owner should know, or "none">
```
