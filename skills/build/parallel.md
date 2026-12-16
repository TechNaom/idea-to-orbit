# Building tasks in parallel

Parallel builds save time when a milestone has several tasks that do not depend on each
other. They cost more and are harder to review, so use them only when they clearly help.

## When tasks can run in parallel

All of these must hold:

- Neither task depends on the other in `tasks.md`.
- They change different files. Two tasks that both edit the same module, the same config
  file or the same migration folder run one after the other.
- They do not both change shared state while their tests run: the same database, queue,
  bucket or port.
- Each has its own complete task card.

If you are unsure about any of these, run the tasks one after the other.

Keep it to three tasks at once. More than that and the checks and merges become the
bottleneck.

## One claim per card

Before an agent starts a card, it claims it: `python checkout.py claim <card-id> --agent <name>`.
The claim is one atomic step, so if two agents ask for the same card at the same moment, one is
refused. Give each agent a name of its own (`builder`, `builder-2`). A refusal means: do not start
that card. The holder releases it when its branch is merged or dropped
(`python checkout.py release <card-id> --agent <name>`). A claim older than eight hours (set
`ORBIT_CHECKOUT_HOURS` or pass `--hours`) is stale and the next claim takes it over. The owner can
free any card with `--force`. `python checkout.py list` shows who holds what.

## One worktree per task

A worktree is a second checkout of the same repository in another folder, on its own branch.
Each builder works in its own worktree, so they never overwrite each other's files.

```bash
git fetch origin
git worktree add ../<repo>-t5 -b t5-new-issues origin/<work branch>
git worktree add ../<repo>-t6 -b t6-failed-runs origin/<work branch>
git worktree list
```

In each new worktree, install dependencies and run the full suite before building. A
worktree that is not green at the start cannot be trusted at the end.

Add the worktree folders to `.gitignore` if they live inside the repository, so they are
never committed.

## The run

1. Check each role's budget (`python budgets.py check builder`); a role at 100 percent is not
   dispatched. Claim each card. Brief one builder per task from `builder-brief.md`, each with its
   own worktree path.
2. Start them together.
3. As each one reports, run its task check and code check as usual. Checks for different
   tasks may also run at the same time.
4. Merge one at a time. After each merge, rebase the next branch on the updated work branch
   and run the full suite again before merging it. A clean merge does not mean the code works together.
5. When all are merged, remove the worktrees:

```bash
git worktree remove ../<repo>-t5
git worktree remove ../<repo>-t6
git worktree prune
```

## Parallel investigation

The same idea works for finding out, not only for building: when several independent
failures appear at once (three unrelated tests in three different modules), one fresh agent
per failure can investigate at the same time. Each gets one failure, its output and the
files involved, and reports a cause with evidence. Fixes still go through the normal loop.

## Red flags: stop if you think

| Thought | What to do instead |
|---|---|
| "They touch the same file, but different parts of it." | Run them one after the other. Merge conflicts cost more than the time saved. |
| "Both branches are green, so merging both is safe." | Rebase the second on the merged first and run the suite again. |
| "Two builders can share the card; they will split it." | One card, one holder. The second claim is refused; give the second builder another card. |
| "The budget is nearly out, but all three are almost done." | A role at 100 percent is not dispatched again. Ask the owner. |
| "Five at once will be five times faster." | Checks and merges will queue. Three at most. |
| "Each branch can push its own pipeline; the runner will cope." | A shared runner does not. Two browser suites on one small machine timed out in unrelated tests. Builders commit; one push runs one pipeline, and the heavy job gets a resource group so only one runs at a time. |
| "A test that writes big files can clean up when the session ends." | A killed or timed-out run never reaches that, and a parallel test controller may never run it. Clean up after each test and at exit, and delete stale folders at the start of the CI job. A full runner disk fails tests that have nothing wrong. |
| "Skip the checks for the parallel tasks, they were small." | Every task gets both checks, however it was built. |
