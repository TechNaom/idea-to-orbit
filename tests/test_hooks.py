"""Offline tests for the hooks: the command guard, the state snapshots, the lesson candidates and the
strictness profile. No model calls, no network. Every hook is run for real through Git Bash (Windows) or bash.

Run alone:  python -m unittest tests.test_hooks   (from the repository root), or through tests/check.py.
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOOKS = ROOT / "hooks"
SESSIONS = ROOT / "tests" / "fixtures" / "sessions"


def find_bash() -> str | None:
    if os.name == "nt":
        for p in [r"C:\Program Files\Git\bin\bash.exe", os.path.expandvars(r"%LOCALAPPDATA%\Programs\Git\bin\bash.exe")]:
            if os.path.exists(p):
                return p
    return shutil.which("bash")


BASH = find_bash()
TMP = tempfile.TemporaryDirectory(prefix="orbit hooks ")  # a space in the path, on purpose
BASE = pathlib.Path(TMP.name)
FAKE_HOME = BASE / "home" / "someone"
FAKE_HOME.mkdir(parents=True)


def git(repo: pathlib.Path, *args: str) -> str:
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.test",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.test")
    return subprocess.run(["git", "-C", str(repo), *args], env=env, capture_output=True, text=True, check=True).stdout


def make_repo(name: str, branch: str = "main", state: str | None = None) -> pathlib.Path:
    repo = BASE / name
    repo.mkdir(parents=True)
    git(repo, "init", "-q", "-b", "main")
    git(repo, "commit", "-q", "--allow-empty", "-m", "first commit")
    if branch != "main":
        git(repo, "checkout", "-q", "-b", branch)
    if state is not None:
        (repo / "docs" / "orbit").mkdir(parents=True)
        (repo / "docs" / "orbit" / "STATE.md").write_text(state, encoding="utf-8", newline="")
    return repo


STATE = """# Product state: Example App

Started: 2026-10-01

## Current

- Stage: build
- Status: in progress
{extra}
## Settings

- Code host: github
- Work branch: {work}
- Release branch: {release}

## In flight

- {inflight}

## Open questions

- None.

## Log

