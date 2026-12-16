---
name: assemble
description: "Idea to Orbit stage 3. Break an approved architecture into small, ordered, testable tasks, each traced to requirements, with a test and a done check, and create them as issues on the code host (GitHub or GitLab). Use after blueprint is approved, or when the owner asks for a task breakdown or a build plan."
---

# Assemble: the task breakdown

Goal: a build plan where every task is small enough to finish and verify in one sitting, and
nothing in the PRD is left without a task.

## Inputs

The approved `docs/orbit/architecture.md` and `docs/orbit/prd.md`. Blueprint must be
`approved` in `STATE.md`, and each document's hash must still match the one recorded with the
approval; one that does not reads **changed since approval** until the owner confirms it.
Every ADR that adds a new vendor, paid service, account or change of where the product runs
must also have its own yes recorded in `STATE.md`; if one does not, stop and ask the owner
before writing any task.

## Steps

1. Split the work into **milestones** that each leave the product working, for example:
   skeleton deployed, first real flow, all must-have requirements, hardening.
2. Inside each milestone, write **tasks** using `templates/tasks.md`. Each task has:
   - an ID (T1, T2, ...) and a short title
   - the requirement IDs it serves
   - the test that proves it (written before the code, in the build stage)
   - a done check anyone can run
   - its dependencies (task IDs)
   - a size: S (under an hour), M (a few hours). Split anything bigger.
   - a **Status** column, `todo` to begin with; the build stage moves it to `in review`, `blocked` or
     `done`. The team view reads it.
3. Put the first tasks in this order: repository and CI (and, once the tests exist, the
   **Fast tests** and **Full suite** settings in `STATE.md`), budget guard and `.env.example`,
   a walking skeleton deployed end to end, then features. Operations tasks (health check,
   alerts, backup tag, rollback) belong in the plan, not after it. **For a feature lane** on a
   product that is already live, "deployed end to end" means the **promotion environment** (a
   branch preview or staging), never production; keep each standard first task or mark it
   "not needed" with the reason (nothing billed, no secrets), as the PRD does for NFRs.
4. Write a **task card** for every task in the first milestone (see below). Cards for later
   milestones are written when each milestone starts, using what the earlier ones taught.
5. Check coverage: every requirement ID maps to at least one task. Every number, limit, cap or
   timing in the PRD or the architecture (a maximum, a retry count, a size limit, a timeout)
   maps to an acceptance check on a task that tries the limit and one past it. List any gaps.
6. Write `docs/orbit/tasks.md`.
7. **Cold read.** Send the first milestone's cards to a fresh agent with the review skill's
   `cold-read.md`, and to the `card-checker` agent (small, acceptance checks, a failing test
   first, negative cases). Answer every question it ranks as important by fixing the card, not by
   explaining it to the agent; a builder will have the same question. Point the reader at the
   **real code** each card names (data files, config, the gate scripts, the bundler) as well as
   the documents: a card's guesses hide where it meets existing code. A limit with no
   acceptance check is a gap the reader reports. Run it again if more than a few cards changed.
8. After the gate passes, create one issue per task on the **Code host** in `STATE.md`
   (`gh issue create` on GitHub, `glab issue create` on GitLab), labelled with its
   milestone, with the test and done check in the body. Record the issue numbers in
   `tasks.md`. Ask before creating issues in a repository the owner has not named.

## Task cards

A task card is what a builder needs to do the task without guessing, and without having seen
the conversation. Write it as if for a capable developer who has never seen this product.

Each card has:

- **Files:** every file to create or change, with its full path, and the test file.
- **Steps:** small steps of a few minutes each, in order. Each step says what to write, the
  exact command to run, and the expected output: the failing test first, then the pass.
- **Interfaces:** the exact names, arguments and return values the task adds or uses, so
  tasks built by different agents fit together.
- **Done check:** the command that proves the task is done, and what it prints.
- **Watch out:** the edge cases and failure paths from `architecture.md` that apply here.
  When the task hands its code a credential (a key, a token, a presigned URL), list every place
  a library may echo it: exception text (HTTP clients put the URL in their errors), library
  logs at INFO, tracebacks, output files. The card then asks for a leak test through the
  program's entry point that puts the credential in a failing step and asserts it appears in
  none of those places.
- **Tests that read these files:** every existing test that imports, loads or asserts on a
  file the card changes, found by searching the whole repository. Changing a config file
  breaks tests in folders nobody expected.

Cards for some kinds of task carry one more test:

- **A screen or a UI change:** a browser test from the screen list in `architecture.md`
  (the screen opens for each allowed role, refuses the others, and its key controls work),
  in the product's browser test framework, never a one-off script.
- **A model call:** an eval case with its bar, beside the unit tests, and the guardrail check
  in code with its own failing test.
- **A CI change:** a test that reads the CI file and fails if the change is undone.

Write commands for the shell the builder runs in (see **Builders** in `STATE.md`). On
Windows under Git Bash, use forward slashes: backslashes are eaten.

Invented names in examples, fixtures and test data (a client, a company, a person, a
domain) must not belong to anyone real: search the web for each one before it goes on a card,
and pick another if it matches or comes close to a real one, above all in a public repository.

Use real names, never placeholders such as "add error handling" or "write tests for the
above". If a step cannot be written precisely, the design is not finished: go back to the
blueprint for that part, or ask the owner.

## Red flags: stop if you think

| Thought | What to do instead |
|---|---|
| "This task is big but it's all one thing." | Bigger than M means split it. A task you cannot check in one sitting hides problems. |
| "The builder will work out the details." | The card names the files, the steps, the commands and the expected output. |
| "Tests can be a task at the end." | Every task carries its own test, written first. |
| "Monitoring and rollback come after launch." | Health check, alerts, backup tag and rollback are tasks in the plan. |
| "The first milestone can just be setup." | The first milestone ends with something deployed and working end to end. |
| "The cards are clear, a cold read is overkill." | You wrote them; you read what you meant. A fresh agent finds the guesses in minutes. |
| "The UI task is tested by its unit tests." | A screen needs a browser test for each role, from the screen list. |
| "The limit is in the design; the code will follow it." | A limit nobody tests is a sentence, not a feature. Give it an acceptance check on a task (the limit passes, one past it is refused), or list it as a gap. |
| "I'll write cards for every task now." | Cards for the next milestone only. Later cards are written when that milestone starts, using what was learned. |
| "This tool works like this; I'll note it in Watch out." | A watch-out about how a tool or platform behaves is checked with one real run, or written as an assumption the builder must check first. A guessed watch-out sends the builder the wrong way. |
| "The animation is just decoration, it needs no requirement." | A card for anything that moves says: a pause control when it runs over five seconds, still under reduced motion, stopped off screen and in a hidden tab, never three flashes a second, no loss of contrast, and what the visitor understands because of it. Each one has a test. |

## Gate

Exit list:
- [ ] Every requirement ID has at least one task.
- [ ] Every number, limit, cap or timing in the PRD and the architecture has an acceptance check
  on a task.
- [ ] Every task has a test, a done check, dependencies and a size of S or M.
- [ ] Every task in the first milestone has a card with files, steps, commands and expected
  output.
- [ ] The first milestone ends with something deployed and working end to end.
- [ ] Budget guard, CI and operations tasks are in the plan.
- [ ] The cold read's important questions are answered on the cards.
- [ ] Every UI task has a browser test and every model-call task an eval case.

Show the owner the milestones, the task count per milestone and any coverage gaps, and ask
for approval. Record an explicit yes in `STATE.md`, create the issues, and say that
**build** is next.
