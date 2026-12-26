---
name: test-flight
description: "Idea to Orbit stage 5. The release gate: verify a built product before launch with tests against every requirement, failure and burst tests, a security and secrets check, a cost estimate and a rehearsed rollback, and record a go or no-go. Use after build is approved, or when the owner asks if a product is ready to release."
---

# Test flight: the release gate

Goal: an honest go or no-go before anything reaches real users, with evidence for every
claim and a list of what could not be tested.

## Inputs

The built product on the **Release branch** (`STATE.md` Settings), `prd.md`,
`architecture.md` and `tasks.md`. Build must be `approved` in `STATE.md`. If the work branch
is not the release branch, merge it into the release branch through a pull or merge request
first; the release commit is that merge.

## Steps

Fill in `docs/orbit/release.md` from `templates/release-checklist.md` as you go. The
`release-checker` agent can then read it, read-only, and say which lines have no evidence on
the release commit. It does not decide go; the owner does. Every line
needs evidence: a command and its output, a link to a CI run, or a screenshot.

1. **Requirements:** for each requirement ID, run its acceptance check. Pass or fail, with
   evidence.
2. **Tests:** the full suite and CI are green on the release commit.
   **CI that cannot fail:** list every CI job that is allowed to fail (`allow_failure`,
   `continue-on-error`, a manual job that nothing waits for). Each one either blocks the
   release, or has a written reason and an owner. A check that cannot fail the pipeline is
   not evidence; a security scan that is "reported only" is not a security check.
3. **End to end:** run the main flows against a production-like environment (a shadow or
   staging deploy that sends nothing to real users), with data shaped like the real thing
   (see the build skill's `good-tests.md`): more records than one page, a second entity of a
   different kind and real source documents, not only the demo records.
4. **Failure and load:** kill or block each outside dependency in turn and confirm the
   failure path in `architecture.md` really happens. Send a burst of requests and confirm
   limits, retries and timeouts hold.
5. **Security:** run the review skill's `security-check.md` with the `security-checker`
   agent, and paste its report into the release record as evidence: a secret scan of the diff
   and of the history; a dependency audit with the stack's own tool; and, for a web app, the
   short checklist (a login check on every route, input validated on the server, no secrets in
   client code, least-privilege cloud roles, logs without personal data). Also: every
   credential's expiry date known, with a warning set before it, and the dependency scan
   blocking in CI. A must-fix finding is a no-go. In the enterprise profile, also: the
   control mapping in `architecture.md` checked against what is built, no personal data or
   secrets in logs, and a passive security scan of the deployed staging site.
6. **AI** (when the product calls a model): the eval suite runs on the release commit
   against the live model and meets every bar in the PRD; guardrail checks are tested; AI
   spend is metered and inside its budget at the expected load. For every agent, test it
   against the OWASP Top 10 for LLM applications that apply: prompt injection (direct, and
   through documents, pages or tool results it reads), excessive agency (a tool or kind it
   should not have, an identity it can choose), sensitive information disclosure, improper
   output handling (its output reaching a query, a shell or a page unchecked) and
   unbounded consumption (loops, retries, spend). Also try: one user's memory reaching
   another user; a planted instruction in a retrieved document (it must be treated as data);
   a stale or untrusted source; and a task that would loop, which must stop at the step limit. Flip each agent's kill switch on staging and confirm it stops the
   agent at once, without a deploy. Each rule the agent card enforces in code is tried
   and must hold; one that fails is a no-go.
7. **Screens** (when the product has a UI): the browser tests cover every screen in the
   screen list for every role, plus accessibility and phone width. Give the owner a
   screen-by-screen checklist from the same list (each screen, each role, what to do, what
   they should see), and record what they found. A person finds what tests were never
   told to look for.
8. **Cost:** estimate the monthly cost at the expected load and at ten times that load.
   Both must fit the PRD's budget, or the owner must accept the risk in writing.
9. **Rollback:** rehearse it. Deploy the release to staging, roll back to the previous
   version, and confirm it works.
10. **How-to-use guide:** the product has a guide a beginner can follow, in the README or
   `docs/HOW-TO-USE.md`: install, a check that it works and what they should see, the first useful
   result, messages they may meet and what to do, how to update. Follow it yourself from a clean
   folder, typing only what it says, on each system it names, and fix it where it breaks. A
   guide nobody has followed is a draft. For a public repository on GitHub,
   [naom-chat-vscode-loop](https://github.com/TechNaom/naom-chat-vscode-loop) can run a guide's
   commands in a fresh folder and report each step. No passwords, keys or customer names in it.
11. **Not tested:** list what could not be tested and why. Never leave this empty without
   saying "nothing".
12. Decide: **go** only if every must-have requirement passes and nothing in the list above
   is red. Otherwise **no-go**, with what must change.

## Red flags: stop if you think

| Thought | What to do instead |
|---|---|
| "All the tests pass, so it's a go." | Tests are one line of the gate. Run every check on the list. |
| "We can't test failure paths without production." | Block the dependency in staging, or in a test, and watch what happens. |
| "Rollback is just redeploying the old version." | Rehearse it. An untested rollback fails when you need it. |
| "The README explains it, no need to try the guide." | Follow it from a clean folder. The step you do without thinking is the one that is missing. |
| "Nothing was left untested." | Write 'nothing' only after looking. Most releases have something. |
| "The owner needs this live tomorrow, mark it go." | Give the honest decision. The owner may accept a risk in writing; you never hide one. |
| "It's a small release, skip the cost check." | Small releases still add loops, retries and calls. Check the estimate. |
| "It's an internal tool, skip the security check." | Internal tools hold real data behind weak logins. Run the check; the owner may accept a risk in writing. |
| "We scanned the code, history is old news." | A secret deleted in a later commit is still in the history. Scan both. |
| "The security checker found nothing, so it's secure." | It lists what it did not check. Read that list. |
| "That scan is reported only, but it's green." | Green by luck is not a gate. Make it block, or write why it may not. |
| "The evals passed last week." | Run them on the release commit, against the live model. Models and prompts drift. |

## Gate

Exit list:
- [ ] Every requirement's acceptance check was run on the release commit, with evidence.
- [ ] The full suite and CI are green on the release commit; every CI job allowed to fail is
  blocking, or has a written reason and an owner.
- [ ] Each outside dependency was failed in turn, and a burst was sent; the failure paths held.
- [ ] The security check ran (`security-check.md`), its report is in the release record:
  no secrets in the diff or history, dependency audit clean or each finding explained, web
  checklist done; credential expiry dates and warnings set; dependency scan blocking. Enterprise: the control mapping checked against what is built.
- [ ] If the product calls a model: the evals passed every bar on the release commit.
- [ ] If the product has a UI: browser tests for every screen and role, and the owner's
  screen checklist done, with what they found recorded.
- [ ] The cost at the expected load and at ten times it fits the budget, or the owner
  accepted the risk in writing.
- [ ] Rollback rehearsed on staging.
- [ ] The how-to-use guide was followed from a clean folder on each system it names, and works.
- [ ] The not-tested list is filled in ("nothing" only after looking).

Show the owner the decision, the failures if any, the cost estimate and the not-tested list,
and ask for approval to launch. Record an explicit yes in `STATE.md` and say that **launch**
is next. A no-go sends the product back to build with new tasks in `tasks.md`.
