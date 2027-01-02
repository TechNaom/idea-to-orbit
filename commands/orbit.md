---
description: Show where this product is in Idea to Orbit and continue with the next stage.
argument-hint: "[stage name, 'status' or 'board']"
---

# /orbit

You are running Idea to Orbit for the product in the current repository.

1. Read `docs/orbit/STATE.md`.
   - If it does not exist and the repository is empty or has no product code, this is a new
     product. Create `docs/orbit/` and `STATE.md` from the ignite skill's
     `templates/state.md`, then start the **ignite** stage.
   - If it does not exist but the repository already has code, this is an existing product.
     Do not start from a blank page: follow the ignite skill's **Existing product** steps,
     which catch the documents up from the code.
2. If the argument is `status`, or empty and the current stage is waiting for approval,
   show a short status and stop:
   - the product name and the current stage
   - its status, and what is waiting for the owner
   - each gate: hash every document it approved again (`git hash-object <file>`); one whose
     hash no longer matches the one recorded in **Gates** reads **changed since approval**,
     not approved, until the owner confirms it again
   - the work in flight (each lane and its step)
   - open questions
   - what waits for the owner, in one list: gates without a yes, guard blocks in
     `docs/orbit/approvals.md`, and agent roles stopped by their budget (`budgets.py status`)
   - the Settings, in one line (code host, work branch, builders, profile)
   - the next stage
   If the argument is `board`, make the team view: run `python board.py` from the product's root,
   using the copy in the build skill's folder (`${CLAUDE_PLUGIN_ROOT}/skills/build` with the plugin,
   `~/.claude/skills/build` after the install script). It writes `docs/orbit/board.html`: stage and gates,
   the agents and the cards each holds, cards by column, budgets, what waits for the owner's yes, recent
   journal rows and the last snapshot. Tell the owner the path. It only reads the product's files.
3. If the argument names a stage (ignite, blueprint, assemble, build, test-flight, launch,
   orbit), run that stage's skill (the orbit stage's skill is **keep-running**, so it does not
   clash with this command). Refuse to start a stage whose previous stage is not
   `approved` in `STATE.md`, or reads changed since approval, and say which gate is open.
4. If the owner asks for a feature, a fix or a hotfix on a product that is past Build, or says
   an approved requirement or decision is no longer true, use a
   **lane** (below) instead of moving the whole product back a stage. A request to add,
   improve, "ramp up", "catch up with" or "make it like" another product or design is a
   **feature** lane: start with its ignite (the ignite skill, "A feature lane"), never with a
   list of build steps.
5. Otherwise continue the current stage, or start the next one if the current one is
   approved.

Stage order: ignite → blueprint → assemble → build → test-flight → launch → orbit.

## Lanes

A product is often live while new work goes on. A lane runs one piece of work through the
same rules with only the steps it needs, beside the product's stage. Record each one under
**In flight** in `STATE.md`, with its lane and current step, and in `JOURNAL.md` when done.

| Lane | For | Steps | Gate |
|---|---|---|---|
| Feature | New behaviour | A short ignite for the feature only (problem, requirement IDs, acceptance checks, out of scope); a blueprint note or ADR if the design changes; cards and a cold read; the build loop with both checks; the test-flight lines it touches; then the launch steps it touches | The owner's yes on the feature's requirements, then before it goes live |
| Fix | A bug, not urgent | The debug skill to a known cause; a failing test for the cause; the build loop with both checks; then release it: the launch steps it touches (Promotion, backup tag, smoke test) | The owner's yes before it reaches the live product |
| Hotfix | Users affected now | Stabilise first (roll back to the last known good tag); then the fix lane; then an RCA | The owner's yes before touching the live product, and the RCA |
| Correction | An approved requirement or decision no longer matches what the owner decided or what is built | Record it under **Scope changes** in the PRD: old text → new text, the owner's words and the date. The requirement keeps its ID (only a widening adds new IDs). Then the sweep (below). Code the new text changes goes through a fix or feature lane | The owner's yes on the new text |

**The sweep.** After any scope change or correction, search every document and page of the
product for the requirement ID and for the old fact's key words: the docs folder, the README,
published pages, and sales or release documents (a pitch, a press release and FAQ, a status
page). Fix each one, or list it as an open item in `STATE.md`. A published page that others
have seen is listed, and republished only on the owner's yes. A correction that changed one
file is not done until the sweep is.

When a feature lane is built in steps, the end of each step is a milestone end: run the build
skill's "At the end of each milestone" (the branch check, the learn skill, a short status to the
owner) before the next step starts.

Several lanes can be in flight at once when they change different files, as with parallel
tasks. The rules do not change in a lane: test first, cause before fix, evidence before
claims, and the owner's yes.

## Spikes

Exploring before a gate (does this library run here, what does this effect look like) is
allowed as a **spike**: the owner agrees to it, it is labelled as a spike, it lives on a local
branch or a scratch folder, it is never merged, and what it taught goes into an ADR. Record it
as a Skipped rule row in `JOURNAL.md`. Concept pages and mockups shown to the owner are not
spikes; code in the product's repository is.

## Pace

The **Pace** setting in `STATE.md` says how the owner wants the gates run. `ask at every gate`
is the default. When the owner gives a standing yes ("no need to stop"), record their words
and the date as `run on`; that recorded yes is the explicit yes for the gates it covers. It
never covers: a new vendor, account or bill, a change to the live product, or the owner's UAT;
those still stop and ask. Show the owner each gate's summary anyway, so a standing yes is not
a blind one.

Inside every stage and lane, use the helper skills: **review** before any change is merged,
**debug** when something fails, **verify** before any status you report, **golden-set** when the
product answers with a model, **long-job** for work of more than about five minutes, **hand-over** when the
same work comes again, **publish** before anything goes out in public, and **learn** at the end of a
milestone or after an incident.

Never mark a gate approved without an explicit yes from the owner in this conversation, or a
standing yes recorded under **Pace** that covers that gate.

Arguments: $ARGUMENTS
