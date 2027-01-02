---
name: verify
description: "Idea to Orbit helper. Use before saying, writing or posting that anything is done, fixed, passing, green, deployed or working: a status update, a team or channel message, a gate summary, a pull request description, \"tell them all tests pass\". Evidence before claims: run the command that proves it in this session, read its full output and quote it. When the full suite is slow, the proof is the affected tests found by a repository-wide search for every test that reads a changed file, plus CI green for that exact commit; a claim waits for those."
---

# Verify: evidence before claims

Goal: the owner can trust every status line without checking it, because each one comes
with the evidence that proves it.

## The rule

**No claim without fresh evidence.** "Fresh" means from a command run in this session, after
the last change, with its output read in full. Memory, an earlier run, another agent's
report and "it should work" are not evidence.

## Steps, before any claim

1. **Name the claim.** "The tests pass." "The bug is fixed." "The email was delivered."
2. **Name the proof.** The one command or check that would show the claim is false if it
   were. See the table below.
3. **Run it now,** after the last change.
4. **Read all of the output:** the summary line, the exit code, skipped tests, warnings.
   A skipped test is not a pass: tests that need a database, a GPU or a key skip locally, so the
   claim waits for a CI log that shows them run (list skips with `pytest -rs`, and expect none
   for the backend the change touched).
5. **Say what it shows,** with the key lines quoted. If it shows less than the claim, make
   the smaller claim: "12 of 13 pass; one is skipped because ...".

| Claim | Proof | Not proof |
|---|---|---|
| Tests pass | The full suite run now, its summary line and exit code | A run before the last edit; one test file; a builder's report |
| Bug fixed | The test that reproduced it, red before and green now | "The error stopped showing" |
| Task done | The card's done check, run now | All the steps were followed |
| Build or CI green | The CI run for this exact commit | Green on the previous commit |
| Deployed | The live version or commit, read from the running product | The deploy command finished |
| Checked on the live product | First the version read from the running product is the commit you mean to check, then the check | A check started right after the push, which tests the old version |
| Delivered | The result seen where the user sees it: the email in the inbox, the post on the page | The send call returned 200 |
| Requirement met | Its acceptance check from the PRD, run now | The code that should meet it exists |
| Feature built, live or done (in a report, PRD, status page or release document) | The route, handler or job that does it, read in the code now, and a test that runs it, green now | The task list says done |
| Gate approved | The owner's yes, in this conversation, for exactly this version: write its commit or file hash beside the yes. A rebuilt file needs a new yes | The owner seemed happy; a yes to the version before |
| Sound, film, picture or print is good | A named person listened or looked, and their words are quoted. Film: also the moving parts, several pictures a second where something lies on top of something that moves | A score from a checking tool ("all words heard right") |
| The new product does all that the old one did | `parity.md` filled from the old screens, with no row "missing" or "ask" | "I compared them" |
| A pipeline, CI job or background task passed or failed | Its final state (success, failed, canceled), read after it ended; until then, say "still pending" or "still running" and keep following it | The job was started, or it was pending when the watcher stopped |

## Reading a CI run

A green pipeline is not a green result. Read every job, including those allowed to fail: a job allowed to fail
can hold the only red test in the run. Then sort each failure before acting on it:

- **The runner:** the log says the disk is full, a worker crashed, or a browser could not be downloaded; or
  unrelated tests in several files time out on the same page load; or the same test passes on the next commit.
  Re-run the job once, record the row, and fix the runner's load or cleanup if it repeats.
- **The change:** the failing test runs code you changed, or a rule that scans every file. Fix it. Do not call
  it a flake.
- **Unknown:** run that test on the base branch at the same time, then alone, then in the suite's order. A test
  that fails only after another one ran is a shared-state bug, not the runner.

Read a failing checker (an audit, a judge, a guard) before blaming the thing it checks: in one run set, most
audit failures were the audit's own gaps. A failure of the same eval cases twice is a cause to find, not variance.

## Status from code

A status claim about a feature needs code evidence from this session, feature by feature: the
route, handler or job that does it, and a test that runs it. The task list is the plan, not the
product. A handler that returns a placeholder (`sent: False`, a `TODO`, a stub) is **not built**,
whatever the task list says; quote the line. A feature you could not check is "not checked",
never "built".

## A slow suite

When the full suite takes longer than about 15 minutes (the **Full suite** setting in
`STATE.md`), running it after every task stops the work. Then, for a change, the proof of
"tests pass" is all three:

