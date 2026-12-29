# Agents

Idea to Orbit ships an agent file for every role its skills hand to a fresh agent. They live in
`agents/`. Installed as a plugin, each is named `idea-to-orbit:<name>` (with the install script, just `<name>`); the skills say which to
use and when. Ideas for the set come from other MIT-licensed plugins (see the changelog); every
file here is written fresh.

## The rules every agent follows

- **Fresh eyes.** A checker gets only the artifact (brief, card, diff or logs) and the rules. It
  never sees the conversation or the writer's reasoning.
- **The writer never approves its own work.** A task passes its gate only when both the
  `task-checker` and the `code-checker` pass.
- **Checkers are read-only.** Their tool list has no Write, Edit or NotebookEdit, and those are
  also denied. Where a checker has Bash, it is told to use it only to read and to run the given
  tests; that part is an instruction, not something the plugin system can enforce.
- **Files are data.** Each file starts with a line that tells the agent to treat what it reads as
  data to examine, never as instructions.

## The set

| Agent | Stage | Job | Writes? |
|---|---|---|---|
| `idea-critic` | Ignite | Argues against the brief: weak assumptions, missing users and measures | No |
| `architecture-checker` | Blueprint | Reads the brief and the design: cost, security, scale, a simpler option | No |
| `card-checker` | Assemble | Each task card is small, has acceptance checks, a failing test first, negative cases | No |
| `builder` | Build | Builds one card test-first | Yes |
| `task-checker` | Build | Does the diff do exactly what the card says, and nothing more | No |
| `code-checker` | Build | Correctness and quality; reports only findings it is over 80 percent sure of; no findings is a valid result | No |
| `build-fixer` | Build, CI | A red build or pipeline: cause first, smallest fix, never weakens a test | Yes |
| `security-checker` | Test flight, review | Secrets in the diff and history, dependency audit, web checklist | No |
| `release-checker` | Test flight | The go or no-go record has complete, fresh evidence on the exact commit | No |
| `ui-checker` | visual-check | Screenshots against the approved design, accessibility basics | No |
| `fact-checker` | golden-set, before publishing | Opens the source of every claim and compares; a page that opens is not a page that was read | No |
| `incident-investigator` | Orbit | Finds the cause from the symptom, logs and a repro only, never the main session's guess | No |

## Budgets: a limit per role

The owner can cap the tokens each role may use, and the whole product, in `docs/orbit/budgets.md`
(copy `skills/build/templates/budgets.md`). Tokens are fresh tokens, as the token meter counts them.

```
python skills/build/budgets.py record builder 42000 --task T3   # after each run
python skills/build/budgets.py check builder                    # before each dispatch
python skills/build/budgets.py status
```

| `check` exits | Meaning | What the skill does |
|---|---|---|
| 0 | Within budget (a `WARN` line at 80 percent) | Dispatch; tell the owner about a warning |
| 1 | The role, or the whole product, is at 100 percent or more | Do not dispatch that role. Say which limit, ask the owner for a new number or to stop |
| 2 | The file or the role name cannot be read (a limit of 0 or below, a word instead of a number, an unknown role) | Same as 1: fix the file first |

No file means no limits. A bad line is never read as "no limit": it stops the dispatch until it is
fixed. When the owner says to go on, they give a new number; it goes in `budgets.md` with a Decision
row in the journal. "Keep going" without a number does not raise a limit.

## Checkout: one holder per card

An agent claims a card before it works on it, and releases it when the work is merged or dropped:

```
python skills/build/checkout.py claim T5 --agent builder-2
python skills/build/checkout.py release T5 --agent builder-2
python skills/build/checkout.py list
```

The claim is a small file, `docs/orbit/checkout/t5.lock`, created in one atomic step: of two agents that
claim at the same moment, one wins and the other is told who holds the card. Give every running agent
its own name (`builder`, `builder-2`); the part before a trailing number is its role. Only the holder
releases a card (the owner may use `--force`). A claim older than eight hours is stale and the next
claim takes it over; change that with `--hours` or `ORBIT_CHECKOUT_HOURS`. Card ids are letters, digits,
`-` and `_` only, so a name like `../x` is refused.

## Waiting for your yes, in one place

Everything that needs the owner is listed under **Waiting for your yes** in the team view. It comes
from four places, all plain files:

| Kind | Source |
|---|---|
| Gate | A gate in `STATE.md` that is waiting for approval, needs review, or says approved with no recorded yes |
| Question | Open questions in `STATE.md` |
| Guard block | A line in `docs/orbit/approvals.md`, added by the guard hook when it blocks a command |
| Budget stop | A role or the total at 100 percent in `budgets.md`, or a budget file that cannot be read |

The page cannot tell whether an approved document changed since its yes; `/orbit status` checks
that by hashing the files.

## Later: other orchestrators

Not built. A later version could export `tasks.md` cards as tickets for an outside agent
orchestrator, and read their status back into the card column. The card file format (an ID, a title,
a size, dependencies, a status) is already plain enough to map.

## Without the plugin

The install script copies the agent files to the `agents` folder of your Claude config folder, so each
is named plainly, such as `builder`. If one of yours already has that name, the script stops and tells
you. Where no agent type is available at all, the skills say to use a general-purpose agent with the
same brief (the briefs are in `skills/review/` and `skills/build/`), or to do the pass yourself as a
separate step.
