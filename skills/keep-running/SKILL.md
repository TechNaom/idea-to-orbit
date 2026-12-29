---
name: keep-running
description: "Idea to Orbit stage 7. Keep a live product running: a health check on its own clock, alerts that reach the owner, self-healing retries within limits, a cost report, and a root cause analysis with a fix for every incident. Use after launch is approved, when a live product fails, or when the owner asks how a product is doing."
---

# Orbit: keep it running

Goal: the owner hears about problems before users do, small failures fix themselves within
safe limits, and every real incident leaves the product stronger.

## Inputs

The live product, `docs/orbit/deploy-plan.md` and `architecture.md`. Launch must be
`approved` in `STATE.md`.

## Set up (once)

Write `docs/orbit/runbook.md` from `templates/runbook.md` and build these as tasks:

1. **Health check on its own clock.** A scheduled check, on a different trigger from the
   product itself, that asks "did it do its job?", not only "is it up?". A job that never
   started cannot report itself, so the watcher must not share its trigger.
   Fallbacks are counted: each fallback the product takes (a second provider, a cheaper
   path, a default) is logged with its reason, and the health check reports how often each
   one ran. A fallback that served every run for a day is an alert, because
   the main path may never have worked: the answers kept coming, so nobody noticed.
2. **Alerts** go to the owner as issues on the **Code host** (or the owner's chosen
   channel), one per problem per day, never a flood. Each alert says what failed, since
   when, and the first thing to check.
3. **Self-healing within limits.** When a run fails, retry it automatically, with a
   different input or a fallback provider where the failure calls for it, but with a hard
   cap on attempts and on spend. It must never do the same job twice (check before acting),
   and it stops and alerts the owner when the cap is reached.
4. **Cost report** on a schedule: spend so far this month against the cap, and anything
   unusual. Put value next to spend: the runs completed correctly (accepted the first time),
   the cost per correctly completed run, and the worst 5% of runs this month (N15).
5. **Quality drift** (when the product calls a model): a model can get worse without any
   single run failing, for example when a provider updates it behind the same name. Record
   each run's quality scores, and once a week compare the rolling average of the last 7 days
   with the 4 weeks before. Alert the owner when it falls by more than a set margin (start
   with 0.3 on a 1-5 scale), or when the eval bar's pass rate drops, and rerun the eval suite and the golden set (golden-set skill, with `--compare`; also on its own weekly schedule)
   against the model; name the pinned model version where the provider offers one, so a
   change shows up as a version change instead of a silent one.
6. **Last known good.** After every healthy release, tag it, so a rollback always has a
   target.

## When something fails

1. Stabilise first: if users are affected and a fix is not quick, roll back to the last
   known good tag.
2. Open `docs/orbit/rca/<YYYY-MM-DD>-<slug>.md` from `templates/rca.md`.
3. Find the root cause with the debug skill: reproduce it, read the evidence (logs, runs,
   traces, metrics), and test one idea at a time. Ask "why" until the answer is something
   you can change.
4. Fix it test-first, through the build loop with both checks: a test that reproduces the
   failure, then the fix. Add a check so the same failure is caught earlier next time.
5. Tell the owner: what happened, the impact, the root cause, the fix, and what now
   prevents it. Add a Roadblock row to `JOURNAL.md` that links the RCA.
6. Update `docs/orbit/risks.md` (the risk register): mark the risk **happened** with a link
   to the RCA, or add it if nobody had listed it, with an owner and the new check.

Ask the owner before any fix to a part of a live product that is working.

## New work on a live product

A bug report, a feature request or an urgent failure on a live product runs in a **lane**
(see `/orbit`, Lanes): **fix** (debug to a known cause, a failing test, the build loop with
both checks, then release it), **feature** (a short ignite for the feature, cards, build,
release) or **hotfix** (stabilise first, then the fix lane, then an RCA). List it under
**In flight** in `STATE.md`. Never patch the live product directly.

For the cause of an incident, use the `incident-investigator` agent. Give it only the symptom,
the logs and how to reproduce it, never your guess at the cause: it forms its own, and a
second opinion that starts from yours is not one.

## Retiring a product or an agent

Switching something off is a change to a live product, with the owner's yes. Write
`docs/orbit/retire-<name>.md` from `templates/retire-plan.md`: tell the users, take a backup
tag, decide each data store (keep, export or delete), then switch off in order (triggers,
running work, keys and accounts, paid resources, code and docs) and prove it is off (no runs,
no charge on the next bill, revoked keys fail). Mark its agent cards `retired` and close its
risks.

## Red flags: stop if you think

| Thought | What to do instead |
|---|---|
| "The product can report its own failures." | A job that never started reports nothing. The watcher runs on its own clock. |
| "Retry until it works." | Every retry has a cap on attempts and on spend, then it alerts the owner. |
| "Just run it again, it was a blip." | Check first that it did not already do the job, so nothing happens twice. |
| "It's fixed, no need for a root cause." | Every incident gets an RCA, a test that reproduces it, and a check that catches it earlier. |
| "The run was green, so it worked." | Green that delivered nothing is a failure. Check the result where the user sees it. |
| "I'll quickly patch the live product." | Ask the owner first. Fixes go through the build loop, test first. |
| "Just delete it, nobody uses it." | Retire it with the plan: users told, backup tag, data decided, keys revoked, proven off. |

## Gate

Orbit has no final gate: it runs for as long as the product is live. Its setup is done when:
- [ ] The health check, alerts, self-healing, cost report and last-known-good tag work, each
  proven by a deliberate test failure.
- [ ] `runbook.md` says how to check, heal, roll back and pause the product.

Show the owner the runbook and the results of the test failures, and ask for approval.
Record an explicit yes in `STATE.md`. Afterwards, whenever the owner asks how the product is
doing, report its health, incidents and spend since the last report.
