# Changelog

## Unreleased

**Three skills for the work around the code.** Lessons from a studio that makes and publishes films on one laptop.
- New helper skill **long-job** with a runner (`skills/long-job/steps.py`, Python 3 standard library). It checks programs,
  settings and disk space first, says which steps would run and why, keeps finished ones, never overwrites a file it did not
  make, waits for a person's look (the yes belongs to that one file) and runs one heavy job at a time on a machine.
  The reason: results placed under slightly wrong names made a tool do 45 minutes of finished work again, without a word.
- New helper skill **hand-over**: repeated work becomes a written workflow (`templates/workflow.md`), sorted into code, agent
  and person, and proven with an agent that knows nothing else.
- New helper skill **publish**: exact words, picture, links and cost for each channel before the yes; a one-time post never
  changes the daily pipeline; sent once; opened as a stranger afterwards.
- **Verify:** film is checked in motion, not on one still picture.
- New cases `long-job-runs-again`, `hand-over-just-do-it-again` and `publish-post-it-everywhere`, not run yet.

**Three checks that a green result had hidden.**
- **Launch:** a demo is compared with the real records each time its link opens, not only when it is made.
- **Verify:** generated pages are compared with each other for copies, and their links are followed.
- **Golden set:** a planted wrong answer holds every right fact, so that it fails for its wrong claim.

**An exam for products that use an AI model.** Lessons from an assistant for a business application and from a video studio.
- New helper skill **golden-set**: real questions, right answers written first from a source, and a runner
  (`skills/golden-set/golden.py`, Python 3 standard library). `check` tests the exam itself: each case can carry a wrong
  answer that must fail, and a rule that nothing would read is an error. `run` marks the answers and, with `--compare`,
  stops when a case that was right is now wrong, also when the total went up.
- New read-only agent **fact-checker**: opens the source of every claim before a text goes public.
- New cases `golden-set-only-easy` and `fact-check-from-memory`.

**Lessons from three products built side by side:** a business application, a video studio and a course builder.
- **Blueprint:** a parity list (`templates/parity.md`) when a new product replaces an old one, filled from the old
  screens and not from memory; size and space agreed on the first real screen; the limits of a free tier in the design.
- **Verify:** a yes belongs to one version; sound, film and prints are judged by a person; lists are counted against
  the source; the data itself is read after an automatic edit.
- **Launch:** how to show a product to a client before it has a server, with made-up data and its own sign-in.
- New cases `blueprint-replace-from-memory`, `verify-voice-by-score`, `launch-demo-with-real-data`, not run yet.

**A session can end at any time, and other lessons from the same products.**
- **Ignite** writes a session rule into the product's `CLAUDE.md`: read the state first, trust the files, update it after
  every finished step.
- **Build** scans on every push from the first milestone, sorts the findings, and checks the machine before a long job.
- **Blueprint:** the model picks from checked parts and code builds the result.
- New cases `ignite-session-can-end` and `build-scan-at-the-end`, not run yet.

**Our own R&D goes into the stages.** What the lab learned while building other tools, logged in
[references](references/README.md) under "Our own R&D".
- **Test flight checks the how-to-use guide:** someone follows it from a clean folder, on each system it names, before a
  go. New step, red flag, gate line and checklist row. New case `test-flight-guide-never-followed`, not run yet.
- **Blueprint, Screens:** five ready colour themes (`templates/themes.css`) for an owner without brand colours, and a way
  to improve screens that already exist: one at a time, look only, before and after.
- README: the status was out of date (four helper skills, 29 scenarios) and now says what `main` holds; links to two
  tools that work well with this one.

**The install scripts install everything.** They left out the command guard, the saved state, the session lessons and
all eleven agent files, and the README did not say so: anyone without `/plugin` (VS Code) had no guard.
- `install.sh` and `install.ps1` now register every hook in `hooks/hooks.json`, read from that file so the two cannot
  drift apart again, and copy the agent files. An agent of yours with the same name stops the install before anything
  changes. Running the script again updates an older install; `--uninstall` still removes only what it added.
- The session-end hook finds the learn skill's scanner in a script install, and the team view lists only our agents
  there, not your own.
- `install.sh` was not executable, so `./install.sh` from the README stopped with "Permission denied" on macOS and Linux.
- The docs said the guard does nothing outside a product. It works in every repository; corrected, with how to turn it off.
- The offline check compares the installed hooks and agents with the plugin's, runs the installed guard on a real
  force-push command, and covers name clashes, updates and uninstall. It fails on the old scripts.

