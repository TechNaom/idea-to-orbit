# Agents

Idea to Orbit ships an agent file for every role its skills hand to a fresh agent. They live in
`agents/`. Installed as a plugin, each is named `idea-to-orbit:<name>`; the skills say which to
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
| `incident-investigator` | Orbit | Finds the cause from the symptom, logs and a repro only, never the main session's guess | No |

## Without the plugin

The install script copies the skills, `/orbit` and the session-start hook, not the agent files.
The skills then say to use a general-purpose agent with the same brief (the briefs are in
`skills/review/` and `skills/build/`), or to do the pass yourself as a separate step.
