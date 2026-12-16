# Troubleshooting

## `/orbit` is not recognised

The plugin is not installed or not enabled. Run `/plugin`, check that `idea-to-orbit` is in
the list and enabled, then restart Claude Code. If it is missing, install it again (see
[Getting started](getting-started.md)).

## Claude doesn't mention the product's stage at the start

The session-start hook did not run or found no `STATE.md`. Check:

- Claude Code was started in the repository's root folder, where `docs/orbit/STATE.md` is.
- On Windows, Git for Windows is installed: the hook runs with Git Bash. Claude Code finds Git
  Bash in `C:\Program Files\Git`. If Git is installed for your user only (in
  `%LOCALAPPDATA%\Programs\Git`) or anywhere else, tell Claude Code where it is: in your
  Claude `settings.json`, add `"env": { "CLAUDE_CODE_GIT_BASH_PATH": "<the folder>\\bin\\bash.exe" }`,
  then start a new session. Without Git Bash, Claude Code shows "requires bash but Git Bash
  was not found" at the start, and everything else still works; run `/orbit status` instead.
- Before 0.6.0 the hook entry had no `"shell": "bash"`, and Claude Code on Windows could run it
  through PowerShell, which fails with "Unexpected token 'session-start'". Update, or reinstall
  with the install script.
- Run the hook by hand from the repository root. It should print one line of JSON:
  `bash "<plugin folder>/hooks/run.cmd" session-start`

## The guard blocked a command

The pre-tool-guard hook stops a few commands that are hard to undo. It tells Claude which rule
was hit; Claude should ask you for a yes in the conversation. The rules are `force-push`,
`protected-push` (main, master, and the Release branch in `STATE.md`), `hard-reset` (on a
shared branch, or to `origin/...`), `recursive-delete` (the repository root, your home, `.git`,
a drive root), `no-verify` and `secret-file` (`.env`, `*.pem`, `*.key`, `id_rsa` and similar;
`.env.example` is fine). `git push --force-with-lease` to your own feature branch, and
`rm -rf node_modules`, go through.

- After your yes, Claude runs the same command with a comment at the end, such as
  `git push --force-with-lease origin main # orbit-allow: protected-push`. The comment names
  one rule; it must be a real comment, not text inside a quote.
- For R&D, set `ORBIT_PROFILE=light` (or `- Strictness: light` in `STATE.md`): the guard then
  warns instead of blocking. `ORBIT_GUARD=off` turns it off. `ORBIT_PROTECTED_BRANCHES="main trunk"`
  changes the protected branch names.
- The guard splits a command like a shell does, so words inside a quoted commit message are not
  matched. It cannot see inside a script file or a variable, so it is a safety net, not a wall.
- Hooks that read the session end (`save-state`, `collect-lessons`) need the same Git Bash as the
  session-start hook on Windows; `collect-lessons` also needs `python`, `python3` or `py` (a
  Python 3 that really runs, not the Store shortcut) and does nothing without one.

## The team view is empty or out of date

`board.html` is a snapshot. Run `/orbit board` (or `python skills/build/board.py` from the product's
root) for a fresh one; it only reads the product's files. It needs Python 3 and a `docs/orbit/STATE.md`.
No cards means `tasks.md` has no table with an `ID` and a `Task` column. No budget section means there
is no `budgets.md`. Cards show as checked out only while a claim file exists in `docs/orbit/checkout/`.

## An agent says a card is held, or a role is stopped

- **A card is held** by an agent that is gone: run `python skills/build/checkout.py list`. A claim older
  than eight hours is stale and the next claim takes it over. To free it sooner, the owner runs
  `release <card-id> --agent <holder> --force`.
- **A role is stopped by its budget**: `python skills/build/budgets.py status` shows the numbers. Raise
  the limit in `docs/orbit/budgets.md` (and add a Decision row to the journal), or stop. Exit code 2
  from `check` means the file itself has a bad line (a limit of 0, a word, an unknown role); the
  message names the line. Fix it; it is not read as "no limit".

## Claude refuses to skip the tests

That is the build stage's rule. If you really want to skip a test for one change, say so
plainly ("skip the test for this change, I accept the risk"). Claude will say what the test
would protect, do it your way and record the decision in `STATE.md`.

## It started Ignite on a product that already has docs

`/orbit` looks for `docs/orbit/STATE.md` in the folder Claude Code was started in. Start
Claude Code from the repository's root folder, or move the file there.

## "Blueprint can't start: Ignite is not approved"

The stage before is not marked `approved` in `STATE.md`. Run `/orbit status` to see what is
waiting, then answer that gate. If you approved it in an earlier session that did not record
it, say so and Claude will record it.

## A gate keeps asking again

Only an explicit yes passes. "Looks fine" plus a question counts as feedback. Answer the
question, then say "approved".

## The docs and the code disagree

Say which one is right. If the code is right, Claude updates the docs and marks dependent
stages `needs review`. If the docs are right, it adds a task to bring the code in line.

## Issues were not created after Assemble

Claude needs the GitHub CLI signed in (`gh auth status`) and a repository with issues turned
on. It asks before creating issues in a repository you have not named.

## A deploy step asks for something I don't want to give

Launch asks before anything that spends money, needs a payment method or touches a live
product. Say no, and it records the step as blocked in `STATE.md` with what is needed.