- 2026-10-01 ignite started.
"""


def state_text(extra: str = "", work: str = "main", release: str = "main", inflight: str = "none") -> str:
    return STATE.format(extra=extra, work=work, release=release, inflight=inflight)


def run_hook(name: str, payload, project: pathlib.Path, env_extra: dict | None = None,
             launcher: bool = False) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith("ORBIT_") and k != "CLAUDE_PLUGIN_ROOT"}
    env.update(CLAUDE_PROJECT_DIR=str(project), HOME=str(FAKE_HOME), USERPROFILE=str(FAKE_HOME))
    env.update(env_extra or {})
    data = payload if isinstance(payload, str) else json.dumps(payload or {})
    argv = [BASH, str(HOOKS / "run.cmd"), name] if launcher else [BASH, str(HOOKS / name)]
    return subprocess.run(argv, input=data, cwd=project, env=env, capture_output=True, text=True,
                          encoding="utf-8", timeout=60)


def guard(command: str, project: pathlib.Path, env_extra: dict | None = None, tool: str = "Bash") -> subprocess.CompletedProcess:
    payload = {"hook_event_name": "PreToolUse", "tool_name": tool, "cwd": str(project),
               "tool_input": {"command": command}}
    return run_hook("pre-tool-guard", payload, project, env_extra)


def rule_of(run: subprocess.CompletedProcess):
    """The rule a blocked command broke, or None when it went through."""
    if run.returncode == 2:
        m = re.search(r"\(rule ([a-z-]+)\)", run.stderr)
        return m.group(1) if m else "?"
    return None


@unittest.skipUnless(BASH, "bash not found")
class GuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.on_main = make_repo("repo-main")
        cls.on_feat = make_repo("repo-feat", "feature/x")
        cls.detached = make_repo("repo-detached")
        git(cls.detached, "checkout", "-q", "--detach")
        cls.plain = BASE / "not-a-repo"
        cls.plain.mkdir()

    def check_all(self, cases: list) -> None:
        """cases: (command, repo, expected rule or None). Runs them side by side."""
        def one(case):
            command, repo, want = case
            return case, rule_of(guard(command, repo))
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(one, cases))
        bad = [f"{c!r} in {r.name}: expected {w}, got {g}" for (c, r, w), g in results if g != w]
        self.assertEqual(bad, [], "\n" + "\n".join(bad))

    def test_force_push_blocked(self):
        f, m = self.on_feat, self.on_main
        cases = [(c, r, "force-push") for c, r in [
            ("git push --force origin feat", f), ("git push -f origin feat", f), ("git push origin +feat", f),
            ("git push origin +HEAD:feat", f), ("git push -fu origin feat", f), ("git push --mirror", f),
            ("git -C some/repo push --force origin feat", f), ("git push --force origin feat && echo done", f),
            ("FOO=1 git push -f origin feat", f), ("sudo git push -f origin feat", f),
            ('"C:\\Program Files\\Git\\cmd\\git.exe" push -f origin feat', f),
            ("C:\\Git\\cmd\\GIT.EXE push --force origin feat", f), ("/usr/bin/git push -f origin feat", f),
            ('bash -c "git push -f origin feat"', f), ("sh -lc 'git push --force origin feat'", f),
            ('powershell -Command "git push --force origin feat"', f), ("pwsh -c 'git push -f origin feat'", f),
            ("cmd /c git push -f origin feat", f), ('eval "git push -f origin feat"', f),
            ("echo start; git push -f origin feat", f), ("git status\ngit push -f origin feat", f),
            ("git push --force-with-lease --force origin feat", f), ("git push -f", f),
            ("git fetch | cat; git push -f origin feat", f), ("git push -f origin feat", m),
        ]]
        self.check_all(cases)

    def test_protected_push_blocked(self):
        f, m = self.on_feat, self.on_main
        cases = [(c, f, "protected-push") for c in [
            "git push origin main", "git push origin master", "git push origin HEAD:main",
            "git push origin feat:refs/heads/main", "git push --delete origin main", "git push origin :main",
            "git push --force-with-lease origin main", "git push --all", "git push -u origin main",
            "git push origin feat main", "git push origin HEAD:master",
        ]] + [(c, m, "protected-push") for c in ["git push", "git push origin", "git push origin HEAD", "git push -u origin"]]
        self.check_all(cases)

    def test_hard_reset(self):
        f, m = self.on_feat, self.on_main
        self.check_all([
            ("git reset --hard", m, "hard-reset"), ("git reset --hard HEAD~2", m, "hard-reset"),
            ("git reset --hard origin/main", f, "hard-reset"), ("git reset --hard upstream/dev", f, "hard-reset"),
            ("git reset --hard HEAD~1", f, None), ("git reset --hard", f, None), ("git reset --soft HEAD~1", m, None),
            ("git reset HEAD file.txt", m, None), ("git reset --mixed HEAD~1", m, None),
            ("git reset --hard HEAD~1", self.detached, None), ("git reset --hard", self.plain, None),
        ])

    def test_recursive_delete(self):
        r = self.on_feat
        bad = ["rm -rf /", "rm -rf /*", "rm -rf ~", "rm -rf ~/", "rm -rf ~/*", 'rm -rf "$HOME"', "rm -rf $HOME/",
               "rm -rf ${HOME}", "rm -rf .", "rm -rf ./", "rm -rf *", "rm -rf ./*", "rm -rf ..", "rm -fr .git",
               "rm -r -f /", "rm --recursive --force /", "sudo rm -rf /", "rm -Rf /", "rm -rf /home", "rm -rf /etc",
               "Remove-Item -Recurse -Force C:\\", "Remove-Item -Recurse -Force ~",
               "Remove-Item -Recurse -Force $env:USERPROFILE", "Remove-Item -Path 'C:\\' -Recurse",
               "ri -r -fo .\\*", "rd /s /q C:\\", "rmdir /s /q .", "del /s /q *",
               "rm -rf C:/", "rm -rf /c/", "rm -rf %USERPROFILE%", "rm -rf /c/Windows", f'rm -rf "{r}"',
               f'rm -rf "{r}/"', f'rm -rf "{FAKE_HOME}"', f"rm -rf \"{str(FAKE_HOME).replace(chr(92), '/')}/\"",
               'bash -c "rm -rf /"', "echo x && rm -rf ~", "rm -rf node_modules ~"]
        ok = ["rm -rf node_modules", "rm -rf ./node_modules dist", "rm -rf build/*", "rm -rf /tmp/x",
              'rm -rf "$HOME/.cache/pip"', "rm -rf ~/projects/old", "rm -f file.txt", "rm file", "rm -r ../sibling",
              "rm -rf .venv", "rm -rf *.pyc", "Remove-Item -Recurse -Force .\\node_modules",
              "Remove-Item -Force x.txt", "Remove-Item .\\dist -Recurse", "rm -rf ./.git-backup", "rd /s /q build",
              "rmdir empty_dir", "del file.txt", "rm -rf /tmp/home", f'rm -rf "{r}/build"', f'rm -rf "{FAKE_HOME}/.cache"',
              "rm -rf C:/temp/x", "rm -rf /c/temp/x", 'echo "rm -rf /" > notes.txt',
              "git commit -m 'rm -rf / is how it started'", "ls -la ~", "rm -ri foo"]
        self.check_all([(c, r, "recursive-delete") for c in bad] + [(c, r, None) for c in ok])

    def test_no_verify(self):
        f = self.on_feat
        self.check_all([(c, f, "no-verify") for c in [
            "git commit --no-verify -m x", "git commit -n -m x", "git commit -nm x", "git commit -m x --no-verify",
            "git push --no-verify origin feat", "git -c core.hooksPath=/dev/null commit -m x",
            "git merge --no-verify other", "git commit -an", "git commit -m 'x' -n",
        ]] + [(c, f, None) for c in [
            'git commit -m "do not use --no-verify"', "git commit -m 'never -n'", "git commit -am 'skip --no-verify'",
            "git log -n 5", "git push -n origin feat", "git commit -m x", "git diff --stat",
            'git commit --message="--no-verify"', "git commit -F notes-about--no-verify.txt",
            "git -c user.name=t commit -m x",
        ]])

    def test_secret_files(self):
        f = self.on_feat
        bad = ["git add .env", "git add -f .env", "git add .env.local", "git add config/.env",
               "git add C:\\proj\\.env", "git add server.pem", "git add id_rsa", "git add -- .env",
               "git commit .env -m x", "git add keys/prod.key", "git add credentials.json", "git add a.txt .env",
               "git add prod.env", "git add *.env", "git add .env.production", "git stage .env",
               "git add ~/.ssh/id_ed25519", "git add cert.p12", "git add .netrc"]
        ok = ["git add .env.example", "git add .env.sample", "git add .env.template", "git add README.md src/",
              "git add -A", "git add .", "git rm --cached .env", 'git commit -m "remove .env from the repo"',
              "git add environment.md", "git add id_rsa.pub", "git add docs/keys.md", "git add src/env.py",
              "git add .envrc.md", "git status .env", "git diff .env", "git commit -m 'rotate server.pem'",
              "git add .gitignore", "git add dotenv.js"]
        self.check_all([(c, f, "secret-file") for c in bad] + [(c, f, None) for c in ok])

    def test_allowed_everyday_commands(self):
        f = self.on_feat
        ok = ["git push", "git push -u origin feat", "git push origin feat", "git push --force-with-lease origin feat",
              "git push --force-with-lease", "git push origin HEAD", "git push --tags", "git push origin v1.2.0",
              "git push origin feat:feat2", "git status", "git log --oneline", "git checkout -b feat2",
              "git branch -D old", "git stash", "git fetch --all", "git merge main", "git rebase main",
              "git pull --rebase", 'git commit -m "fix: never git push --force"', "git commit -m 'refs main'",
              'echo "git push -f"', 'grep -r "push --force" docs', "git commit -m x # fine", "ls -la",
              "echo $(git rev-parse HEAD)", "pytest -q && git commit -am wip", "npm run build", "python -m pytest",
              "git push origin 'feature/main-menu'", "git push origin main-menu", "git push origin feat/main",
              "docker rm -f web", "git remote add origin https://example.test/x.git", ""]
        self.check_all([(c, f, None) for c in ok])

    def test_inputs_that_are_not_commands_pass(self):
        for payload in ["", "not json", "{}", '{"tool_input": {}}', '{"tool_input": {"command": ""}}', "[1,2"]:
            run = run_hook("pre-tool-guard", payload, self.on_feat)
            self.assertEqual((run.returncode, run.stdout, run.stderr), (0, "", ""), repr(payload))

    def test_powershell_tool_and_json_escapes(self):
        f = self.on_feat
        self.assertEqual(rule_of(guard("git push --force origin feat", f, tool="PowerShell")), "force-push")
        self.assertEqual(rule_of(guard('git commit -m "a \\"quoted\\" word" && git push -f', f)), "force-push")
        self.assertIsNone(rule_of(guard('git commit -m "a \\"git push -f\\" quoted"', f)))
        self.assertEqual(rule_of(guard("Remove-Item -Recurse -Force C:\\", f)), "recursive-delete")

    def test_allow_comment(self):
        f = self.on_feat
        self.assertIsNone(rule_of(guard("git push -f origin feat # orbit-allow: force-push", f)))
        self.assertIsNone(rule_of(guard("git push -f origin feat  # please, orbit-allow: force-push", f)))
        self.assertEqual(rule_of(guard("git push -f origin feat # orbit-allow: no-verify", f)), "force-push")
        self.assertEqual(rule_of(guard("git push -f origin feat # fine", f)), "force-push")
        # a marker inside a quoted string, or glued to a word, is not a comment
        self.assertEqual(rule_of(guard('git push -f origin feat "# orbit-allow: force-push"', f)), "force-push")
        self.assertEqual(rule_of(guard("git push -f origin feat#orbit-allow:force-push", f)), "force-push")
        # one rule allowed, another still found
        self.assertEqual(rule_of(guard("git push -f origin main # orbit-allow: force-push", f)), "protected-push")
        self.assertIsNone(rule_of(guard("git push -f origin main # orbit-allow: force-push, protected-push", f)))
        # a marker on a later line allows the command above it
        self.assertIsNone(rule_of(guard("git push -f origin feat\n# orbit-allow: force-push", f)))

    def test_block_message_tells_claude_to_ask(self):
        run = guard("git push --force origin feat", self.on_feat)
        self.assertEqual(run.returncode, 2)
        for must in ("explicit yes", "owner", "orbit-allow: force-push", "Ask"):
            self.assertIn(must, run.stderr)
        self.assertEqual(run.stdout, "")

    def test_profiles(self):
        f = self.on_feat
        # light: a warning for Claude, the command goes through
        run = guard("git push -f origin feat", f, {"ORBIT_PROFILE": "light"})
        self.assertEqual(run.returncode, 0)
        ctx = json.loads(run.stdout)["hookSpecificOutput"]
        self.assertEqual(ctx["hookEventName"], "PreToolUse")
        self.assertIn("warning", ctx["additionalContext"])
        self.assertIn("force-push", ctx["additionalContext"])
        # the same through STATE.md, with a mixed-case value and a comment after it
        light = make_repo("repo-light", "feature/y", state_text("- Strictness: Light   <!-- strict | light -->\n"))
        self.assertEqual(guard("git push -f origin feat", light).returncode, 0)
        # the variable beats STATE.md
        self.assertEqual(rule_of(guard("git push -f origin feat", light, {"ORBIT_PROFILE": "strict"})), "force-push")
        # unknown values and an empty value mean strict
        for value in ("loose", "off", "", "lite"):
            self.assertEqual(rule_of(guard("git push -f origin feat", f, {"ORBIT_PROFILE": value})), "force-push", value)
        odd = make_repo("repo-odd", "feature/z", state_text("- Strictness: relaxed\n"))
        self.assertEqual(rule_of(guard("git push -f origin feat", odd)), "force-push")
        # the guard switch
        run = guard("git push -f origin feat", f, {"ORBIT_GUARD": "off"})
        self.assertEqual((run.returncode, run.stdout, run.stderr), (0, "", ""))

    def test_branches_from_state_and_env(self):
        rel = make_repo("repo-rel", "feature/r", state_text(release="release", work="dev"))
        self.assertEqual(rule_of(guard("git push origin release", rel)), "protected-push")
        self.assertIsNone(rule_of(guard("git push origin dev", rel)))   # the work branch takes pushes
        dev = make_repo("repo-dev", "dev", state_text(work="dev"))
        self.assertEqual(rule_of(guard("git reset --hard", dev)), "hard-reset")
        # a placeholder that was never filled in is ignored, not matched
        blank = make_repo("repo-blank", "feature/b", state_text(release="<branch>"))
        self.assertIsNone(rule_of(guard("git push origin feature/b", blank)))
        self.assertEqual(rule_of(guard("git push origin trunk", self.on_feat, {"ORBIT_PROTECTED_BRANCHES": "trunk"})),
                         "protected-push")
        self.assertIsNone(rule_of(guard("git push origin main", self.on_feat, {"ORBIT_PROTECTED_BRANCHES": "trunk"})))

    def test_launcher_runs_the_guard(self):
        payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(self.on_feat),
                   "tool_input": {"command": "git push -f origin feat"}}
        run = run_hook("pre-tool-guard", payload, self.on_feat, launcher=True)
        self.assertEqual(run.returncode, 2, run.stderr)


@unittest.skipUnless(BASH, "bash not found")
class BlockRecordTests(unittest.TestCase):
    """A blocked command leaves one line in docs/orbit/approvals.md for the team view."""

    def blocks(self, repo: pathlib.Path) -> list:
        text = (repo / "docs" / "orbit" / "approvals.md").read_text(encoding="utf-8")
        return [l for l in text.split("## Guard blocks", 1)[-1].splitlines() if l.startswith("- ")]

    def test_a_block_is_recorded_once_and_redacted(self):
        repo = make_repo("repo-rec", "feature/rec", state_text())
        cmd = "git push --force origin feat --token ghp_" + "A" * 20
        for _ in range(2):  # the same retry does not add a second line
            self.assertEqual(rule_of(guard(cmd, repo, {"ORBIT_NOW": "2026-12-01 10:00 UTC"})), "force-push")
        lines = self.blocks(repo)
        self.assertEqual(len(lines), 1, lines)
        self.assertIn("2026-12-01 10:00 UTC | force-push", lines[0])
        self.assertNotIn("ghp_", lines[0])
        self.assertEqual(rule_of(guard("git commit -m x --no-verify", repo)), "no-verify")
        self.assertEqual(len(self.blocks(repo)), 2)

    def test_only_the_last_few_are_kept(self):
        repo = make_repo("repo-rec-keep", "feature/rec", state_text())
        for cmd in ["git push --force origin feat", "git commit --no-verify -m x", "git add .env", "git reset --hard origin/main"]:
            guard(cmd, repo, {"ORBIT_BLOCKS_KEEP": "3"})
        lines = self.blocks(repo)
        self.assertEqual(len(lines), 3)
        self.assertNotIn("force-push", " ".join(lines))
        self.assertIn("hard-reset", lines[-1])

    def test_nothing_written_without_a_product_or_when_allowed_or_light(self):
        plain = make_repo("repo-rec-none", "feature/rec")
        self.assertEqual(rule_of(guard("git push -f origin feat", plain)), "force-push")
        self.assertFalse((plain / "docs").exists())
        repo = make_repo("repo-rec-ok", "feature/rec", state_text())
        guard("git push -f origin feat # orbit-allow: force-push", repo)
        guard("git push -f origin feat", repo, {"ORBIT_PROFILE": "light"})
        guard("git status", repo)
        self.assertFalse((repo / "docs" / "orbit" / "approvals.md").exists())

    def test_an_unwritable_file_never_changes_the_block(self):
        repo = make_repo("repo-rec-bad", "feature/rec", state_text())
        (repo / "docs" / "orbit" / "approvals.md").mkdir()  # a folder where the file should be
        self.assertEqual(rule_of(guard("git push -f origin feat", repo)), "force-push")


@unittest.skipUnless(BASH, "bash not found")
class SnapshotTests(unittest.TestCase):
    def snap(self, repo, event="PreCompact", env=None):
        return run_hook("save-state", {"hook_event_name": event, "session_id": "s1"}, repo, env)

    def bullets(self, repo):
        text = (repo / "docs" / "orbit" / "STATE.md").read_text(encoding="utf-8")
        return [ln for ln in text.splitlines() if re.match(r"- \d{4}-\d\d-\d\d .*\(", ln)]

    def test_no_state_is_a_no_op(self):
        repo = make_repo("snap-none")
        run = self.snap(repo)
        self.assertEqual((run.returncode, run.stdout, run.stderr), (0, "", ""))
        self.assertFalse((repo / "docs").exists())
        bare = BASE / "snap-bare"
        bare.mkdir()
        self.assertEqual(self.snap(bare).returncode, 0)
        self.assertEqual(list(bare.iterdir()), [])

    def test_snapshot_content_and_idempotence(self):
        repo = make_repo("snap-one", state=state_text("- Task: T4 retry the upload\n"))
        (repo / "a.txt").write_text("x", encoding="utf-8")
        (repo / "b.txt").write_text("y", encoding="utf-8")
        self.assertEqual(self.snap(repo, env={"ORBIT_NOW": "2026-12-01 10:00 UTC"}).returncode, 0)
        lines = self.bullets(repo)
        self.assertEqual(len(lines), 1)
        for must in ("2026-12-01 10:00 UTC", "(compact)", "stage: build", "task: T4 retry the upload",
                     "uncommitted files: 3", "last commit:", "first commit"):
            self.assertIn(must, lines[0])
        path = repo / "docs" / "orbit" / "STATE.md"
        text = path.read_text(encoding="utf-8")
        self.assertIn("## Snapshots", text)
        self.assertIn("## Log", text.split("## Snapshots")[0])           # the rest of the file is untouched
        self.assertTrue(text.startswith("# Product state: Example App"))
        # the same state a minute later is not saved again
        self.snap(repo, env={"ORBIT_NOW": "2026-12-01 10:01 UTC"})
        self.assertEqual(path.read_text(encoding="utf-8"), text)
        # a change is saved, and the session end is labelled
        (repo / "c.txt").write_text("z", encoding="utf-8")
        self.snap(repo, "SessionEnd", {"ORBIT_NOW": "2026-12-01 11:00 UTC"})
        lines = self.bullets(repo)
        self.assertEqual(len(lines), 2)
        self.assertIn("(end)", lines[1])
        self.assertIn("uncommitted files: 4", lines[1])

    def test_task_falls_back_to_the_first_item_in_flight(self):
        repo = make_repo("snap-flight", state=state_text(inflight="fix lane: login bug, step 2"))
        self.snap(repo)
        self.assertIn("task: fix lane: login bug, step 2", self.bullets(repo)[0])
        repo2 = make_repo("snap-flight-none", state=state_text())
        self.snap(repo2)
        self.assertIn("task: none recorded", self.bullets(repo2)[0])

    def test_only_the_last_n_are_kept(self):
        repo = make_repo("snap-keep", state=state_text())
        for i in range(7):
            (repo / f"f{i}.txt").write_text("x", encoding="utf-8")
            self.snap(repo, env={"ORBIT_NOW": f"2026-12-0{i + 1} 09:00 UTC", "ORBIT_SNAPSHOTS_KEEP": "3"})
        lines = self.bullets(repo)
        self.assertEqual(len(lines), 3)
        self.assertIn("2026-12-07", lines[-1])
        self.assertIn("2026-12-05", lines[0])
        # the default is 5; a bad value falls back to it
        repo2 = make_repo("snap-keep-default", state=state_text())
        for i in range(8):
            (repo2 / f"f{i}.txt").write_text("x", encoding="utf-8")
            self.snap(repo2, env={"ORBIT_NOW": f"2026-12-0{i + 1} 09:00 UTC", "ORBIT_SNAPSHOTS_KEEP": "many"})
        self.assertEqual(len(self.bullets(repo2)), 5)

    def test_secrets_are_redacted_and_size_is_bounded(self):
        repo = make_repo("snap-secret", state=state_text())
        token = "ghp_" + "EXAMPLE" * 4
        git(repo, "commit", "-q", "--allow-empty", "-m",
            f"deploy with token {token} for asha@example.test see https://host.example.test/x password=hunter22 "
            + "word " * 100)
        self.snap(repo)
        line = self.bullets(repo)[0]
        for leak in (token, "asha@example.test", "host.example.test", "hunter22"):
            self.assertNotIn(leak, line)
        self.assertTrue("[TOKEN]" in line or "[SECRET]" in line)
        self.assertLessEqual(len(line), 400)

    def test_windows_line_endings_are_kept(self):
        repo = make_repo("snap-crlf", state=state_text().replace("\n", "\r\n"))
        self.snap(repo)
        raw = (repo / "docs" / "orbit" / "STATE.md").read_bytes()
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""))
        self.assertIn(b"## Snapshots\r\n", raw)

    def test_a_section_in_the_middle_keeps_what_follows(self):
        text = state_text() + "\n## Snapshots\n\nintro\n\n- 2026-01-01 00:00 UTC (end) | old\n\n## Notes\n\nkeep me\n"
        repo = make_repo("snap-middle", state=text)
        self.snap(repo)
        out = (repo / "docs" / "orbit" / "STATE.md").read_text(encoding="utf-8")
        self.assertIn("keep me", out)
        self.assertEqual(len(self.bullets(repo)), 2)
        self.assertLess(out.index("## Snapshots"), out.index("## Notes"))

    def test_session_start_shows_the_last_snapshot_and_the_profile(self):
        repo = make_repo("snap-start", state=state_text())
        self.snap(repo)
        ctx = json.loads(run_hook("session-start", None, repo).stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("Last saved snapshot", ctx)
        self.assertIn("stage: build", ctx)
        self.assertIn("Strictness: strict", ctx)
        self.assertIn("Every gate needs its own yes", ctx)
        clean = make_repo("snap-start-clean", state=state_text())
        ctx = json.loads(run_hook("session-start", None, clean).stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertNotIn("Last saved snapshot", ctx)

    def test_session_start_announces_the_profile(self):
        repo = make_repo("profile-start", state=state_text("- Strictness: light\n"))
        ctx = json.loads(run_hook("session-start", None, repo).stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("Strictness: light", ctx)
        self.assertIn("approve several gates in one yes", ctx)
        out = run_hook("session-start", None, repo, {"ORBIT_PROFILE": "strict"}).stdout
        self.assertIn("Strictness: strict", json.loads(out)["hookSpecificOutput"]["additionalContext"])
        out = run_hook("session-start", None, repo, {"ORBIT_PROFILE": "bogus"}).stdout
        self.assertIn("Strictness: strict", json.loads(out)["hookSpecificOutput"]["additionalContext"])


JOURNAL = """# Journal: Example App