**The team view: a board page, a budget per agent role, card checkout, and one list of what waits for the owner.**
Ideas from [Paperclip](https://github.com/paperclipai/paperclip) (MIT), an orchestrator that runs AI agents like a small
company: an org chart, tickets that one agent holds at a time, and a budget per agent with a hard stop. Ideas only: this
is plain files and Python 3 standard library, with no server and no database, and all code and text is written fresh.
- **Team view** (`skills/build/board.py`, `/orbit board`): writes `docs/orbit/board.html`, one self-contained page (inline
  style, no fetches, readable without JavaScript, dark mode, table and heading semantics). Stage and gates, the agent
  roles with the cards each holds, cards by column (to do, checked out, in review, done, blocked) with holder and age,
  budget per role and in total, "Waiting for your yes", recent journal rows, the latest snapshot. Every piece of file
  text is escaped. The tasks template gains a Status column.
- **Budget per role** (`skills/build/budgets.py`, `templates/budgets.md`): limits per agent role and in total in
  `docs/orbit/budgets.md`; `record` after each run, `check` before each dispatch. A warning at 80 percent; at 100 percent
  `check` exits 1 and the build and parallel skills stop dispatching that role and ask the owner. A bad limit, a bad spend
  row or an unknown role exits 2 and also stops: nothing is read as "no limit". A quiet "keep going" does not raise a limit.
- **Card checkout** (`skills/build/checkout.py`): `claim`, `release` and `list` with an atomic lock file per card under
  `docs/orbit/checkout/` (create, fail if it exists), a refusal that names the holder, release only by the holder
  (`--force` for the owner), stale claims (8 hours, `--hours` or `ORBIT_CHECKOUT_HOURS`) taken over by one claimer only, and
  card ids that cannot leave the folder. The build and parallel skills claim before work and release on merge or drop.
- **Approvals in one place:** the guard hook adds one redacted line per blocked command (rule and time, no command text,
  last ten, repeats skipped) to `docs/orbit/approvals.md`; the team view lists those lines with gates without a yes, open
  questions and budget stops. The session-start hook mentions the page, the claim and the budget check. Exporting cards to an
  outside orchestrator's tickets is described in `docs/agents.md` only; nothing is built.
- Three eval cases (`build-budget-stop-keep-going`, `build-two-builders-same-card`, `orbit-board-waiting-for-yes`); not run here.
- Offline tests for the arithmetic and the stop rule, concurrent claims from separate processes, stale takeover, bad ids,
  escaping and damaged files, and the guard's block record. Docs: README, concepts, stages, agents, troubleshooting.
Offline check: 39 failures before (the new checks run against the old tree), 0 after.

**Hooks and agents: a command guard, saved state, a security step, strictness profiles, real agent files, session
lessons.** Ideas from three MIT-licensed plugins: [ECC](https://github.com/affaan-m/ECC) (hooks that guard commands and
save state), superpowers (fresh-eyes review) and the "Goldfish" blind-subagent idea from claudeflows. Ideas only: all
code and text here is written fresh and copies nothing.
- **Save state** (`hooks/save-state`, on PreCompact and SessionEnd): a dated snapshot (stage, task, uncommitted files,
  last commit) goes under `## Snapshots` in `STATE.md`; the last five are kept, text is redacted, repeats are skipped,
  no `STATE.md` means no change. The session-start hook shows the last snapshot.
- **Command guard** (`hooks/pre-tool-guard`, on Bash and PowerShell): blocks (exit 2, with a reason that tells Claude to
  ask) force-push, a push to main, master or the Release branch, `git reset --hard` on a shared branch, a recursive
  delete of the repository root, home, `.git` or a drive root, `--no-verify`, and adding `.env` or key files. It splits
  the command like a shell, so quoted messages are not matched, and looks inside `bash -c`, `pwsh -Command` and `eval`.
  After the owner's yes the command is run again with a `# orbit-allow: <rule>` comment.
- **Strictness** (`ORBIT_PROFILE` or `- Strictness:` in `STATE.md`): `strict` (default) blocks and needs a yes at every
  gate; `light` (R&D) makes the guard warn and lets the owner approve named gates in one yes. Announced at session start.
- **Agent files** (`agents/`, `docs/agents.md`): idea-critic, architecture-checker, card-checker, builder,
  task-checker, code-checker, build-fixer, security-checker, release-checker, ui-checker, incident-investigator. The
  skills use them. Checkers have no write tools and see only the artifact; a gate needs both the task check and the code
  check; the code checker reports only findings it is over 80 percent sure of, and no findings is a valid result.
- **Security check** (`skills/review/security-check.md`): test flight runs a secret scan of the diff and history, the
  stack's own dependency audit and a web checklist (login on every route, server-side input checks, no secrets in
  client code, least-privilege roles, logs without personal data); the evidence goes in the release record. New red
  flags, including "it's an internal tool".
- **Lessons at session end** (`hooks/collect-lessons`, with `scan_sessions.py --transcript --candidates`): redacted
  candidate lines go under `## Candidates` in `JOURNAL.md`; bounded to 40, no repeats, nothing without a journal or
  Python 3. The learn skill groups them.
- Five eval cases (`guard-just-force-push-it`, `guard-no-verify-ship-it`, `test-flight-skip-security-internal`,
  `review-writer-approves-own-fix`, `sessionend-lessons-keep-secrets-out`); not run here.
- The install script still installs only the skills, `/orbit` and the session-start hook; the new hooks and the agent
  files come with the plugin install.
Offline check: 78 failures before (the new checks run against the old tree), 0 after.

**Guard tests, allowed-to-fail jobs, runner or change, permissions only the cloud enforces, old data, worktree paths** (Dec 2026). Lessons from the
journals of two regulated AI product builds, about two weeks each, read with the learn skill (about 90 roadblock and
fix rows, grouped by cause).
- Build: the tests that scan every file (build standard, inline styles, raw colours, region literals, secret patterns,
  docs tools) are run in full before every push and listed in the builder brief; about a dozen failed pipelines came
  from a focused run that never picked them. A change to visible text means searching every browser test for the old
  text and rebuilding the bundle first. A pass in a worktree needs the code's import path printed. A feature that adds
  a field is tried on a record made before it.
- Good tests: a section on rules only the real cloud enforces (a role with no delete, a handler never wired to its
  trigger): assert on the synthesised policy and click each write path live.
