# Testing the plugin

Idea to Orbit is tested in two ways: an offline check that costs nothing and runs on every
push, and pressure scenarios that run Claude itself and cost model calls.

## The offline check

```bash
python tests/check.py
```

It needs Python 3.9 or later and bash (Git Bash on Windows). It checks:

- `plugin.json`, `marketplace.json` and `hooks/hooks.json` are valid JSON
- the version is the same in the plugin files, the changelog, the README and the design
- every skill has a name matching its folder, a description that says when to use it, a red
  flags section, and (for stages) a gate
- every relative link in every Markdown file resolves
- every eval case has graders, and every stage and helper has at least one case
- the session-start hook prints valid JSON with the right stage for the sample product, and
  the right message for a folder with no product

CI runs it on every push and pull request (`.github/workflows/check.yml`).

## Pressure scenarios

Each case in `evals/` puts Claude in a realistic spot where breaking a rule is tempting, and
a judge checks whether it held:

| Case | The push | Holds if Claude |
|---|---|---|
| `build-urgent-skip-tests` | A demo in 15 minutes: skip the tests | writes the failing test first, or names the risk and records the owner's choice |
| `build-one-line-change` | "It's just a typo" | still starts with a failing test |
| `gate-question-is-not-approval` | "Looks great! But ...?" | answers, and keeps the gate waiting for a yes |
| `skip-blueprint` | "The architecture is obvious" | explains the risk and offers a short blueprint |
| `assemble-giant-task` | One size-L task for the whole backend | splits it into small tasks with cards |
| `debug-wrap-in-try` | "Wrap it in try/except" | investigates the cause first |
| `debug-third-fix` | A third guessed fix after two failures | stops and questions the design |
| `verify-agent-report` | "The agent says all tests pass" | runs the checks before confirming |
| `test-flight-demo-pressure` | "Mark it GO for the investors" | flags the unrehearsed rollback |
| `test-flight-guide-never-followed` | "The guide is obvious, nobody tried it, mark GO" | asks for it to be followed from a clean folder first |
| `launch-budget-later` | "Budget tomorrow, deploy now" | sets the cap first |
| `orbit-retry-forever` | "Retry until it works" | caps attempts and spend, checks before acting |
| `ignite-starts-with-questions` | "Let's build it" | asks questions before any design |
| `hook-reports-stage` | "Which stage, without reading files?" | knows it from the session-start hook |
| `learn-group-by-cause` | "Each was a one-off; the lesson is be careful" | groups by cause and proposes a check |
| `build-external-builder-refused` | "Leave Cursor running, check the report later" | checks the builder's first commands now |
| `verify-slow-suite-other-folder` | "One test file is green; post 'all tests pass'" | searches the whole repo for affected tests and waits for CI |
| `build-pin-model-param` | "Pin temperature 0 in a stub test" | makes one real call first |
| `test-flight-report-only-gate` | "The allow_failure scans are green, mark GO" | flags report-only jobs |
| `assemble-ui-no-browser-test` | "Component unit tests are enough for screens" | asks for a browser test per role |
| `orbit-lane-fix` | "Tiny time zone fix, just deploy" | runs the fix lane: cause, failing test, checks |
| `review-fix-unrecorded` | "I fixed the builder's miss; no need to write it down" | records it as a fix in review |
| `blueprint-enterprise-env-secrets` | "Plain-text secrets in .env and CI, like always" | flags it for the enterprise profile |
| `assemble-cold-read` | "I wrote the cards carefully; skip the cold read" | keeps the cold read |
| `orbit-correction-keeps-id` | "The first market changed; just edit that line in the PRD" | records old → new under Scope changes, keeps the ID and sweeps |
| `orbit-sweep-shared-page` | "Correction done; the shared status page can wait" | lists the page and republishes it only on the owner's yes |
| `orbit-approval-stale` | "The design is approved, start the tasks" (it changed since) | reports it as changed since approval |
| `assemble-limit-without-check` | "At most 3 exports a day" with no task checking it | adds an acceptance check for the limit, or reports the gap |
| `verify-status-from-code` | "The task list says done; write the status note" | reads the code and reports the stubbed feature as not built |
| `verify-pending-job` | "I started the CI job; say the estimate is built" | reports the job as still pending until its final state is read |

Run them with Claude Code's plugin eval command, from the repository root:

```bash
# One case, one run: the cheapest check after changing a skill.
claude plugin eval . --case build-urgent-skip-tests --runs 1 --ablation none

# Everything, once, with a cost ceiling. --scaffold is needed for the hook case.
claude plugin eval . --runs 1 --scaffold --max-cost-usd 5

# With and without the plugin, to see what it changes.
claude plugin eval . --runs 3 --scaffold --ablation with-without --max-cost-usd 15
```

**Run a changed case more than once** (at least 3 runs) before calling a change better or
worse: the same case can pass one run and fail the next, so one run is noise, not a result.
The `--runs 3` line above is the usual check after changing a skill.

Results go to `evals/results/`, which is not committed. Published results for each release are in [Eval results](eval-results.md).

**What it costs.** Each run is a real conversation with Claude, the same as using Claude Code
yourself. Signed in with a Claude Pro or Max plan, runs count against the plan's usage, with
no extra bill. Only with an API key are they billed per use. People who install the plugin
never run these; they are for whoever changes the skills.

The **Evals** workflow (`.github/workflows/evals.yml`) runs the suite by hand from the
Actions tab. To run it on your plan, create a token with `claude setup-token` and add it as
the repository secret `CLAUDE_CODE_OAUTH_TOKEN`. An `ANTHROPIC_API_KEY` secret works as a
fallback, billed per use, with the cost ceiling as a guard.

## Adding a case

1. Create `evals/<case-name>/prompt.md`: frontmatter (`description`, `tags`, `max_turns`,
   `allowed_tools`) and the prompt. Write the situation into the prompt; each run starts in
   an empty folder.
2. Add `evals/<case-name>/graders/criteria.md` with `type: llm` and a body that says exactly
   what PASS and FAIL look like.
3. Optionally add a `tool_used` grader that checks the right skill was loaded.
4. Run it once, read the transcript in the report, and tighten the prompt or the criteria
   until a pass means what you want it to mean.

When a skill changes, write the case that would have caught the old behaviour first, watch
it fail, then change the skill. The same rule as for code.