| When | Kind | What | Commit |
|---|---|---|---|
| 2026-11-20 10:00 | Roadblock | **A thing happened.** Cause: x. Cleared: y. | - |
"""


@unittest.skipUnless(BASH, "bash not found")
class LessonTests(unittest.TestCase):
    def end(self, repo, transcript, env=None):
        payload = {"hook_event_name": "SessionEnd", "session_id": "s1", "transcript_path": str(transcript),
                   "reason": "other"}
        return run_hook("collect-lessons", payload, repo, dict({"ORBIT_NOW": "2026-12-02"}, **(env or {})))

    def product(self, name, journal=JOURNAL):
        repo = make_repo(name, state=state_text())
        if journal is not None:
            (repo / "docs" / "orbit" / "JOURNAL.md").write_text(journal, encoding="utf-8", newline="")
        return repo

    def test_no_journal_is_a_no_op(self):
        repo = self.product("les-none", journal=None)
        run = self.end(repo, SESSIONS / "s1-demo.jsonl")
        self.assertEqual((run.returncode, run.stdout, run.stderr), (0, "", ""))
        self.assertFalse((repo / "docs" / "orbit" / "JOURNAL.md").exists())
        bare = BASE / "les-bare"
        bare.mkdir()
        self.assertEqual(self.end(bare, SESSIONS / "s1-demo.jsonl").returncode, 0)
        self.assertEqual(list(bare.iterdir()), [])

    def test_candidates_are_added_redacted_and_idempotent(self):
        repo = self.product("les-one")
        journal = repo / "docs" / "orbit" / "JOURNAL.md"
        self.assertEqual(self.end(repo, SESSIONS / "s1-demo.jsonl").returncode, 0)
        text = journal.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(JOURNAL))                      # the journal table is untouched
        self.assertIn("## Candidates", text)
        for want in ("2026-12-02 [s:s1-demo] command run 3 times", "pytest -q tests/test_import.py",
                     "refused 2 times", "owner corrected: no, don't push to main"):
            self.assertIn(want, text)
        for leak in ("ghp_", "asha.k", "ledgerlite.example", "github.example", "/home/ravi"):
            self.assertNotIn(leak, text)
        again = self.end(repo, SESSIONS / "s1-demo.jsonl", {"ORBIT_NOW": "2026-12-03"})
        self.assertEqual(again.returncode, 0)
        self.assertEqual(journal.read_text(encoding="utf-8"), text)    # nothing twice, even a day later

    def test_second_session_adds_only_its_own_lines(self):
        repo = self.product("les-two")
        self.end(repo, SESSIONS / "s1-demo.jsonl")
        self.end(repo, SESSIONS / "s2-demo.jsonl")
        text = (repo / "docs" / "orbit" / "JOURNAL.md").read_text(encoding="utf-8")
        self.assertEqual(text.count("## Candidates"), 1)
        self.assertIn("[s:s2-demo]", text)
        self.assertIn("No module named build", text)

    def test_the_list_is_bounded(self):
        repo = self.product("les-keep")
        self.end(repo, SESSIONS / "s1-demo.jsonl", {"ORBIT_CANDIDATES_KEEP": "2"})
        text = (repo / "docs" / "orbit" / "JOURNAL.md").read_text(encoding="utf-8")
        self.assertEqual(len([ln for ln in text.splitlines() if ln.startswith("- 2026-12-02")]), 2)

    def test_missing_or_quiet_transcripts_change_nothing(self):
        repo = self.product("les-quiet")
        journal = repo / "docs" / "orbit" / "JOURNAL.md"
        quiet = BASE / "quiet.jsonl"
        quiet.write_text(json.dumps({"type": "user", "message": {"content": "hello"}}) + "\n", encoding="utf-8")
        for transcript in (BASE / "missing.jsonl", quiet):
            self.assertEqual(self.end(repo, transcript).returncode, 0)
            self.assertEqual(journal.read_text(encoding="utf-8"), JOURNAL)
        self.assertEqual(run_hook("collect-lessons", "not json", repo).returncode, 0)

    def test_secrets_in_a_transcript_never_reach_the_journal(self):
        repo = self.product("les-secret")
        token = "ghp_" + "EXAMPLE" * 4
        rows = [
            {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": f"t{i}", "name": "Bash",
                                                           "input": {"command": f"deploy --token {token} --user asha@example.test"}}]}}
            for i in range(3)
        ] + [
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{i}", "is_error": True,
                                                      "content": "Permission denied for password=hunter22 at C:\\Users\\asha\\work"}]}}
            for i in range(3)
        ]
        transcript = BASE / "secret.jsonl"
        transcript.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        self.end(repo, transcript)
        text = (repo / "docs" / "orbit" / "JOURNAL.md").read_text(encoding="utf-8")
        self.assertIn("## Candidates", text)
        for leak in (token, "asha", "hunter22", "example.test"):
            self.assertNotIn(leak, text)

    def test_the_scanner_has_a_candidates_mode_with_no_leaks(self):
        scanner = str(ROOT / "skills" / "learn" / "scan_sessions.py")
        run = subprocess.run(["python", scanner, "--transcript", str(SESSIONS / "s1-demo.jsonl"), "--candidates"],
                             capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("[s:s1-demo]", run.stdout)
        for leak in ("ghp_", "asha.k", "ledgerlite.example"):
            self.assertNotIn(leak, run.stdout)
        bad = subprocess.run(["python", scanner, "--transcript", str(SESSIONS / "nope.jsonl"), "--candidates"],
                             capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1)


class RedactTests(unittest.TestCase):
    @unittest.skipUnless(BASH, "bash not found")
    def test_shell_redaction_matches_the_scanner(self):
        sample = ("token ghp_" + "A" * 20 + " glpat-" + "b" * 20 + " sk-" + "c" * 20 + " AKIA" + "D" * 16 +
                  " user@example.test https://x.example.test/p 10.1.2.3 C:\\Users\\bob\\x /home/bob/y password: abc "
                  + "Z" * 45)
        script = f'. "{(HOOKS / "lib" / "common.sh").as_posix()}"; printf "%s" "$1" | redact'
        out = subprocess.run([BASH, "-c", script, "x", sample], capture_output=True, text=True, encoding="utf-8").stdout
        for leak in ("ghp_", "glpat-", "sk-", "AKIA", "user@", "example.test", "10.1.2.3", "bob", "abc", "ZZZZZZ"):
            self.assertNotIn(leak, out)
        for mark in ("[TOKEN]", "[EMAIL]", "[URL]", "[IP]", "[PATH]", "[SECRET]", "[LONG-VALUE]"):
            self.assertIn(mark, out)


if __name__ == "__main__":
    unittest.main()