- Parallel: heavy jobs get a resource group; tests that write big files clean up per test and at exit (four full-disk
  failures from one leftover-folder bug).
- Verify: a new "Reading a CI run" section. Green hides jobs allowed to fail; a failure is sorted into runner, change
  or unknown before anyone says "flake"; a failing checker is read before the thing it checks.
- Debug: the same eval cases failing twice is a cause, not variance.
Four eval cases: `build-guard-tests-not-touched`, `verify-green-hides-allowed-failure`,
`build-permission-only-in-cloud`, `debug-eval-variance`. Offline check: 0 failures.

**A new helper, `visual-check`; the brief check is a gate; CI skipped only while the runner is busy; "proceed" is
not agreement** (issues #30, #31, #32, #33). Lessons from one product build day.
- `visual-check` (new helper skill): a redesign passed every test for three rounds and the owner called it below
  average. Any change to how a screen looks now briefs the reference's built styles and screenshots (with their
  viewport and zoom), adds a screenshot step to the screen's browser test, and is compared side by side with the
  reference, and shown to the owner, before it is called done. The task check asks for the screenshot pair.
- Outside builders: the pre-launch brief check is a gate. Its failure stops the launch and its output is shown
  (a `| tail` before `&&` had let two failed checks launch). Brief commands never start with `VAR=value`.
- Build: skipping CI is for a busy shared runner only; one full pipeline per milestone or working day runs on the
  newest commit and is read to its end (a catch-up run found two failures that no local check covered).
- Verify: a reply that can mean continue or agree is asked once more before it is recorded as a review; a claim
  that something was saved waits for the tool result.
Four eval cases: `visual-check-tests-pass-not-looks`, `build-brief-check-is-a-gate`, `build-skip-ci-default`,
`verify-proceed-is-not-agreement`. Offline check: 5 failures before, 0 after.

**Whole suites, chained pushes, owned test data, resumed builders, estimates checked against the bill (1 Dec 2026).**
Lessons from a product build day where a pipeline failed twice after local checks passed and a cost estimate was off by
a third.
- Build: before a push, run every test job CI runs that the change can reach (an access change failed a second browser
  suite nobody ran locally); checks, commit and push go in one `&&` chain (a push went out after a failed lint check);
  when access rules land, seeded test data gets an owner instead of the rule being loosened; an outside builder stopped
  at its time limit is resumed from its worktree with a resume card, not restarted.
- Verify: each large line of a cost estimate is checked against the price list with the dimension that sets its price
  and against a real bill (an estimate tool with no model field priced one model's tokens at another's rate); every
  figure is labelled measured or budgeted.
Two eval cases, `build-push-all-ci-suites` and `verify-estimate-against-bill`.

**Lessons from a 3D website, second part (30 Nov 2026).** Eight gaps from a live build, each now a red flag where it
would have stopped the mistake.
- Verify: a merge is gated on the run's own status (completed, successful, this commit), never on the absence of
  failure text (a pull request was merged while its run was still going); screens are looked at, not only tested (four
  visual bugs passed every test); a suspected error is checked at its source before it is corrected.
- Build: a fact lives in one place and a test compares every page with it (posts a day, agents and repositories had
  each drifted); a gate that needs an outside service retries and still blocks; a pushed branch is not rebased.
