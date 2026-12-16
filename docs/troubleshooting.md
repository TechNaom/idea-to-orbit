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