1. **The affected tests, run now:** the tests for the changed code, plus every test that
   imports, loads or asserts on a changed file, found by searching the **whole repository**
   (code, CI, infrastructure and deploy folders), not only the folders you expect. Name the
   search you ran.
2. **The full suite in CI for this exact commit,** green, before anything is released or
   promoted. Read the CI result; a pushed commit is not a passed one.
3. **The full suite run yourself** before a milestone's branch check and before test flight.

Say which of these you have. "The affected tests pass; CI for <commit> is still running" is
an honest status; "tests pass" is not, until CI is green.

## Words to avoid without proof

"Should work", "probably", "seems to", "I think it's fixed", "done" (without the done check),
"all good". When you notice one of these in your own reply, run the check or remove the
claim.

## Red flags: stop if you think

| Thought | What to do instead |
|---|---|
| "They said 'sure, proceed', so they agree with all my points." | A reply that can mean continue or agree is asked once: "Agree with the points, or just move on?" Until then, record the item as not reviewed. |
| "I'll say the notes are saved; I'm about to write them." | Write them, read the tool's result, then say saved. Saved, sent, posted and recorded are claims like any other. |
| "I ran it a minute ago." | Was that before the last change? Run it again. |
| "The agent reported that it passes." | Run it yourself and read the output. |
| "The task list says done." | Open the route, handler or job, and run its test. A placeholder or a stub is not built. |
| "I started the job; it will be fine." | A started or pending job is not a result. Follow it to its final state, read its log, and report what it said. If your watcher stops first, say the job is still pending and check again. |
| "It's a tiny change, it can't have broken anything." | Run the full suite. That is what it is for. |
| "The command succeeded, so it worked." | Succeeded means it exited. Check that it did the job. |
| "I'll say it's done and check after." | Check, then say. |
| "I can't run that check here." | Say exactly that, and what is unproven. Never fill the gap with a guess. |
| "I ran the tests in the folders this change touches." | Search the whole repository for tests that read the changed files. A config change breaks tests in folders nobody expected. |
| "I pushed it, let me try it on the live site." | Read the running version first. Until it matches the commit, every result is about the old code, and the next push waits for this deploy to finish. |
| "CI will run the rest." | Then the claim waits for CI. Say "pushed, CI running", not "passing". |
| "The build exited 0." | Check its artifact exists and is fresh (delete it before the build, or compare times), and never send build output to `/dev/null`. A build that fails quietly leaves the old artifact, and every later check passes on it. |
| "The pipeline is green." | Green can hide a job allowed to fail. Open each one, and say which jobs ran and what each said. |
| "That job failed once and passed on re-run; it's a flake." | Only if the log shows the runner (disk, crash, load) or the test passes on the base branch too. Otherwise it is order or shared state. Write the row either way. |
| "CI is green, so the report is there." | Open the artifact or output the done check names. An upload told to ignore missing files turns an empty report green: make it fail when no files are found. |
| "There is no failure in the log, so it passed." | The log may not exist yet. Gate a merge on what the tool says about the run itself: completed, successful, and on the exact commit being merged. Anything else means not merging. |
| "All the tests pass, so the screen is done." | For anything people see, open a picture of it at every size and look. Tests pass on things that are invisible, too small, off the edge or in the wrong place. Then write the test that would have caught it. |
| "The automatic edit ran and all the tests are green." | Read the diff of the data itself. A quick edit can overwrite a name that no test reads. |
| "The list shows records, so it works." | Count them against the source. A choice list that loads only the first page looks right with sample data and hides most of the real records. |
| "The numbers on the invoice are right." | Open the print, the file or the email as the person who receives it sees it. Right numbers in crooked boxes still look wrong. |
| "All the generated pages are there and open." | Compare them with each other and follow their links. A page can open under the right title and hold the text of another one. |
| "That entry looks wrong, I'll correct it." | Check it at its source first, the way you would check your own claim. A confident correction of a true fact is a new error. |
| "The estimate tool gave a total, so that is the cost." | Check each large line against the price list with the dimension that sets its price (the model, tier or edition) and against a real bill. A tool line that carries no such field can be priced as a different product that shares its usage code. |
| "The document says the cost per unit was measured." | Label every figure as measured or budgeted, with its source. A budget kept above a measurement says by how much and why; a figure nobody measured is an assumption, and says so. |