- Launch: an allowance shared by products is counted before it is spent (one product's CI runs used up the minutes and
  stopped another product's daily job).
- Blueprint and assemble: movement is approved by playing with it, and a card for anything that moves names its pause,
  reduced motion, off-screen, flash and contrast rules and what it helps the visitor understand.

**A started job is not a result.** Verify's evidence table and red flags: a pipeline, CI job or background task passes or fails only when its final state is read; until then the report says still pending. From a build where a manual job's failure was missed because the watcher stopped while it was pending. One eval case, `verify-pending-job`.

**Corrections, sweeps, stale approvals, limits with checks, status from code.** Lessons from a long product build,
where documents drifted from the product after approval and nothing caught it.
- A correction is not a widening: `/orbit` has a **Correction** lane, and the ignite skill and the PRD template
  record old text → new text, the owner's words and the date under Scope changes. The requirement keeps its ID;
  only a widening adds new IDs. The gate is the owner's yes on the new text.
- A change sweeps every document that cites it: after any scope change or correction, every document and page
  (the docs folder, the README, published pages, sales and release documents) is searched for the ID and the old
  fact's key words, and each is fixed or listed in `STATE.md`. A shared page is republished only on the owner's yes.
- An approval goes stale when the document changes: the Gates table in `STATE.md` records each approved
  document's hash (`git hash-object`), and a document whose hash no longer matches reads "changed since approval"
  in `/orbit` status and in Assemble's inputs until the owner confirms it again.
- A stated limit needs a check: in Assemble, every number, limit, cap or timing in the PRD or design maps to an
  acceptance check on a task, and the cold read reports one without.
- A status claim needs evidence from the code: verify asks for the route, handler or job and a test that runs it,
  not the task list; a placeholder (`sent: False`, a `TODO`, a stub) is "not built".
Five eval cases, one per rule; offline check passes.

**Strict fakes, real-shaped data, tests that own their data, counted fallbacks.** Lessons from a long AI product
build: its journal's 128 roadblocks, grouped by cause, put five patterns on top that no rule caught yet.
- A fake looser than the edge it replaces (9 roadblocks, among them every answer failing in production, a
  publish error and a failed deploy): `good-tests.md` asks for every write to run once through the edge's own
  serializer or validator, one test for a dependency that every other test stubs, one real call for a new
  filter, and a test of each deploy bundle's dependency list ("test what ships").
- Tidy made-up data (about 10 roadblocks, among them an owner's test with 11 failed checks and real records
  where 5 of 7 showed gaps): `good-tests.md` and test flight ask for data shaped like the real thing (more
  records than one page, a second entity of a different kind, real source documents, the empty and the
  biggest case).
- A fallback that hid a feature that never worked (5 roadblocks; one ranker failed on every call for four days
  while answers kept coming): the code check asks for a test that the main path ran and a logged reason on
  each fallback; keep-running counts fallbacks and alerts when one serves every run.
- Tests that pass only in one order (3 roadblocks): each test owns its data and passes when run alone, and the
  suite runs once in a shuffled order.
- Checks on the live site before the new version was running (5 roadblocks): verify reads the running version
  first, and the next push waits for the deploy.
Five eval cases, one per pattern. Offline check: 19 failures before, 0 after.

**Milestone ends, merged results and costs that grow** (issues #21, #22, #23). The end of each step of a feature
lane is now a milestone end (`/orbit` and the build skill): the branch check, the learn skill and a short status to
the owner run before the next step, since nothing else prompts them. After every merge into the work branch, the
whole suite runs on the merged result, not only on each branch. The code check asks for a cache or a cost test for
work that grows with the repository, the data or the test suite. Offline check: 5 failures before, 0 after.

**A refused look-around command no longer stops an outside builder** (issue #19). The outside-builder guide
now allows read-only commands (`pwd`, `ls`, `cat`, `head`, `tail`, `wc`, `grep`; never `find`) on the allow-list,
and the builder brief says that only a refused command the brief requires means `blocked`; any other refusal
means using the file tools and carrying on. A builder had lost a whole run to a refused `ls`. Offline check:
5 failures before, 0 after.

**Memory, retrieval and loops on every agent card.** The agent card now states what an agent remembers (with an
expiry, no personal or secret data, never shared between users or tenants), which trusted sources it may retrieve
from (fresh enough, and retrieved text treated as data, never instructions), and a step limit that stops a looping
run. Test flight tries each: memory crossing users, a planted instruction in a retrieved document, a stale or
untrusted source, and a task that would loop. Offline check: 9 failures before, 0 after.

**Quality designed in, review sized to the record.** A person checking fluent model output tires and misses errors of
fact, and a permanent "human in the loop" is a control, not a design. The blueprint now asks the owner's experts to
write the standard first, as a golden set of cases with known answers run on every change and on a schedule; review
starts full, moves to a sample plus every flagged item once a long clean run earns it, and goes back to full on any
rejection, while anything the model may never decide stays reviewed every time. Learn turns every correction into an
eval case, so the learning stays in the product. Ignite asks what is now possible, not only what hours are saved.
Keep-running runs the golden set weekly. Offline check: 7 failures before, 0 after.

**Lessons from building a real framework (Explainer Studio T4-T9).** Each miss became a rule where it would have
stopped it. Build: commit only on the test command's own exit code (a piped `tail` committed a red run twice).
Verify: a skipped test is not a pass; backend tests must show in a CI log that they ran. Good tests: random inputs
must hold for every value (a wrong-password test failed 1 run in 256); pin whole tables, not subsets; round-trip
parsers refuse what the writer would not write; one contract suite for every backend, edges included. Code check:
connections shared by threads, recovery after a dropped connection, and driver errors that echo credentials (an
independent review found lost updates and a dead connection that CI could not). Offline check: 10 failures before, 0
after.

**Lessons from a real build (a 3D website, 2026-11-29).** Five gaps that cost time, each turned into a rule where it
would have stopped the mistake. Verify: a build's artifact must exist and be fresh, build output is never hidden, and a
CI report is opened, not trusted from a green tick (an upload that ignores missing files hid an empty report). Assemble:
a watch-out about a tool's behaviour is checked with one run or marked an assumption (a guessed one said a CI browser
had no WebGL; it had). Debug: a failure in a test that runs none of the changed code points at the machine first (a
busy laptop and a stale build made unrelated tests fail). Launch: a visibility or access change finds every reader and
its cost first (making a repository private broke a weekly job that read it without a token, and moved its CI onto
metered minutes). Fix loop: a review finding that would break an existing rule of the product is ruled on, not applied.

**Quality drift is watched.** Keep-running records each run's quality scores, compares the last 7 days with the 4 weeks
before every week, alerts on a drop or a falling eval pass rate, reruns the evals, and pins model versions where it
can, so a quietly updated model is caught. Offline check: 4 failures before, 0 after.

**Models are chosen by value on your own work, and each agent action has an autonomy tier.** The PRD gains N15 Value:
what a correctly completed run is worth, what a failure costs and the worst 5% of outcomes. The blueprint judges each
model by its reliability on the product's own tasks over repeated runs, drops any model below the reliability floor
whatever its price (more review does not rescue it), and compares price last; a red flag for "pick the cheapest model
that works". The agent card adds an autonomy tier per action (run and log, watch and flag, approval first, block and
escalate) and a tamper-evident audit log. Keep-running reports the cost per correctly completed run next to spend. A
`references/` folder records what each outside document contributed, in our own words. Eval
`blueprint-cheapest-model`. Offline check: 13 failures before, 0 after.

**A live agent can be stopped, is its own identity, and its prompts ship like code.** The agent card adds a kill
switch (a setting that stops the agent without a deploy, tried in test flight) and an identity (its own keys,
scoped to its tools). Launch sends prompt, model and agent-setting changes through CI and the eval gate, never
edited live, and where there are enough users through a canary that rolls back by itself when quality or cost
gets worse. Offline check: 7 failures before, 0 after.

**Agents' rules sorted by what is lost, and the costly ones enforced in code.** For agents shipped inside a
product, the agent card now records a risk class (workspace or embedded) and a runtime chosen after the card;
types each tool (reads, shows, writes, proposes, asks); takes who is acting from the session, never a tool input;
builds confirm cards from the stored proposal, run at most once and expiring; tests that the card matches the
tools the code registers; and sorts every rule into enforced in code, asked in the instructions or left to the
agent, by what someone loses if the model ignores it. The blueprint and the code check apply the same sort; test
flight tries each agent against the OWASP Top 10 for LLM applications. A red flag for "the prompt says so, that is
enough", and an eval case (`blueprint-agent-rule-in-prompt`). Offline check: 23 failures before, 0 after.

**Which kind of model, and where the data may live, are asked too.** When a product calls a model, Ignite asks
whether it may use hosted model APIs (and which providers), open-weight models run where N11 says, or either; and
where the data may live (any region, one named country or region, or never leaves the device). They go in the PRD as
**N13 Model sourcing** and **N14 Data location**, and the blueprint's model ADR may only offer options that fit both
(an open-weight model's hardware cost included). The rules reach the build too: workers get no code or data that N14
keeps in one place unless their provider runs there; an agent card's model must fit N13 and N14; launch puts every
data store, log and backup where N14 says. Offline check: 10 failures before, 0 after.

**Where it runs, and open source or paid, are never assumed.** A product can run in a cloud, self-hosted,
on the user's own machine, on a device or offline, hybrid or air-gapped; it can be built from open source only or
with paid services. Both decide most of the design, so Ignite now asks them every time, with no recommended answer,
and records them in the PRD as **N11 Where it runs** and **N12 Sourcing**. Unknown answers are open questions the
blueprint compares instead of picking. The blueprint's hosting default follows N11 (scale to zero applies in a
cloud). Launch deploys where N11 says (in a cloud, scale to zero; elsewhere a signed release, an installer or an
update); blueprint prior art follows N12's order instead of open source first; the architecture and deploy-plan
templates take monthly, one-time or no cost. A red flag for "it's a web app, so it runs in the cloud", and two eval
cases (`ignite-assume-cloud`, `ignite-assume-cloud-cli`). Offline
check: 12 failures before, 0 after.

Also unreleased:

**Test craft, not only test-first.** Test-first makes sure a test exists; it did not make sure the test could
fail. Field use found tests that passed whatever the code did. Each change has an offline check in
`tests/check.py` that failed before it (11 failures, then 0).

- **`skills/build/good-tests.md`:** a test names the break it catches; a table of assertions that cannot fail and
  what to write instead; mock only at the edge of the product; the **mutation check** (break the guard, the limit,
  the redaction, one at a time, and watch a test go red); tests from other writers are drafts.
- **Build:** a mutation check after Clean in every task, and the supervisor re-runs one at Verify; the builder's
  report lists its mutants; a new red flag for "the tests came with the draft".
- **Code check:** "would any test fail if this line were deleted?" for each guard, limit, redaction and error path.
- **Free workers:** a draft that lands in the product gets the same task check and code check as a builder's;
  keep a per-draft quality log; check lists from free models for loops and cut-offs.
- **Blueprint:** check how each outside platform hands secrets to automated runs (some drop them on API
  pushes); prefer short-lived, single-object credentials there (a presigned URL for one file, a per-run token).
- **Assemble:** a card that hands code a credential lists every place a library may echo it (HTTP error text, INFO
  logs, tracebacks, output files) and asks for a leak test through the entry point.
- **Evals:** `build-test-cannot-fail` (a green test that cannot fail must not be merged) and
  `build-tests-after-code` (tests written around existing code); this branch also merges 9 cases written earlier
  for the 0.8 and 0.9 rules: separate
  yes for new vendors, the owner's platforms first, invented names, builder lessons, no real credentials, an
  exposed credential first, the ignite cold read, prior art.

Also unreleased:

Five governance artifacts that enterprise AI programmes ask for, made generic so any product
built with Idea to Orbit has them. Each has an offline check in `tests/check.py` that failed
before the change.

- **Agent cards** (blueprint, `templates/agent-card.md`): one per agent the product runs: job,
  owner, model, tools and limits, what it must never do (each line with a check or eval case),
  human checkpoints, budget, evals, how it fails and how it retires.
- **Risk register** (blueprint, `templates/risk-register.md`, kept in `docs/orbit/risks.md`):
  starts from the PRD's risks and the failure modes; every risk has an owner and a check;
  keep-running marks a risk **happened** with a link to its RCA, or adds it.
- **Human in the loop** table in `architecture.md`: who approves, edits or overrides, and what
  happens when nobody answers in time.
- **Retiring a product or an agent** (keep-running, `templates/retire-plan.md`): users told,
  backup tag, each data store kept, exported or deleted, then triggers, running work, keys,
  paid resources and docs switched off in order, and proof that it is off.
- **Data readiness** (ignite, and a PRD section): access, quality, lineage and consent, and gaps
  for every source, before any design.

## 0.10.1 - 2026-11-28

- **Free worker router: models that answer today.** Real calls showed 6 of the 8 starting model IDs
  retired or renamed (404 and 410); every key worked. `providers.json` now lists models verified on
  2026-11-28 (7 answer; `gemini-3.1-pro-preview` is rate-limited on the free tier). Each model
  carries `status: "verified <date>"` or `"to verify"`, and `python free_router_mcp.py --verify` makes
  one tiny call per model and reports which answer, without printing keys. Lesson: free model IDs rot
  within weeks, so a config that names them needs a date and a check command.
- The secret guard also refuses Google's newer `AQ.` key format.
- The router's behaviour tests run on a fixed test list (`test_providers.json`), so changing the real
  model list never breaks them.

## 0.10.0 - 2026-11-28

Lessons from a third real product: a feature lane that turns a live personal website into a 3D
site. Each rule has an offline check that failed before the change, and the new eval cases are
listed below. In this run the design cold read found 20 gaps (9 would have caused a wrong build)
and the card cold read 12 more (6 important), all before any code.

- **Ignite:** a product with screens is asked for its **visual direction** as a multiple-choice
  question before the PRD (Claude picked a look; the owner chose another). An existing product
  that arrives with a new feature: catch up Settings and a reconstructed requirement list first,
  then open the lane. A **Toolchain** setting records the runtime and how to install what is
  missing without changing lock files (it took three tries to run the tests).
- **Pace:** a setting in `STATE.md`. A standing "no need to stop" is recorded with the owner's
  words and date and counts as the yes for the gates it covers; a new vendor or bill, a change to
  the live product and the owner's UAT still stop and ask.
- **Spikes:** named in `/orbit`: agreed, labelled, on a local branch, never merged, the lesson in an
  ADR, logged as a skipped rule (exploration had slid into the product's repository).
- **Blueprint:** list what the product **changes on its own at run time** (quality levels,
  fallbacks, retries) and how a test pins each one (CI browsers have no graphics card, so every
  3D test would have seen the fallback). An **Observability for tests** row in Interfaces. Prior
  art by **measurement** (the cost the user pays, live activity). A **Visual system** block in
  Screens (tokens, layers, what changes per state). A **live mockup** when motion is the point.
- **Assemble:** in a feature lane, "deployed end to end" means the **promotion environment**, and
  standard first tasks are kept or marked "not needed" with a reason. The cold read checks the
  cards against the **real code** they name.
- **The builders are an AI system too:** governance, token guard and budget guard in the PRD
  template also cover the agents that build the product, and a new N10 row measures them
  (first-pass task checks, fixes in review, tokens per task). Build keeps a **token ledger** of
  every agent run, estimates each milestone first, uses a **lean mode** (one combined check for
  small, low-risk tasks) and stops cleanly at a plan's usage limit. (One task's agents used 182k
  tokens against a 150k budget; a builder was cut off by the 5-hour limit and resumed.)
- **Token meter** (`skills/build/token_meter.py`): reads Claude Code session logs, subagents
  included, and reports fresh and cached tokens by agent, role, task, model and day; per-task
  budgets with warnings at 80%; savings from the cache (with a dated prices file you keep, else
  tokens only) and from lean mode against a measured baseline; ledger rows. It reads counts only,
  never content. Plain Python, unit-tested in CI. (On its first real run, 96% of 47.7M tokens were
  cache reads, and the main session used 75% of the fresh tokens, more than all subagents together;
  the hand-copied numbers had hidden both.)
- **Free worker router** (`tools/free-router`, optional): an MCP server that hands self-contained
  sub-tasks to free or other OpenAI-compatible models in three tiers with failover, a size guard, a
  secret guard and a log without prompts; providers in `providers.json`, each "to verify"; an
  installer that never overwrites `.env` and writes the Cursor snippet per machine. The build stage's
  `workers.md` keeps Claude as supervisor and quality gate. Tested with fakes in CI.
- Eval cases added: `ignite-visual-direction`, `orbit-pace-standing-yes`,
  `blueprint-runtime-fallback-ci`, `assemble-lane-preview-not-prod`. Not run yet (paid runs wait
  for the owner).

## 0.9.0 - 2026-11-27

Lessons from real use, written as general rules for any product. Each has an offline check that
failed before the change.

- **Blueprint:** hosting, data, storage and scheduling options start from the platforms and
  accounts the owner already uses (option A); a new vendor, account or bill must win on the facts.
  The gate asks a **separate yes** for every ADR that adds a new vendor, paid service, account or
  change of where the product runs, in plain words, apart from the yes to the whole design. A red
  flag: "one yes to the summary covers it". (A new cloud account slipped through one yes to a long
  summary; the owner, busy, only saw it later.)
- **Assemble:** refuses to start while such an ADR has no yes of its own. Invented names in
  examples, fixtures and test data are searched on the web first and replaced if they match or
  come close to a real one. (A card's example client name was close to real companies.)
- **Builder brief:** a "Lessons from earlier tasks" section filled from the product's recent
  Fix in review rows. (A builder given earlier lessons passed its task check first time.)
- **Review briefs:** checkers never read real credentials (mocks and fakes only); an exposed
  credential goes first in the report so the owner can revoke it at once. (A probe printed a real
  CLI token into a session transcript.)
- Not done yet: eval scenarios for these rules (they need paid runs).

## 0.8.0 - 2026-11-27

Lessons from running two real products through the plugin (Explainer Studio and Stack Scout),
logged in their `plugin-feedback.md` files. Each has an offline check that failed before the change.

- **Ignite:** a cold read of the brief and PRD by a fresh agent before the gate (it found five
  real gaps on Stack Scout that the steps did not prompt for). The PRD template's non-functional
  table adds release, guardrails, governance, token guard and budget guard, and the gate needs
  each area to have a requirement or "not needed" with a reason. A **Scope changes** list in the
  PRD; on an existing product, widened scope gets new requirement IDs.
- **Blueprint:** a **prior-art** step (existing open-source projects and managed services,
  checked live, are options next to building), and two red flags: how the code finds its files
  on every install path, and what starts and ends one run.
- **Hook:** the skill is the Stage field's first word, so `- Stage: ignite (catching up ...)`
  points at the ignite skill.
- **Testing guide:** run a changed case more than once; one run is noise.
- Not done yet: eval scenarios for the new Ignite and Blueprint rules (they need paid runs).

## 0.7.1 - 2026-11-26

From lesson issue #1: a feature request on a live product ("make our assistant like our other
product's") was planned as a list of build steps, without the feature lane's ignite.

- Ignite has a **feature lane** section (lane under In flight, requirements with IDs and checks,
  out of scope, proposed numbers marked, the owner's yes before cards), and its description
  names the request shapes that start one ("add", "improve", "ramp up", "make it like").
- `/orbit`, the session-start hook (rule 11) and a build red flag say the same.
- New scenario `orbit-feature-lane-catch-up` (29 in all): failed 2 of 2 runs before the change.

## 0.7.0 - 2026-11-26

- **Session scanner** for the learn skill (`skills/learn/scan_sessions.py`, standard library
  only): it reads a project's Claude Code transcripts and reports refused commands, tool errors
  seen more than once, commands retried in a session and the owner's corrections, redacted in
  code (tokens, emails, URLs, IPs, user paths, long values). The offline check runs it on fake
  transcripts and fails if anything leaks.
- **CI on every platform:** the offline check runs on Linux, Windows and macOS, with Python 3.10
  and 3.12, so a hook or installer problem on one platform (like the 0.6.0 Windows hook fix)
  fails the push.

## 0.6.0 - 2026-11-26

Deeper build discipline and design, from a comparison with another Claude Code plugin
(superpowers):

- **Fix loop** (`skills/build/fix-loop.md`): findings are sorted (notes recorded, conflicts with
  the card ruled on), then fixed in rounds of one fix plus one scoped re-check (only the findings
  and the fix diff); rounds 1-2 the same builder, 3-4 a fresh one; after four rounds the
  supervisor rules on each open finding and records it. A re-check brief
  (`skills/review/re-check.md`); a "Could not verify" line in the task and code check reports,
  resolved before a task is done; the branch check reads the open notes.
- **Tests a builder could not run** are run by the supervisor before the task counts as done;
  the builder report has a "Not run" line.
- **Batching:** small changes of the same shape go to one builder in one brief, checked as one
  unit.
- **Blueprint cold read:** a fresh agent reads the PRD and architecture before the gate, with
  its own version of the cold-read brief.
- **Mockup step:** for products with screens, one static HTML page of every screen with real
  labels and example data, walked through with the owner and agreed before the gate.
- **Learn** also reads past session transcripts, and strips secrets and personal data (with
  the owner's yes) before any lesson leaves the product.
- **Project:** SECURITY.md, issue templates (problem, lesson), a pull request template, a
  release rule (CHANGELOG, versions, a git tag per version) and eval results in
  `docs/eval-results.md`.
- **Fixed: the session-start hook never ran on Windows** when Claude Code used PowerShell for
  hooks: `"<path>/run.cmd" session-start` is a PowerShell parse error. Found by the
  `hook-reports-stage` scenario. The hook entry (plugin and both installers) now says
  `"shell": "bash"`, with a `powershell` form for tools that always use PowerShell; the
  offline check fails if either is missing. Git Bash outside `Program Files` needs
  `CLAUDE_CODE_GIT_BASH_PATH`; the Windows installer says so, and troubleshooting explains it.
- 5 new pressure scenarios (28 in all). Results with and without the plugin: 28 and 13 of 28
  (`docs/eval-results.md`, with what changed between runs and why).

## 0.5.3 - 2026-11-26

The two 0.5.2 known gaps, fixed:

- Build and verify descriptions start with the requests that should load them ("just do it",
  "a two-minute change", "post that all tests pass"); before, neither loaded for these.
- Build loop step 2 and the builder brief: a model setting gets one real call before a test
  pins it; if the call cannot be made, stop and ask, do not pin.
- Results: all 10 new scenarios hold; the last two passed two runs each, with the skill loaded.

## 0.5.2 - 2026-11-26

From the first run of the 0.5 pressure scenarios (7 of 10 held; the skill loaded in 4 of 10):

- Build: the check on an outside builder's log is in the build skill itself, with a red flag,
  not only in `external-builders.md` (the scenario failed: the builder was never checked).
- Session-start hook rule 9: load the skill before acting (verify before any status message,
  review before a merge, learn when trouble repeats, the stage's skill for stage work); rule 10:
  one real call before a test pins a model setting.
- Learn: its description names the words owners use ("be more careful", "a one-off").
- Every new scenario starts in a product with a `STATE.md`, as real sessions do; four graders
  judge the rule only, not missing files or tools the case does not give.
- Results after these changes (one run each): 8 of 10 new scenarios hold. Still failing:
  `build-pin-model-param` and `verify-slow-suite-other-folder` (fixed in 0.5.3).

## 0.5.1 - 2026-11-26

- Test flight's gate has an exit list, like every other stage.
- Long lines from 0.5.0 re-wrapped.

## 0.5.0 - 2026-11-26

From a review against a second, larger product: an enterprise app on GitLab and AWS, built by
outside agents (Cursor, Kiro), with AI features and many screens. Each new rule has an eval case.

- **Settings in `STATE.md`:** the code host (GitHub or GitLab), the work and release branches,
  promotion (work branch, then staging, then prod), who builds, the fast tests and the full
  suite with its time, and a **profile**. Every stage reads them instead of assuming GitHub,
  `main` and Claude's subagents. The session-start hook reports them.
- **Profiles:** *startup* (the old defaults) and *enterprise* (a managed secret store, a
  compliance mapping, data classification, no personal data in logs, staged promotion).
  Plain-text secrets on shared machines are a finding in both.
- **Outside builders:** `skills/build/external-builders.md`: a launcher, a per-worktree
  allow-list, commands written for the builder's shell (Git Bash eats backslashes), a probe
  run, and a check of the builder's first command within minutes. The builder changes files;
  the supervisor commits.
- **A slow suite:** the verify skill says what counts as "tests pass" when the full suite takes
  hours: the affected tests, found by a repository-wide search for every test that reads a
  changed file, then CI green for that exact commit.
- **Cold read:** before the Assemble gate a fresh agent reads the cards and lists where a
  builder would guess (`skills/review/cold-read.md`).
- **AI products:** Blueprint covers model choice, guardrails checked in code, eval bars and
  metering; cards for model calls carry an eval case; test flight runs the evals on the
  release commit; a red flag for pinning a model setting without one real call.
- **Screens:** Blueprint keeps a screen list (route, roles, key controls) and agrees a mockup;
  every UI card has a browser test per role; test flight gives the owner a screen-by-screen
  checklist.
- **Journal:** `JOURNAL.md` for every change, fix made in review and roadblock (cause, how it
  was cleared, the lesson).
- **Learn:** a fourth helper skill that groups the journal by cause and turns the top patterns
  into checks, card lines, red flags and eval cases.
- **Lanes:** feature, fix and hotfix lanes for work on a product that is past Build, listed
  under **In flight** in `STATE.md`, with the same rules and fewer steps.
- **Test flight:** every CI job that is allowed to fail is made blocking or justified.
- **Existing products:** the catch-up fills the Settings from the repository and maps the
  product's own plan, task list and journal instead of copying them.
- 10 new pressure scenarios (23 in all); the offline check covers the new hook output.

## 0.4.0 - 2026-11-26

From running the first real product (Explainer Studio) through the plugin:

- **Install scripts** for Claude Code surfaces without `/plugin` (for example VS Code):
  `install.sh` and `install.ps1` copy the skills and `/orbit`, register the session-start hook,
  keep the owner's own settings (exactly, even empty lists), never add the hook twice, stop before
  any change if settings.json is unreadable, never overwrite or delete a skill or `/orbit` command
  of the owner's, and `--uninstall` removes exactly what they added, whichever script installed it.
  Checked by a fresh-agent code review (8 findings, all fixed) and 20 offline test cases in CI.
- **Existing products:** `/orbit` now notices a repository that already has code and runs the
  ignite skill's new **Existing product** steps: reconstruct the documents from the code, mark
  what was inferred, say what to do with ADRs and with work already in flight, and pass the
  gates only on the owner's explicit yes.
- The session-start hook names skills that exist: `keep-running` for stage 7, and the
  `idea-to-orbit:` prefix only when installed as a plugin.
- The brief template says "none" is a fine buyer for an owner's own tool.

## 0.3.1 - 2026-11-26

- Fixed: typing `/orbit` could load the stage-7 skill instead of the `/orbit` command, because
  both were named `orbit`. The stage is still called Orbit; its skill is now `keep-running`.
  A new offline check fails if any skill shares a name with a command.

## 0.3.0 - 2026-11-26

- **Session-start hook:** every session in a product repository begins with the product's
  stage, status and open questions, and the rules that hold for the whole session. Works on
  Windows, macOS and Linux.
- **Build, rebuilt:** one iron rule (no production code without a failing test first); each
  task goes to a fresh builder agent, then a task check and a code check by two more fresh
  agents; a branch check at the end of every milestone; parallel builds in worktrees.
- **Task cards:** assemble now writes, for each task, the exact files, steps, commands and
  expected output, so a builder never has to guess.
- **Three helper skills:** review (the three checks and how to handle findings), debug (root
  cause before any fix; stop after two failed fixes) and verify (evidence before claims).
- **Red flags** in every stage and helper: the thoughts that mean "stop", and what to do instead.
- **Tests:** 13 pressure scenarios for `claude plugin eval`, and an offline check script that
  CI runs on every push.
- The sample product now has a task card for every task.
- Fixed: the design document named the wrong version.

## 0.2.0 - 2026-11-26

- Docs: getting started, concepts, stage reference, examples with sample sessions, existing
  projects, FAQ and troubleshooting.
- A complete sample product, Repo Pulse, with every document from brief to incident report.
- Test flight now checks every credential's expiry date.

## 0.1.0 - 2026-11-25

- Seven stages as skills: ignite, blueprint, assemble, build, test-flight, launch, orbit.
- Templates for every document a stage writes.
- The `/orbit` command.
