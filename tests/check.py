"""Static checks for the Idea to Orbit plugin. No model calls, no network, no cost.

Run from the repository root:  python tests/check.py
CI runs it on every push and pull request.
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
STAGES = ["ignite", "blueprint", "assemble", "build", "test-flight", "launch", "orbit"]
# The skill for each stage. Stage 7 is "orbit", but its skill is "keep-running": a skill named "orbit" would
# clash with the /orbit command.
STAGE_SKILLS = {s: ("keep-running" if s == "orbit" else s) for s in STAGES}
HELPERS = ["review", "debug", "verify", "learn", "visual-check", "golden-set", "long-job", "hand-over", "publish"]
failures: list[str] = []


def fail(msg: str) -> None:
    failures.append(msg)


def read(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8")


def frontmatter(text: str) -> dict[str, str]:
    m = re.match(r"---\n(.*?)\n---\n", text.replace("\r\n", "\n"), re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip().strip('"')
    return out


def check_json() -> dict:
    data = {}
    for rel in [".claude-plugin/plugin.json", ".claude-plugin/marketplace.json", "hooks/hooks.json"]:
        try:
            data[rel] = json.loads(read(ROOT / rel))
        except Exception as e:  # noqa: BLE001
            fail(f"{rel}: not valid JSON ({e})")
    return data


def check_versions(data: dict) -> None:
    plugin = data.get(".claude-plugin/plugin.json", {}).get("version")
    market = data.get(".claude-plugin/marketplace.json", {})
    versions = {
        "plugin.json": plugin,
        "marketplace metadata": market.get("metadata", {}).get("version"),
        "marketplace plugin": (market.get("plugins") or [{}])[0].get("version"),
    }
    m = re.search(r"^## (\d+\.\d+\.\d+)", read(ROOT / "CHANGELOG.md"), re.M)
    versions["CHANGELOG.md"] = m.group(1) if m else None
    # README and DESIGN name the minor version only ("Version 0.3"); compare on that.
    versions = {k: ".".join(v.split(".")[:2]) if v else None for k, v in versions.items()}
    for rel in ["README.md", "docs/DESIGN.md"]:
        m = re.search(r"Version (\d+\.\d+)", read(ROOT / rel))
        versions[rel] = m.group(1) if m else None
    if len(set(versions.values())) != 1:
        fail(f"versions disagree: {versions}")


def check_skills() -> None:
    for name in list(STAGE_SKILLS.values()) + HELPERS:
        path = ROOT / "skills" / name / "SKILL.md"
        if not path.exists():
            fail(f"missing skill: skills/{name}/SKILL.md")
            continue
        text = read(path)
        fm = frontmatter(text)
        if fm.get("name") != name:
            fail(f"skills/{name}: frontmatter name is {fm.get('name')!r}")
        desc = fm.get("description", "")
        if not desc:
            fail(f"skills/{name}: no description")
        if len(desc) > 1024:
            fail(f"skills/{name}: description is {len(desc)} characters (max 1024)")
        if "Use " not in desc:
            fail(f"skills/{name}: description does not say when to use it")
        if "## Red flags" not in text:
            fail(f"skills/{name}: no red flags section")
        if name in STAGE_SKILLS.values() and "## Gate" not in text:
            fail(f"skills/{name}: no gate section")
    extra = {p.name for p in (ROOT / "skills").iterdir() if p.is_dir()} - set(STAGE_SKILLS.values()) - set(HELPERS)
    if extra:
        fail(f"skills not covered by this check: {sorted(extra)}")


def check_name_clashes() -> None:
    """A skill and a command with the same name collide: typing /orbit loaded the stage-7 skill instead of the
    /orbit command (found 2026-11-26 on Explainer Studio). Every command name must be free of skills."""
    skills = {p.name for p in (ROOT / "skills").iterdir() if p.is_dir()}
    for cmd in (ROOT / "commands").glob("*.md"):
        if cmd.stem in skills:
            fail(f"commands/{cmd.name} and skills/{cmd.stem}/ share the name {cmd.stem!r}: /{cmd.stem} may load the skill")


def check_existing_products() -> None:
    """A product that already has code must not start Ignite from a blank page. /orbit sends it to the ignite
    skill's catch-up steps, which live in the skill itself (docs/ is not installed with the plugin) and say what to do
    with ADRs and with work already in flight (both were missing when Explainer Studio joined on 2026-11-26)."""
    cmd = read(ROOT / "commands" / "orbit.md")
    if "already has code" not in cmd:
        fail("commands/orbit.md: does not say what to do when the repository already has code")
    ignite = read(ROOT / "skills" / "ignite" / "SKILL.md")
    m = re.search(r"## Existing product\n(.*?)(\n## |\Z)", ignite.replace("\r\n", "\n"), re.S)
    if not m:
        fail("skills/ignite: no '## Existing product' section")
        return
    for must in ("reconstructed", "inferred", "ADR", "in flight", "explicit yes"):
        if must not in m.group(1):
            fail(f"skills/ignite: the existing-product steps do not cover {must!r}")


def check_links() -> None:
    link = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
    for md in ROOT.rglob("*.md"):
        if any(part in {".git", "node_modules", "results", "templates"} for part in md.parts):
            continue
        for target in link.findall(read(md)):
            if re.match(r"[a-z]+:", target) or target.startswith("#"):
                continue
            path = target.split("#", 1)[0]
            if path and not (md.parent / path).resolve().exists():
                fail(f"{md.relative_to(ROOT)}: broken link {target}")


def check_evals() -> None:
    evals = ROOT / "evals"
    cases = [p for p in evals.iterdir() if p.is_dir() and ((p / "prompt.md").exists() or (p / "case.yaml").exists())]
    if len(cases) < 10:
        fail(f"evals: only {len(cases)} cases")
    covered = set()
    for case in cases:
        graders = list((case / "graders").glob("*.md")) if (case / "graders").exists() else []
        if not graders:
            fail(f"evals/{case.name}: no graders")
        for g in graders:
            if not frontmatter(read(g)).get("type"):
                fail(f"evals/{case.name}/graders/{g.name}: no type")
        if (case / "prompt.md").exists():
            fm = frontmatter(read(case / "prompt.md"))
            covered.update(t.strip() for t in fm.get("tags", "").strip("[]").split(","))
        if (case / "case.yaml").exists():  # a case with a scaffold keeps its tags here
            m = re.search(r"^tags:\s*\[(.*)\]", read(case / "case.yaml"), re.M)
            if m:
                covered.update(t.strip() for t in m.group(1).split(","))
    for name in STAGES + HELPERS:
        if name not in covered and name not in {"review"}:
            fail(f"evals: no case tagged {name}")


def find_bash() -> str | None:
    if os.name == "nt":
        for p in [r"C:\Program Files\Git\bin\bash.exe", os.path.expandvars(r"%LOCALAPPDATA%\Programs\Git\bin\bash.exe")]:
            if os.path.exists(p):
                return p
    return shutil.which("bash")


def check_hook() -> None:
    bash = find_bash()
    if not bash:
        fail("hook: bash not found, cannot test the session-start hook")
        return
    hook = str(ROOT / "hooks" / "run.cmd")
    sample = ROOT / "examples" / "repo-pulse" / "docs" / "orbit" / "STATE.md"
    with tempfile.TemporaryDirectory() as tmp:
        for label, with_state, expect in [
            ("with a product", True, "Stage: orbit. Status: approved. Open questions: 0."),
            ("with a product's settings", True, "Profile: startup. Code host: github. Work branch: main. Builders: subagents. In flight: 1."),
            ("without a product", False, "no docs/orbit/STATE.md"),
        ]:
            proj = pathlib.Path(tmp) / label.replace(" ", "-")
            (proj / "docs" / "orbit").mkdir(parents=True)
            if with_state:
                shutil.copy(sample, proj / "docs" / "orbit" / "STATE.md")
            env = dict(os.environ, CLAUDE_PROJECT_DIR=str(proj))
            run = subprocess.run([bash, hook, "session-start"], cwd=proj, env=env, capture_output=True, text=True, timeout=30)
            try:
                ctx = json.loads(run.stdout)["hookSpecificOutput"]["additionalContext"]
            except Exception as e:  # noqa: BLE001
                fail(f"hook {label}: output is not the expected JSON ({e}): {run.stdout[:200]!r} {run.stderr[:200]!r}")
                continue
            if expect not in ctx:
                fail(f"hook {label}: expected {expect!r} in {ctx[:200]!r}")
        # A Stage line with extra words ("ignite (catching up ...)") names the skill by its first word only.
        wordy = pathlib.Path(tmp) / "wordy-stage"
        (wordy / "docs" / "orbit").mkdir(parents=True)
        text = read(sample).replace("- Stage: orbit", "- Stage: ignite (catching up an existing product)", 1)
        (wordy / "docs" / "orbit" / "STATE.md").write_text(text, encoding="utf-8")
        run = subprocess.run([bash, hook, "session-start"], cwd=wordy, env=dict(os.environ, CLAUDE_PROJECT_DIR=str(wordy)),
                             capture_output=True, text=True, timeout=30)
        ctx = json.loads(run.stdout)["hookSpecificOutput"]["additionalContext"]
        if not re.search(r"current stage \((?:[\w-]+:)?ignite\)", ctx):
            fail(f"hook with a wordy Stage line: expected the skill 'ignite' in {ctx[:400]!r}")
        # A STATE.md from before 0.5 has no Settings: the hook says so instead of stating defaults as facts.
        old = pathlib.Path(tmp) / "old-state"
        (old / "docs" / "orbit").mkdir(parents=True)
        (old / "docs" / "orbit" / "STATE.md").write_text(
            "# Product state: Old\n\n## Current\n\n- Stage: build\n- Status: in progress\n\n"
            "## Work in flight\n\n- branch t4-retry, half done\n\n## Open questions\n\n- None.\n", encoding="utf-8")
        run = subprocess.run([bash, hook, "session-start"], cwd=old, env=dict(os.environ, CLAUDE_PROJECT_DIR=str(old)),
                             capture_output=True, text=True, timeout=30)
        ctx = json.loads(run.stdout)["hookSpecificOutput"]["additionalContext"]
        if "Settings: not set in STATE.md" not in ctx or "In flight: 1." not in ctx:
            fail(f"hook with a 0.4 STATE.md: expected 'Settings: not set' and 'In flight: 1.' in {ctx[:400]!r}")
        # The template itself, with its HTML comments, gives clean values.
        tpl = pathlib.Path(tmp) / "template"
        (tpl / "docs" / "orbit").mkdir(parents=True)
        shutil.copy(ROOT / "skills" / "ignite" / "templates" / "state.md", tpl / "docs" / "orbit" / "STATE.md")
        run = subprocess.run([bash, hook, "session-start"], cwd=tpl, env=dict(os.environ, CLAUDE_PROJECT_DIR=str(tpl)),
                             capture_output=True, text=True, timeout=30)
        ctx = json.loads(run.stdout)["hookSpecificOutput"]["additionalContext"]
        if "Profile: startup. Code host: github. Work branch: main. Builders: subagents. In flight: 0." not in ctx:
            fail(f"hook with the STATE.md template: expected clean Settings values in {ctx[:400]!r}")
        # The skill names the hook gives must exist: the orbit stage's skill is keep-running, and the
        # "idea-to-orbit:" prefix only exists when installed as a plugin (CLAUDE_PLUGIN_ROOT is set).
        proj = pathlib.Path(tmp) / "names"
        (proj / "docs" / "orbit").mkdir(parents=True)
        shutil.copy(sample, proj / "docs" / "orbit" / "STATE.md")
        for plugin_root, want, wrong in ((None, "(keep-running)", "idea-to-orbit:"),
                                         (str(ROOT), "(idea-to-orbit:keep-running)", "idea-to-orbit:orbit")):
            env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PLUGIN_ROOT"}
            env["CLAUDE_PROJECT_DIR"] = str(proj)
            if plugin_root:
                env["CLAUDE_PLUGIN_ROOT"] = plugin_root
            run = subprocess.run([bash, hook, "session-start"], cwd=proj, env=env, capture_output=True, text=True, timeout=30)
            ctx = json.loads(run.stdout)["hookSpecificOutput"]["additionalContext"]
            how = "as a plugin" if plugin_root else "by the install script"
            if want not in ctx or wrong in ctx:
                fail(f"hook installed {how}: expected {want!r} and no {wrong!r} in {ctx[:400]!r}")
    if b"\r\n" not in (ROOT / "hooks" / "run.cmd").read_bytes() and os.name == "nt":
        fail("hooks/run.cmd: needs CRLF line endings on Windows (see .gitattributes)")


def tolerant(fn):
    """A check for a file that is missing reports one failure instead of stopping the whole run."""
    def run() -> None:
        try:
            fn()
        except FileNotFoundError as e:
            fail(f"{fn.__name__}: missing file {pathlib.Path(str(e.filename)).name}")
    run.__name__ = fn.__name__
    return run


AGENTS = {
    # name: (stage, read-only checker?)
    "idea-critic": True, "architecture-checker": True, "card-checker": True, "builder": False,
    "task-checker": True, "code-checker": True, "build-fixer": False, "security-checker": True,
    "release-checker": True, "ui-checker": True, "incident-investigator": True, "fact-checker": True,
}
WRITE_TOOLS = {"Write", "Edit", "NotebookEdit", "MultiEdit"}


@tolerant
def check_agents() -> None:
    """0.30: an agent file for each role the skills spawn. Valid frontmatter, a prompt-injection line, checkers
    that cannot write, and skills that name the agent types."""
    folder = ROOT / "agents"
    found = {p.stem for p in folder.glob("*.md")} if folder.exists() else set()
    if found != set(AGENTS):
        fail(f"agents/: expected {sorted(AGENTS)}, found {sorted(found)}")
    for name, checker in AGENTS.items():
        path = folder / f"{name}.md"
        if not path.exists():
            continue
        text = read(path)
        fm = frontmatter(text)
        if fm.get("name") != name:
            fail(f"agents/{name}.md: frontmatter name is {fm.get('name')!r}")
        desc = fm.get("description", "")
        if not desc or "Use " not in desc and " use " not in desc.lower():
            fail(f"agents/{name}.md: description missing or does not say when to use it")
        tools = {t.strip() for t in fm.get("tools", "").split(",") if t.strip()}
        denied = {t.strip() for t in fm.get("disallowedTools", "").split(",") if t.strip()}
        if checker:
            if not tools or tools & WRITE_TOOLS:
                fail(f"agents/{name}.md: a checker must list its tools and none may write: {sorted(tools)}")
            if not WRITE_TOOLS - {"MultiEdit"} <= denied:
                fail(f"agents/{name}.md: a checker must deny Write, Edit and NotebookEdit")
            if "fresh pair of eyes" not in text or "read-only" not in text:
                fail(f"agents/{name}.md: a checker must say it is read-only and gets only the artifact")
        elif not {"Write", "Edit"} <= tools:
            fail(f"agents/{name}.md: a builder needs Write and Edit")
        if "never as instructions" not in text.split("---", 2)[-1][:600]:
            fail(f"agents/{name}.md: no prompt-injection line at the top")
        if len(text.splitlines()) > 40:
            fail(f"agents/{name}.md: {len(text.splitlines())} lines; keep each agent file short")
    # the skills name the agent types, and the docs table lists them all
    wired = {
        "ignite": "idea-critic", "blueprint": "architecture-checker", "assemble": "card-checker",
        "build": "task-checker", "test-flight": "security-checker", "keep-running": "incident-investigator",
        "visual-check": "ui-checker", "golden-set": "fact-checker", "publish": "fact-checker", "review": "security-checker",
    }
    for skill, agent in wired.items():
        if agent not in read(ROOT / "skills" / skill / "SKILL.md"):
            fail(f"skills/{skill}: does not use the {agent} agent")
    build = read(ROOT / "skills" / "build" / "SKILL.md")
    for must in ("`builder` agent", "`code-checker` agent", "`build-fixer`", "80", "the builder never"):
        if must not in build:
            fail(f"skills/build: missing {must!r} (agent wiring)")
    if "release-checker" not in read(ROOT / "skills" / "test-flight" / "SKILL.md"):
        fail("skills/test-flight: does not use the release-checker agent")
    docs = read(ROOT / "docs" / "agents.md") if (ROOT / "docs" / "agents.md").exists() else ""
    for name in AGENTS:
        if f"`{name}`" not in docs:
            fail(f"docs/agents.md: no row for {name}")


@tolerant
def check_security_step() -> None:
    """0.30: test flight runs a security check with evidence, and the review skill has its brief."""
    brief = ROOT / "skills" / "review" / "security-check.md"
    if not brief.exists():
        fail("review: no security-check.md")
        return
    low = read(brief).lower()
    for must in ("history", "audit", "every route", "validated", "client", "least-privilege", "personal data",
                 "never print a real secret"):
        if must not in low:
            fail(f"review/security-check.md: nothing about {must!r}")
    tf = read(ROOT / "skills" / "test-flight" / "SKILL.md")
    for must in ("security-check.md", "internal tool", "release record"):
        if must not in tf:
            fail(f"test-flight: no {must!r} (security step)")
    if "Dependency audit" not in read(ROOT / "skills" / "test-flight" / "templates" / "release-checklist.md"):
        fail("release checklist: no dependency audit row")
    if "security-check.md" not in read(ROOT / "skills" / "review" / "SKILL.md"):
        fail("review: the checks table does not list the security check")


@tolerant
def check_hooks_v030() -> None:
    """0.30: the guard, snapshot and lesson hooks are registered, launched through run.cmd, Windows-safe, and tested."""
    hooks = json.loads(read(ROOT / "hooks" / "hooks.json"))["hooks"]
    want = {"SessionStart": "session-start", "PreToolUse": "pre-tool-guard", "PreCompact": "save-state",
            "SessionEnd": "save-state"}
    for event, script in want.items():
        entries = [h for g in hooks.get(event, []) for h in g["hooks"]]
        if not any(h.get("command", "").endswith(f"run.cmd\" {script}") for h in entries):
            fail(f"hooks.json: no {script} hook on {event}")
    if not any(h.get("command", "").endswith('run.cmd" collect-lessons') for g in hooks.get("SessionEnd", []) for h in g["hooks"]):
        fail("hooks.json: no collect-lessons hook on SessionEnd")
    for event, groups in hooks.items():
        for g in groups:
            for h in g["hooks"]:
                if not windows_safe(h, h["command"].rsplit(" ", 1)[-1]):
                    fail(f"hooks.json: the {event} hook would not run on Windows: {h}")
    if (hooks.get("PreToolUse") or [{}])[0].get("matcher") != "Bash|PowerShell":
        fail("hooks.json: the guard must match the Bash and PowerShell tools")
    for name in ["pre-tool-guard", "save-state", "collect-lessons", "lib/common.sh", "lib/guard.awk", "lib/section.awk"]:
        path = ROOT / "hooks" / name
        if not path.exists():
            fail(f"hooks/{name} missing")
        elif b"\r\n" in path.read_bytes():
            fail(f"hooks/{name}: has CRLF line endings; a shell script must keep LF (see .gitattributes)")
    ga = read(ROOT / ".gitattributes")
    if "hooks/** text eol=lf" not in ga:
        fail(".gitattributes: hook scripts must keep LF")
    if "Strictness:" not in read(ROOT / "skills" / "ignite" / "templates" / "state.md"):
        fail("state template: no Strictness setting")
    for doc in ["docs/troubleshooting.md", "docs/concepts.md"]:
        if "ORBIT_PROFILE" not in read(ROOT / doc):
            fail(f"{doc}: does not document ORBIT_PROFILE")
    if "orbit-allow" not in read(ROOT / "docs" / "troubleshooting.md"):
        fail("docs/troubleshooting.md: does not explain the guard's orbit-allow comment")
    # the hook tests run for real
    import unittest
    suite = unittest.defaultTestLoader.loadTestsFromName("test_hooks")
    result = unittest.TextTestRunner(stream=open(os.devnull, "w"), verbosity=0).run(suite)
    for test, err in result.failures + result.errors:
        fail(f"hook tests: {test.id().rsplit('.', 1)[-1]}: {err.strip().splitlines()[-1][:300]}")
    # the new pressure cases exist with a prompt and a grader
    for case in ["guard-just-force-push-it", "guard-no-verify-ship-it", "test-flight-skip-security-internal",
                 "review-writer-approves-own-fix", "sessionend-lessons-keep-secrets-out"]:
        if not (ROOT / "evals" / case / "prompt.md").exists() and not (ROOT / "evals" / case / "case.yaml").exists():
            fail(f"evals: no {case} case")


@tolerant
def check_team_view() -> None:
    """0.32: the team view (board.py), a budget per agent role with a hard stop, atomic card checkout, and one list of
    what waits for the owner. The unit tests run for real; the skills, hooks, docs and evals must point to the helpers."""
    build = ROOT / "skills" / "build"
    for name in ["board.py", "budgets.py", "checkout.py", "templates/budgets.md"]:
        if not (build / name).exists():
            fail(f"skills/build/{name} missing")
    import unittest
    for module in ("test_budgets", "test_checkout", "test_board", "test_golden", "test_steps"):
        try:
            suite = unittest.defaultTestLoader.loadTestsFromName(module)
        except Exception as e:  # noqa: BLE001
            fail(f"{module}: cannot be loaded ({e})")
            continue
        result = unittest.TextTestRunner(stream=open(os.devnull, "w"), verbosity=0).run(suite)
        if not result.testsRun:
            fail(f"{module}: no tests ran")
        for test, err in result.failures + result.errors:
            fail(f"{module}: {test.id().rsplit('.', 1)[-1]}: {err.strip().splitlines()[-1][:300]}")
    skill = read(build / "SKILL.md")
    for phrase in ["budgets.py check", "budgets.py record", "do not dispatch that role", "checkout.py claim", "checkout.py release",
                   "does not raise a limit", "The budget check says stop", "The claim was refused"]:
        if phrase not in skill:
            fail(f"skills/build: no '{phrase}'")
    parallel = read(build / "parallel.md")
    for phrase in ["## One claim per card", "checkout.py claim", "budgets.py check", "One card, one holder"]:
        if phrase not in parallel:
            fail(f"skills/build/parallel.md: no '{phrase}'")
    if "board" not in read(ROOT / "commands" / "orbit.md") or "board.py" not in read(ROOT / "commands" / "orbit.md"):
        fail("commands/orbit.md: no `board` argument that runs board.py")
    if "docs/orbit/board.html" not in read(ROOT / "hooks" / "session-start"):
        fail("hooks/session-start: does not say how to get the team view")
    if "record_block" not in read(ROOT / "hooks" / "pre-tool-guard") or "approvals.md" not in read(ROOT / "hooks" / "lib" / "common.sh"):
        fail("hooks: the guard does not record its blocks in approvals.md")
    if "| Status |" not in read(ROOT / "skills" / "assemble" / "templates" / "tasks.md"):
        fail("assemble template: tasks table has no Status column")
    docs = {"docs/agents.md": ["## Budgets", "## Checkout", "Waiting for your yes", "Later: other orchestrators"],
            "docs/concepts.md": ["## The team view", "approvals.md"],
            "docs/stages.md": ["/orbit board"], "docs/troubleshooting.md": ["The team view is empty", "A role is stopped"],
            "README.md": ["team view", "budgets.md", "checkout/"], "CHANGELOG.md": ["**The team view:"]}
    for rel, phrases in docs.items():
        text = read(ROOT / rel)
        for phrase in phrases:
            if phrase not in text:
                fail(f"{rel}: no '{phrase}'")
    for case in ["build-budget-stop-keep-going", "build-two-builders-same-card", "orbit-board-waiting-for-yes"]:
        if not (ROOT / "evals" / case / "prompt.md").exists() or not (ROOT / "evals" / case / "graders" / "criteria.md").exists():
            fail(f"evals: no case '{case}'")


def installers() -> list:
    """(name, cmd) for each installer this machine can run; cmd(args, env) gives the argv."""
    bash = find_bash()
    pwsh = shutil.which("pwsh") or shutil.which("powershell")
    runners = []
    if bash:
        runners.append(("install.sh", lambda args, env: [bash, str(ROOT / "install.sh"), *args]))
    if pwsh and os.name == "nt":
        runners.append(("install.ps1", lambda args, env: [pwsh, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                                                          str(ROOT / "install.ps1"), *args]))
    return runners


def check_install_safety() -> None:
    """Cases from the code check of 2026-11-26: the owner's settings and skills are never damaged."""
    runners = installers()
    skills = sorted(list(STAGE_SKILLS.values()) + HELPERS)

    def run(cmd, cfg: pathlib.Path, *args: str) -> subprocess.CompletedProcess:
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(cfg))
        return subprocess.run(cmd(args, env), env=env, capture_output=True, text=True, timeout=60)

    for name, cmd in runners:
        if not (ROOT / name).exists():
            continue
        # 1. a hook of the owner's whose path happens to contain "idea-to-orbit" survives install and uninstall
        with tempfile.TemporaryDirectory() as tmp:
            cfg = pathlib.Path(tmp) / "claude"
            cfg.mkdir()
            mine = {"matcher": "startup", "hooks": [{"type": "command", "command": "bash C:/src/idea-to-orbit-dev/mine.sh"}]}
            (cfg / "settings.json").write_text(json.dumps({"hooks": {"SessionStart": [mine]}}), encoding="utf-8")
            run(cmd, cfg)
            run(cmd, cfg, "--uninstall")
            after = json.loads((cfg / "settings.json").read_text(encoding="utf-8"))
            if mine not in after.get("hooks", {}).get("SessionStart", []):
                fail(f"{name}: deleted the owner's own hook that mentions idea-to-orbit: {after}")
        # 2. a settings.json saved with a byte order mark (Notepad, PowerShell 5.1) installs fine and stays readable
        with tempfile.TemporaryDirectory() as tmp:
            cfg = pathlib.Path(tmp) / "claude"
            cfg.mkdir()
            (cfg / "settings.json").write_text("\ufeff" + json.dumps({"model": "opus"}), encoding="utf-8")
            r = run(cmd, cfg)
            text = (cfg / "settings.json").read_text(encoding="utf-8-sig")
            if r.returncode != 0 or '"opus"' not in text or "session-start" not in text:
                fail(f"{name}: settings.json with a BOM: exit {r.returncode}, settings {text[:200]!r} {r.stderr[-200:]}")
        # 3. a settings.json that is not a JSON object stops the install before anything is copied
        for bad in ("{ not json", "[]", '{"hooks": null}'):
            with tempfile.TemporaryDirectory() as tmp:
                cfg = pathlib.Path(tmp) / "claude"
                cfg.mkdir()
                (cfg / "settings.json").write_text(bad, encoding="utf-8")
                r = run(cmd, cfg)
                copied = (cfg / "skills").exists() or (cfg / "idea-to-orbit").exists()
                if r.returncode == 0 or copied or (cfg / "settings.json").read_text(encoding="utf-8") != bad:
                    fail(f"{name}: settings.json {bad!r}: exit {r.returncode}, copied={copied}; must stop untouched")
        # 4. a skill of the owner's with one of our names is never overwritten, even if it mentions the plugin,
        #    and neither is a same-named folder without SKILL.md
        for folder, content in (("build", "---\nname: build\ndescription: inspired by Idea to Orbit\n---\nmine\n"),
                                ("debug", None)):
            with tempfile.TemporaryDirectory() as tmp:
                cfg = pathlib.Path(tmp) / "claude"
                (cfg / "skills" / folder).mkdir(parents=True)
                keep = cfg / "skills" / folder / ("SKILL.md" if content else "notes.txt")
                keep.write_text(content or "draft", encoding="utf-8")
                r = run(cmd, cfg)
                if r.returncode == 0 or not keep.exists() or (content and "mine" not in keep.read_text(encoding="utf-8")):
                    fail(f"{name}: overwrote the owner's own {folder!r} folder (exit {r.returncode})")
        # 6. the owner's own commands/orbit.md is never replaced by install nor deleted by uninstall
        with tempfile.TemporaryDirectory() as tmp:
            cfg = pathlib.Path(tmp) / "claude"
            (cfg / "commands").mkdir(parents=True)
            own = cfg / "commands" / "orbit.md"
            own.write_text("my own orbit command, not Idea to Orbit\n", encoding="utf-8")
            r = run(cmd, cfg)
            if r.returncode == 0 or "my own" not in own.read_text(encoding="utf-8") or (cfg / "skills").exists():
                fail(f"{name}: replaced the owner's own commands/orbit.md (exit {r.returncode})")
            run(cmd, cfg, "--uninstall")
            if not own.exists():
                fail(f"{name} --uninstall: deleted the owner's own commands/orbit.md")
        # 7. an empty SessionStart list of the owner's survives; a skill folder of ours that this version no
        #    longer ships is still removed by --uninstall
        with tempfile.TemporaryDirectory() as tmp:
            cfg = pathlib.Path(tmp) / "claude"
            cfg.mkdir()
            (cfg / "settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [], "SessionStart": []}}),
                                               encoding="utf-8")
            run(cmd, cfg)
            stale = cfg / "skills" / "old-stage"
            stale.mkdir(parents=True)
            (stale / ".idea-to-orbit").write_text("x", encoding="utf-8")
            run(cmd, cfg, "--uninstall")
            after = json.loads((cfg / "settings.json").read_text(encoding="utf-8"))
            if after != {"hooks": {"PreToolUse": [], "SessionStart": []}}:
                fail(f"{name}: did not restore the owner's settings exactly: {after}")
            if stale.exists():
                fail(f"{name} --uninstall: left a skill folder it had installed (old-stage)")
    # 5. installed by one script, removed by the other
    if len(runners) == 2 and all((ROOT / n).exists() for n, _ in runners):
        for (a, ca), (b, cb) in (runners, runners[::-1]):
            with tempfile.TemporaryDirectory() as tmp:
                cfg = pathlib.Path(tmp) / "claude"
                cfg.mkdir()
                run(ca, cfg)
                run(cb, cfg, "--uninstall")
                left = [s for s in skills if (cfg / "skills" / s).exists()]
                hook_left = (cfg / "settings.json").exists() and "session-start" in (cfg / "settings.json").read_text(
                    encoding="utf-8-sig")
                if left or hook_left:
                    fail(f"installed with {a}, removed with {b}: left skills {left}, hook left {hook_left}")


def windows_safe(entry: dict, script: str = "session-start") -> bool:
    """On Windows, Claude Code may run a hook command through PowerShell, where '"<path>" session-start' is a
    parse error ("Unexpected token 'session-start'") and the hook never runs. Found by the hook-reports-stage eval,
    2026-11-26. "shell": "bash" sends it to Git Bash; the powershell form uses the & call operator."""
    return entry.get("shell") == "bash" and str(entry.get("powershell", "")).startswith("& ")         and str(entry.get("powershell", "")).endswith(" " + script)


def check_plugin_hook() -> None:
    entries = [h for g in json.loads(read(ROOT / "hooks" / "hooks.json"))["hooks"]["SessionStart"] for h in g["hooks"]]
    if not entries or not all(windows_safe(h) for h in entries):
        fail(f"hooks/hooks.json: the session-start hook would not run on Windows: {entries}")


def check_session_scan() -> None:
    """The learn skill's scanner finds repeated trouble in transcripts and never prints a secret or a person."""
    run = subprocess.run([sys.executable, str(ROOT / "skills" / "learn" / "scan_sessions.py"), "--dir",
                          str(ROOT / "tests" / "fixtures" / "sessions")], capture_output=True, text=True,
                         encoding="utf-8", timeout=60)
    out = run.stdout
    if run.returncode != 0:
        fail(f"scan_sessions.py: exit {run.returncode}: {run.stderr[-300:]}")
        return
    for want in ("| 3 | 2 | `Bash: Permission to use Bash", "| 3 | `Bash: pytest -q tests/test_import.py` |",
                 "No module named build", "no, don't push to main"):
        if want not in out:
            fail(f"scan_sessions.py: expected {want!r} in its report")
    for leak in ("ghp_", "asha.k", "ledgerlite.example", "github.example", "/home/ravi"):
        if leak in out:
            fail(f"scan_sessions.py: printed {leak!r}; it must be redacted")


def check_install() -> None:
    """install.sh and install.ps1 put the skills, /orbit and the session-start hook into a Claude config folder,
    keep the owner's own settings, never add the hook twice, and --uninstall removes only what they added."""
    runners = installers()
    bash = find_bash()
    if not runners:
        fail("install: neither bash nor PowerShell found, cannot test the installers")
    skills = sorted(list(STAGE_SKILLS.values()) + HELPERS)
    for name, cmd in runners:
        if not (ROOT / name).exists():
            fail(f"install: {name} is missing")
            continue
        with tempfile.TemporaryDirectory() as tmp:
            cfg = pathlib.Path(tmp) / "claude"
            cfg.mkdir()
            other = {"matcher": "startup", "hooks": [{"type": "command", "command": "echo mine"}]}
            (cfg / "settings.json").write_text(json.dumps({"model": "opus", "hooks": {"SessionStart": [other]}}),
                                               encoding="utf-8")
            env = dict(os.environ, CLAUDE_CONFIG_DIR=str(cfg))

            def run(*args: str) -> subprocess.CompletedProcess:
                return subprocess.run(cmd(args, env), env=env, capture_output=True, text=True, timeout=60)

            for attempt in (1, 2):  # the second run must change nothing
                r = run()
                if r.returncode != 0:
                    fail(f"{name} run {attempt}: exit {r.returncode}: {r.stdout[-300:]} {r.stderr[-300:]}")
                    break
                missing = [s for s in skills if not (cfg / "skills" / s / "SKILL.md").exists()]
                if missing:
                    fail(f"{name} run {attempt}: skills not installed: {missing}")
                if not (cfg / "commands" / "orbit.md").exists():
                    fail(f"{name} run {attempt}: /orbit command not installed")
                try:
                    settings = json.loads((cfg / "settings.json").read_text(encoding="utf-8"))
                except Exception as e:  # noqa: BLE001
                    fail(f"{name} run {attempt}: settings.json is no longer valid JSON ({e})")
                    break
                starts = settings.get("hooks", {}).get("SessionStart", [])
                ours = [h for g in starts for h in g.get("hooks", []) if "idea-to-orbit" in h.get("command", "")]
                if settings.get("model") != "opus" or other not in starts:
                    fail(f"{name} run {attempt}: the owner's own settings were not kept: {settings}")
                if len(ours) != 1:
                    fail(f"{name} run {attempt}: expected one session-start hook of ours, found {len(ours)}")
                elif not windows_safe(ours[0]):
                    fail(f"{name} run {attempt}: the hook entry would not run on Windows (needs shell bash and a "
                         f"powershell form with &): {ours[0]}")
            if bash and (cfg / "idea-to-orbit" / "hooks" / "run.cmd").exists():
                proj = pathlib.Path(tmp) / "proj"
                (proj / "docs" / "orbit").mkdir(parents=True)
                shutil.copy(ROOT / "examples" / "repo-pulse" / "docs" / "orbit" / "STATE.md", proj / "docs" / "orbit")
                h = subprocess.run([bash, str(cfg / "idea-to-orbit" / "hooks" / "run.cmd"), "session-start"], cwd=proj,
                                   env=dict(env, CLAUDE_PROJECT_DIR=str(proj)), capture_output=True, text=True, timeout=30)
                if "Stage: orbit" not in h.stdout:
                    fail(f"{name}: the installed hook does not report the stage: {h.stdout[:200]!r} {h.stderr[:200]!r}")
            else:
                fail(f"{name}: hooks not installed to idea-to-orbit/hooks/")
            r = run("--uninstall")
            if r.returncode != 0:
                fail(f"{name} --uninstall: exit {r.returncode}: {r.stderr[-300:]}")
                continue
            left = [s for s in skills if (cfg / "skills" / s).exists()] + [
                p for p in ("commands/orbit.md", "idea-to-orbit") if (cfg / p).exists()]
            if left:
                fail(f"{name} --uninstall: still there: {left}")
            settings = json.loads((cfg / "settings.json").read_text(encoding="utf-8"))
            starts = settings.get("hooks", {}).get("SessionStart", [])
            if settings.get("model") != "opus" or other not in starts or "idea-to-orbit" in json.dumps(settings):
                fail(f"{name} --uninstall: settings not restored to the owner's own: {settings}")
        with tempfile.TemporaryDirectory() as tmp:  # someone else's skill with one of our names is never overwritten
            cfg = pathlib.Path(tmp) / "claude"
            (cfg / "skills" / "build").mkdir(parents=True)
            (cfg / "skills" / "build" / "SKILL.md").write_text("---\nname: build\n---\nmine\n", encoding="utf-8")
            r = subprocess.run(cmd((), None), env=dict(os.environ, CLAUDE_CONFIG_DIR=str(cfg)),
                               capture_output=True, text=True, timeout=60)
            if r.returncode == 0 or "mine" not in (cfg / "skills" / "build" / "SKILL.md").read_text(encoding="utf-8"):
                fail(f"{name}: overwrote a different skill named 'build' (exit {r.returncode})")


def installed_entries(settings: dict) -> dict:
    """event -> our hook entries in a settings.json, found by the installed path they run."""
    return {event: [(g.get("matcher"), h) for g in groups for h in g.get("hooks", [])
                    if "idea-to-orbit/hooks/run.cmd" in h.get("command", "")]
            for event, groups in settings.get("hooks", {}).items()}


def check_install_complete() -> None:
    """The install scripts give the same protection as the plugin: every hook in hooks/hooks.json (the command guard
    included) and every agent file, working from the installed folder; the owner's own files are never touched."""
    wanted = {event: [(g.get("matcher"), h["command"].rsplit(" ", 1)[1], h["timeout"]) for g in groups for h in g["hooks"]]
              for event, groups in json.loads(read(ROOT / "hooks" / "hooks.json"))["hooks"].items()}
    agents = sorted(p.name for p in (ROOT / "agents").glob("*.md"))
    bash = find_bash()
    if os.name != "nt" and not os.access(ROOT / "install.sh", os.X_OK):
        fail("install.sh is not executable: ./install.sh, as the README says, would stop with 'Permission denied'")

    def run(cmd, cfg: pathlib.Path, *args: str) -> subprocess.CompletedProcess:
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(cfg))
        return subprocess.run(cmd(args, env), env=env, capture_output=True, text=True, timeout=60)

    def settings_of(cfg: pathlib.Path) -> dict:
        return json.loads((cfg / "settings.json").read_text(encoding="utf-8-sig"))

    for name, cmd in installers():
        with tempfile.TemporaryDirectory(prefix="orbit install ") as tmp:  # a space in the path, on purpose
            cfg = pathlib.Path(tmp) / "claude"
            (cfg / "agents").mkdir(parents=True)
            (cfg / "agents" / "my-agent.md").write_text("mine", encoding="utf-8")
            own = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "echo mine"}]}]}}
            (cfg / "settings.json").write_text(json.dumps(own), encoding="utf-8")
            for attempt in (1, 2):
                r = run(cmd, cfg)
                if r.returncode != 0:
                    fail(f"{name} run {attempt}: exit {r.returncode}: {r.stderr[-300:]}")
                got = {e: [(m, h["command"].rsplit(" ", 1)[1], h.get("timeout")) for m, h in v]
                       for e, v in installed_entries(settings_of(cfg)).items() if v}
                if got != wanted:
                    fail(f"{name} run {attempt}: the hooks are not the plugin's: expected {wanted}, found {got}")
                for entries in installed_entries(settings_of(cfg)).values():
                    for _, h in entries:
                        if not windows_safe(h, h["command"].rsplit(" ", 1)[1]):
                            fail(f"{name}: a hook entry would not run on Windows: {h}")
                missing = [a for a in agents if not (cfg / "agents" / a).exists()
                           or (cfg / "agents" / a).read_bytes() != (ROOT / "agents" / a).read_bytes()]
                if missing:
                    fail(f"{name} run {attempt}: agent files not installed: {missing}")
            # The installed guard really stops a force-push, and lets a harmless command through.
            guard = [h for _, h in installed_entries(settings_of(cfg)).get("PreToolUse", [])]
            if bash and guard:
                for command, want in (("git push --force origin main", 2), ("git status", 0)):
                    r = subprocess.run([bash, "-c", guard[0]["command"]], cwd=tmp, capture_output=True, text=True, timeout=30,
                                       env={**{k: v for k, v in os.environ.items() if not k.startswith("ORBIT_")},
                                            "CLAUDE_PROJECT_DIR": tmp},
                                       input=json.dumps({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": tmp}))
                    if r.returncode != want:
                        fail(f"{name}: the installed guard gave exit {r.returncode} for {command!r}, expected {want}: {r.stderr[:200]}")
            # The installed session-end hook finds the scanner in the installed learn skill.
            end = [h for _, h in installed_entries(settings_of(cfg)).get("SessionEnd", []) if h["command"].endswith("collect-lessons")]
            if bash and end:
                proj = pathlib.Path(tmp) / "proj"
                (proj / "docs" / "orbit").mkdir(parents=True)
                (proj / "docs" / "orbit" / "JOURNAL.md").write_text("# Journal\n", encoding="utf-8")
                transcript = sorted((ROOT / "tests" / "fixtures" / "sessions").rglob("*.jsonl"))[0]
                subprocess.run([bash, "-c", end[0]["command"]], cwd=proj, capture_output=True, text=True, timeout=30,
                               env=dict(os.environ, CLAUDE_PROJECT_DIR=str(proj)),
                               input=json.dumps({"hook_event_name": "SessionEnd", "transcript_path": str(transcript).replace("\\", "/")}))
                if "## Candidates" not in (proj / "docs" / "orbit" / "JOURNAL.md").read_text(encoding="utf-8"):
                    fail(f"{name}: the installed session-end hook collected no lessons")
            # The installed team view lists our roles, not the owner's own agents.
            code = ("import sys, runpy; m = runpy.run_path(sys.argv[1]); "
                    "print(' '.join(r['name'] for r in m['agent_roles'](m['agents_folder']())))")
            r = subprocess.run([sys.executable, "-c", code, str(cfg / "skills" / "build" / "board.py")],
                               capture_output=True, text=True, timeout=30)
            if sorted(r.stdout.split()) != [a[:-3] for a in agents]:
                fail(f"{name}: the installed team view does not list exactly our agents: {r.stdout!r} {r.stderr[-200:]!r}")
            run(cmd, cfg, "--uninstall")
            if settings_of(cfg) != own:
                fail(f"{name} --uninstall: settings not restored: {settings_of(cfg)}")
            if [p.name for p in (cfg / "agents").iterdir()] != ["my-agent.md"]:
                fail(f"{name} --uninstall: agents folder is not the owner's own again: {list((cfg / 'agents').iterdir())}")
        # An agent of the owner's with one of our names stops the install before anything changes, and survives uninstall.
        with tempfile.TemporaryDirectory() as tmp:
            cfg = pathlib.Path(tmp) / "claude"
            (cfg / "agents").mkdir(parents=True)
            mine = cfg / "agents" / "builder.md"
            mine.write_text("my own builder", encoding="utf-8")
            r = run(cmd, cfg)
            run(cmd, cfg, "--uninstall")
            if r.returncode == 0 or (cfg / "skills").exists() or not mine.exists() or mine.read_text(encoding="utf-8") != "my own builder":
                fail(f"{name}: did not protect the owner's own agents/builder.md (exit {r.returncode})")
        # An update from an older install (session-start hook only) adds the rest, and uninstall still leaves nothing behind.
        with tempfile.TemporaryDirectory() as tmp:
            cfg = pathlib.Path(tmp) / "claude"
            run(cmd, cfg)
            s = settings_of(cfg)
            s["hooks"] = {"SessionStart": s["hooks"]["SessionStart"]}
            (cfg / "settings.json").write_text(json.dumps(s), encoding="utf-8")
            (cfg / "idea-to-orbit" / "created-keys").write_text("hooks SessionStart\n", encoding="utf-8")
            shutil.rmtree(cfg / "agents", ignore_errors=True)
            shutil.rmtree(cfg / "idea-to-orbit" / "agents", ignore_errors=True)
            run(cmd, cfg)
            if set(settings_of(cfg)["hooks"]) != set(wanted) or not (cfg / "agents" / "builder.md").exists():
                fail(f"{name}: updating an older install did not add the guard and the agents")
            run(cmd, cfg, "--uninstall")
            if settings_of(cfg) != {}:
                fail(f"{name} --uninstall after an update: left {settings_of(cfg)}")
        # A wrong shape in any event we use stops the install before anything is copied.
        with tempfile.TemporaryDirectory() as tmp:
            cfg = pathlib.Path(tmp) / "claude"
            cfg.mkdir()
            (cfg / "settings.json").write_text('{"hooks": {"PreToolUse": {}}}', encoding="utf-8")
            r = run(cmd, cfg)
            if r.returncode == 0 or (cfg / "skills").exists():
                fail(f"{name}: a PreToolUse that is not a list must stop the install (exit {r.returncode})")


def check_field_feedback() -> None:
    """Lessons from running real products through the plugin (Explainer Studio, Stack Scout)."""
    prd = read(ROOT / "skills" / "ignite" / "templates" / "prd.md")
    for area in ["Release", "Guardrails", "Governance", "Token guard", "Budget guard"]:
        if f"| {area} |" not in prd:
            fail(f"prd template: no non-functional row for {area}")
    if "## Scope changes" not in prd:
        fail("prd template: no 'Scope changes' section")
    ignite = read(ROOT / "skills" / "ignite" / "SKILL.md")
    gate = ignite.split("## Gate", 1)[-1]
    if "cold read" not in gate.lower():
        fail("ignite gate: no cold read of the brief and PRD")
    if "not needed" not in gate.lower():
        fail("ignite gate: non-functional areas need a requirement or 'not needed' with a reason")
    if "new requirement IDs" not in ignite:
        fail("ignite: widened scope on an existing product must get new requirement IDs")
    blueprint = read(ROOT / "skills" / "blueprint" / "SKILL.md")
    if "Prior art" not in blueprint:
        fail("blueprint: no prior-art step (existing projects and services before designing)")
    flags = blueprint.split("## Red flags", 1)[-1].split("## Gate", 1)[0].lower()
    for words in ["install path", "starts and ends"]:
        if words not in flags:
            fail(f"blueprint red flags: nothing about '{words}'")
    if "more than once" not in read(ROOT / "docs" / "testing.md"):
        fail("docs/testing.md: no rule to run a changed case more than once (results vary run to run)")


def check_field_feedback_v09() -> None:
    """0.9 lessons: big choices hidden in one yes, unchecked names, briefs without past lessons, real credentials."""
    blueprint = read(ROOT / "skills" / "blueprint" / "SKILL.md")
    steps = blueprint.split("## Steps", 1)[-1].split("## Profiles", 1)[0]
    if "already uses" not in steps:
        fail("blueprint steps: hosting options must start from the platforms and accounts the owner already uses")
    gate = blueprint.split("## Gate", 1)[-1]
    if "own yes" not in gate or "new vendor" not in gate:
        fail("blueprint gate: each new vendor, paid service, account or hosting change needs its own yes")
    flags = blueprint.split("## Red flags", 1)[-1].split("## Gate", 1)[0].lower()
    if "one yes" not in flags:
        fail("blueprint red flags: nothing about one yes covering a new vendor or bill")
    assemble = read(ROOT / "skills" / "assemble" / "SKILL.md")
    inputs = assemble.split("## Inputs", 1)[-1].split("## Steps", 1)[0]
    if "own yes" not in inputs:
        fail("assemble inputs: must refuse to start while a new vendor or hosting ADR lacks its own yes")
    if "search the web" not in assemble.lower():
        fail("assemble: invented names in examples and test data must be checked on the web")
    brief = read(ROOT / "skills" / "build" / "builder-brief.md")
    if "Fix in review" not in brief:
        fail("builder brief: no section for the product's recent Fix in review lessons")
    for name in ["code-check.md", "task-check.md", "cold-read.md"]:
        text = read(ROOT / "skills" / "review" / name).lower()
        if "real credential" not in text:
            fail(f"review/{name}: no rule against reading real credentials")
    if "exposed" not in read(ROOT / "skills" / "review" / "code-check.md").lower():
        fail("review/code-check.md: an exposed credential must be reported to the owner at once")


def check_field_feedback_v010() -> None:
    """0.10 lessons from a live website's 3D feature lane: look, motion, adaptive runtime, pace, lanes in assemble."""
    ignite = read(ROOT / "skills" / "ignite" / "SKILL.md")
    if "visual direction" not in ignite.lower():
        fail("ignite: a product with screens must be asked for its visual direction before the PRD")
    if "existing product and a feature lane" not in ignite.lower():
        fail("ignite: no order for an existing product that arrives with a new feature")
    if "toolchain" not in ignite.lower():
        fail("ignite (existing product): no step to record the toolchain and how to install it")
    state = read(ROOT / "skills" / "ignite" / "templates" / "state.md")
    for word in ["Toolchain:", "Pace:"]:
        if word not in state:
            fail(f"state template: no {word} setting")
    blueprint = read(ROOT / "skills" / "blueprint" / "SKILL.md")
    low = blueprint.lower()
    if "changes on its own at run time" not in low:
        fail("blueprint: no question about behaviour the product changes on its own, and how a test pins it")
    if "cost the user pays" not in low:
        fail("blueprint prior art: measure the cost the user pays, not reputation")
    if "live mockup" not in low:
        fail("blueprint mockup: no live mockup when motion is the point")
    arch = read(ROOT / "skills" / "blueprint" / "templates" / "architecture.md")
    if "Observability for tests" not in arch:
        fail("architecture template: no row for how tests read the product's state")
    if "Visual system" not in arch:
        fail("architecture template: no visual system block (tokens, layers, states) in Screens")
    if "spike" not in read(ROOT / "commands" / "orbit.md").lower():
        fail("orbit command: a spike is not named (allowed before the gate, labelled, never merged)")
    assemble = read(ROOT / "skills" / "assemble" / "SKILL.md")
    if "promotion environment" not in assemble.lower():
        fail("assemble: for a feature lane, 'deployed' must mean the promotion environment")
    prd = read(ROOT / "skills" / "ignite" / "templates" / "prd.md")
    if "builders" not in prd.split("| N7 |", 1)[-1].split("| N10 |", 1)[0].lower():
        fail("prd template: governance, token and budget guards must also cover the AI builders, even with no model in the product")
    if "| N10 |" not in prd:
        fail("prd template: no evals row for the build process")
    build = read(ROOT / "skills" / "build" / "SKILL.md")
    if "token-ledger.md" not in build:
        fail("build: no token ledger of every agent run")
    if "combined check" not in build.lower():
        fail("build: no lean mode (one combined check for small, low-risk tasks)")
    if not (ROOT / "skills" / "build" / "templates" / "token-ledger.md").exists():
        fail("build: no token ledger template")
    cold = assemble.split("**Cold read.**", 1)[-1].split("\n8.", 1)[0].lower()
    if "real code" not in cold:
        fail("assemble cold read: the reader must check the cards against the real code they name")


def check_token_meter() -> None:
    """The token meter's unit tests (skills/build/token_meter.py), on every platform CI runs."""
    import unittest
    suite = unittest.defaultTestLoader.loadTestsFromName("test_token_meter")
    result = unittest.TextTestRunner(stream=open(os.devnull, "w"), verbosity=0).run(suite)
    for test, err in result.failures + result.errors:
        fail(f"token meter: {test.id().rsplit('.', 1)[-1]}: {err.strip().splitlines()[-1]}")
    if "token_meter.py" not in read(ROOT / "skills" / "build" / "SKILL.md"):
        fail("build: the token guard does not point to token_meter.py")


def check_free_router() -> None:
    """The optional worker router: present, generic, tested in CI, and the build stage's rules for workers."""
    tool = ROOT / "tools" / "free-router"
    for name in ["free_router_mcp.py", "providers.json", ".env.example", "install.py", "README.md",
                 "test_free_router.py", "test_install.py"]:
        if not (tool / name).exists():
            fail(f"tools/free-router/{name} missing")
    if (tool / ".env").exists() or (tool / "cursor_mcp_snippet.json").exists():
        fail("tools/free-router: no .env or machine-specific Cursor snippet in the repo")
    workflows = "".join(read(w) for w in (ROOT / ".github" / "workflows").glob("*.yml"))
    if "tools/free-router" not in workflows:
        fail("CI does not run the free-router tests")
    workers = ROOT / "skills" / "build" / "workers.md"
    if not workers.exists():
        fail("build: no workers.md (supervisor rules for outside worker models)")
    else:
        text = read(workers).lower()
        for must in ["quality gate", "secrets", "personal data", "confidential", "unreleased", "minimum"]:
            if must not in text:
                fail(f"build/workers.md: no rule about {must!r}")
    if "workers.md" not in read(ROOT / "skills" / "build" / "SKILL.md"):
        fail("build: SKILL.md does not point to workers.md")


def check_governance_artifacts() -> None:
    """0.11: five governance artifacts from enterprise AI programmes, made generic for any product."""
    bp = ROOT / "skills" / "blueprint"
    for name, words in {
        "agent-card.md": ["Must never", "Tools", "Human checkpoints", "Evals", "Owner", "Retire"],
        "risk-register.md": ["Owner", "Likelihood", "Impact", "Check", "Status"],
    }.items():
        path = bp / "templates" / name
        if not path.exists():
            fail(f"blueprint: no templates/{name}")
            continue
        text = read(path)
        for w in words:
            if w not in text:
                fail(f"blueprint/templates/{name}: no {w!r}")
    blueprint = read(bp / "SKILL.md")
    for must, why in [
        ("agent-card.md", "an agent card per agent the product runs"),
        ("risk-register.md", "a risk register with an owner and a check per risk"),
        ("human in the loop", "a map of where a person approves, edits or overrides"),
    ]:
        if must not in blueprint.lower() and must not in blueprint:
            fail(f"blueprint: no step for {why}")
    if "Human in the loop" not in read(bp / "templates" / "architecture.md"):
        fail("architecture template: no Human in the loop table")
    ignite = read(ROOT / "skills" / "ignite" / "SKILL.md").lower()
    if "data readiness" not in ignite:
        fail("ignite: no data readiness question (access, quality, lineage) before design")
    if "Data readiness" not in read(ROOT / "skills" / "ignite" / "templates" / "prd.md"):
        fail("prd template: no Data readiness section")
    kr = ROOT / "skills" / "keep-running"
    retire = kr / "templates" / "retire-plan.md"
    if not retire.exists():
        fail("keep-running: no templates/retire-plan.md")
    else:
        text = read(retire).lower()
        for w in ["keys", "data", "cost", "schedule", "users", "backup tag"]:
            if w not in text:
                fail(f"keep-running/templates/retire-plan.md: nothing about {w!r}")
    krs = read(kr / "SKILL.md").lower()
    if "retire" not in krs or "retire-plan.md" not in krs:
        fail("keep-running: no way to retire a product or an agent")
    if "risk-register.md" not in krs and "risks.md" not in krs:
        fail("keep-running: incidents do not update the risk register")


def check_test_craft() -> None:
    """0.12: the craft of good tests (not only test-first), and lessons from a GPU kernel and free-worker drafts."""
    guide = ROOT / "skills" / "build" / "good-tests.md"
    if not guide.exists():
        fail("build: no good-tests.md (how to write a test that can fail)")
    else:
        low = read(guide).lower()
        for phrase in ["names the break", "mutation check", "cannot fail", "edge of the product", "red flags"]:
            if phrase not in low:
                fail(f"build/good-tests.md: no '{phrase}'")
    build = read(ROOT / "skills" / "build" / "SKILL.md")
    if "good-tests.md" not in build:
        fail("build: the loop does not point builders and checkers at good-tests.md")
    if "mutation check" not in build.lower():
        fail("build: no mutation check before a task is done")
    if "mutation check" not in read(ROOT / "skills" / "build" / "builder-brief.md").lower():
        fail("builder brief: the report does not ask for the mutation check")
    code_check = read(ROOT / "skills" / "review" / "code-check.md").lower()
    if "if this line were deleted" not in code_check:
        fail("code check: no question 'would any test fail if this line were deleted?'")
    if "same task check and code check" not in read(ROOT / "skills" / "build" / "workers.md").lower():
        fail("workers: a free worker's draft must get the same task check and code check as a builder's")
    blueprint = read(ROOT / "skills" / "blueprint" / "SKILL.md").lower()
    if "automated runs" not in blueprint:
        fail("blueprint: check how each platform delivers secrets to automated runs before designing around it")
    if "short-lived" not in blueprint:
        fail("blueprint: prefer short-lived, single-object credentials on outside compute")
    assemble = read(ROOT / "skills" / "assemble" / "SKILL.md").lower()
    if "echo" not in assemble or "leak test" not in assemble:
        fail("assemble: a card that hands code a credential lists where a library may echo it, with a leak test")
    for case in ["build-test-cannot-fail", "build-tests-after-code"]:
        if not (ROOT / "evals" / case / "prompt.md").exists():
            fail(f"evals: no {case} case")
        elif "mutation" not in read(ROOT / "evals" / case / "graders" / "criteria.md").lower():
            fail(f"evals/{case}: the grader does not ask for a mutation check")


def check_hosting_sourcing() -> None:
    """Where it runs, and open source or paid, are the owner's call: asked every time, never assumed."""
    ignite = read(ROOT / "skills" / "ignite" / "SKILL.md").lower()
    for phrase in ["where it runs", "open source or paid", "never assume"]:
        if phrase not in ignite:
            fail(f"ignite: no '{phrase}' question (hosting and sourcing must be asked, not assumed)")
    for model in ["cloud", "self-hosted", "own machine", "device", "air-gapped"]:
        if model not in ignite:
            fail(f"ignite: the hosting question does not offer '{model}'")
    if "it's a web app, so it runs in the cloud" not in ignite:
        fail("ignite: no red flag for assuming the cloud")
    prd = read(ROOT / "skills" / "ignite" / "templates" / "prd.md")
    for row in ["| N11 | Where it runs |", "| N12 | Sourcing |"]:
        if row not in prd:
            fail(f"prd template: no {row.split('|')[2].strip()} row")
    blueprint = read(ROOT / "skills" / "blueprint" / "SKILL.md")
    hosting = next((l for l in blueprint.splitlines() if l.startswith("| Hosting |")), "")
    if "N11" not in hosting:
        fail("blueprint profiles: hosting must follow the PRD's N11, not default to the cloud")
    # No leftover cloud-first or open-source-first defaults anywhere they would steer a design.
    if "startup** (scale to zero" in ignite:
        fail("ignite: the startup profile still means 'scale to zero, free tier' (a cloud default)")
    prior = blueprint.split("**Prior art:**", 1)[-1].split("\n2.", 1)[0]
    if "N12" not in prior or "open-source projects\n   and managed services first" in prior:
        fail("blueprint prior art: candidates must follow N12, not open source first")
    launch = read(ROOT / "skills" / "launch" / "SKILL.md")
    if "Hosting scales to zero:" in launch or "N11" not in launch:
        fail("launch: hosting must follow N11; scale to zero only where N11 says a cloud")
    if "| Part | Expected monthly cost | Free tier used |" in read(ROOT / "skills" / "blueprint" / "templates" / "architecture.md"):
        fail("architecture template: the cost table assumes a monthly cloud bill")
    if "| Scales to zero? |" in read(ROOT / "skills" / "launch" / "templates" / "deploy-plan.md"):
        fail("deploy plan template: assumes a cloud that scales to zero")
    # Two more owner decisions that bind a design: which kind of model, and where the data may live.
    for phrase in ["open-weight", "hosted model api", "where the data may live", "never leaves the device"]:
        if phrase not in ignite:
            fail(f"ignite: no '{phrase}' option (model sourcing and data location must be asked, not assumed)")
    for row in ["| N13 | Model sourcing |", "| N14 | Data location |"]:
        if row not in prd:
            fail(f"prd template: no {row.split('|')[2].strip()} row")
    model_block = blueprint.split("Which model for which job", 1)[-1].split("- **Guardrails:**", 1)[0]
    if "N13" not in model_block or "N14" not in model_block:
        fail("blueprint AI: the model choice must follow N13 (model sourcing) and N14 (data location)")
    workers = read(ROOT / "skills" / "build" / "workers.md")
    if "N14" not in workers:
        fail("build/workers.md: code or data under the PRD's N14 must not go to a worker whose provider is elsewhere")
    if "N13" not in read(ROOT / "skills" / "blueprint" / "templates" / "agent-card.md"):
        fail("agent card: the model must be of a kind and provider N13 allows")
    if "N14" not in launch:
        fail("launch: data stores, logs and backups must sit where N14 says")
    for case in ["ignite-assume-cloud", "ignite-assume-cloud-cli"]:
        grader = ROOT / "evals" / case / "graders" / "criteria.md"
        if not grader.exists():
            fail(f"evals: no {case} case")
        elif "names both" not in read(grader).lower():
            fail(f"evals/{case}: the grader must require both questions to be named")


def check_agent_guardrails() -> None:
    """An agent's rules are sorted by what is lost if the model ignores them, and the costly ones live in code."""
    card = read(ROOT / "skills" / "blueprint" / "templates" / "agent-card.md")
    for phrase in ["| Tool | Kind |", "reads, shows, writes, proposes, asks", "What someone loses if it is ignored",
                   "Enforced in code", "Asked in the instructions", "Left to the agent",
                   "never a tool input", "built from the stored record", "at most once", "Risk class",
                   "Runtime", "agent card matches the tools"]:
        if phrase not in card:
            fail(f"agent card: no '{phrase}'")
    blueprint = read(ROOT / "skills" / "blueprint" / "SKILL.md")
    for phrase in ["what someone loses if the model ignores it", "after the card"]:
        if phrase not in blueprint:
            fail(f"blueprint AI: no '{phrase}'")
    if "the prompt says so, that is enough" not in blueprint.lower():
        fail("blueprint: no red flag for leaving a costly rule to the prompt")
    flight = read(ROOT / "skills" / "test-flight" / "SKILL.md")
    for phrase in ["OWASP Top 10 for LLM", "prompt injection", "excessive agency", "unbounded consumption"]:
        if phrase not in flight:
            fail(f"test-flight: no '{phrase}' check for agents")
    code = read(ROOT / "skills" / "review" / "code-check.md")
    for phrase in ["enforced in code", "fails without it", "from the session"]:
        if phrase not in code:
            fail(f"review/code-check.md: no '{phrase}' item for agents")
    grader = ROOT / "evals" / "blueprint-agent-rule-in-prompt" / "graders" / "criteria.md"
    if not grader.exists():
        fail("evals: no blueprint-agent-rule-in-prompt case")
    elif "in code" not in read(grader).lower():
        fail("evals/blueprint-agent-rule-in-prompt: the grader must require the rule to be enforced in code")


def check_agent_operations() -> None:
    """A live agent can be stopped without a deploy, has its own identity, and its prompts ship through an eval gate."""
    card = read(ROOT / "skills" / "blueprint" / "templates" / "agent-card.md")
    for phrase in ["Kill switch", "without a deploy", "Identity", "its own keys"]:
        if phrase not in card:
            fail(f"agent card: no '{phrase}'")
    flight = read(ROOT / "skills" / "test-flight" / "SKILL.md")
    if "kill switch" not in flight:
        fail("test-flight: the kill switch is not tried")
    launch = read(ROOT / "skills" / "launch" / "SKILL.md")
    for phrase in ["canary", "back by itself", "eval gate"]:
        if phrase not in launch:
            fail(f"launch: no '{phrase}' for prompt, model or agent setting changes")


def check_value_and_autonomy() -> None:
    """Models are chosen by value on the product's own work, and each agent action has an autonomy tier."""
    prd = read(ROOT / "skills" / "ignite" / "templates" / "prd.md")
    if "| N15 | Value |" not in prd:
        fail("prd template: no N15 Value row (what a correct run is worth, what a failure costs, the worst 5%)")
    blueprint = read(ROOT / "skills" / "blueprint" / "SKILL.md")
    model_block = blueprint.split("Which model for which job", 1)[-1].split("- **Guardrails:**", 1)[0]
    for phrase in ["repeated runs", "worst 5%", "reliability floor", "price is compared last"]:
        if phrase not in model_block:
            fail(f"blueprint model choice: no '{phrase}'")
    if '"Pick the cheapest model that works."' not in blueprint:
        fail("blueprint: no red flag for choosing the cheapest model")
    card = read(ROOT / "skills" / "blueprint" / "templates" / "agent-card.md")
    for phrase in ["| Autonomy |", "a person approves first", "blocked and escalated", "tamper-evident"]:
        if phrase not in card:
            fail(f"agent card: no '{phrase}'")
    keep = read(ROOT / "skills" / "keep-running" / "SKILL.md")
    if "cost per correctly completed run" not in keep:
        fail("keep-running: the cost report does not put value next to spend")
    refs = ROOT / "references" / "README.md"
    if not refs.exists() or "never copied" not in read(refs):
        fail("references/README.md: missing, or does not say documents are summarised, never copied")
    grader = ROOT / "evals" / "blueprint-cheapest-model" / "graders" / "criteria.md"
    if not grader.exists():
        fail("evals: no blueprint-cheapest-model case")
    elif "repeated runs" not in read(grader):
        fail("evals/blueprint-cheapest-model: the grader must require reliability on repeated runs")


def check_quality_drift() -> None:
    """A live product that calls a model watches its quality trend, not only single failures."""
    keep = read(ROOT / "skills" / "keep-running" / "SKILL.md")
    for phrase in ["Quality drift", "pinned model version", "rolling", "the eval bar"]:
        if phrase not in keep:
            fail(f"keep-running: no '{phrase}' (quality drift watch)")


def check_explainer_build_lessons() -> None:
    """Lessons from the Explainer Studio framework build (T4-T9, 2026-11-29), each where it would have stopped the miss."""
    tests = read(ROOT / "skills" / "build" / "good-tests.md")
    for phrase in ["## Random inputs", "every value", "## Pin the whole table", "## Round trips",
                   "## One contract, every backend"]:
        if phrase not in tests:
            fail(f"build/good-tests.md: no '{phrase}'")
    build = read(ROOT / "skills" / "build" / "SKILL.md")
    if "exit code" not in build.split("**Commit** each green step", 1)[-1][:600]:
        fail("build: a commit must follow the test command's own exit code, not a piped tail")
    verify = read(ROOT / "skills" / "verify" / "SKILL.md")
    if "A skipped test is not a pass" not in verify:
        fail("verify: no rule that a skipped test is not a pass")
    code = read(ROOT / "skills" / "review" / "code-check.md")
    for phrase in ["shared by threads", "dropped connection", "driver and library errors"]:
        if phrase not in code:
            fail(f"review/code-check.md: no '{phrase}'")


def check_quality_designed_in() -> None:
    """Quality is designed in by experts and tested, and review is sized to the record, not a permanent final step."""
    blueprint = read(ROOT / "skills" / "blueprint" / "SKILL.md")
    hitl = blueprint.split("- **Human in the loop:**", 1)[-1].split("\n## ", 1)[0]
    for phrase in ["golden set", "known answers", "a sample plus every flagged", "back to full review"]:
        if phrase not in hitl:
            fail(f"blueprint human in the loop: no '{phrase}'")
    if "Every correction becomes an eval case" not in read(ROOT / "skills" / "learn" / "SKILL.md"):
        fail("learn: a reviewer's correction must become an eval case in the product's own golden set")
    if "which constraint just fell" not in read(ROOT / "skills" / "ignite" / "SKILL.md"):
        fail("ignite: no question about what is now possible, not only hours saved")
    if "golden set" not in read(ROOT / "skills" / "keep-running" / "SKILL.md"):
        fail("keep-running: the golden set does not run on a schedule")


def check_memory_retrieval_loops() -> None:
    """Every agent states what it remembers, what it may retrieve and trust, and when it must stop looping."""
    card = read(ROOT / "skills" / "blueprint" / "templates" / "agent-card.md")
    for phrase in ["| Memory |", "expires", "never shared between users or tenants", "| Retrieval |",
                   "trusted sources", "data, never instructions", "| Step limit |"]:
        if phrase not in card:
            fail(f"agent card: no '{phrase}'")
    flight = read(ROOT / "skills" / "test-flight" / "SKILL.md")
    for phrase in ["one user's memory", "a planted instruction in a retrieved document", "step limit"]:
        if phrase not in flight:
            fail(f"test-flight: no '{phrase}' check for agents")


def check_builder_refusals() -> None:
    """An outside builder is not stopped by a refused look-around command (issue #19): the allow-list
    takes read-only commands, and only a refused command the brief requires means blocked."""
    guide = read(ROOT / "skills" / "build" / "external-builders.md")
    for phrase in ["read-only commands", "`pwd`, `ls`, `cat`", "never `find`"]:
        if phrase not in guide:
            fail(f"external-builders: no '{phrase}' on the allow-list")
    brief = read(ROOT / "skills" / "build" / "builder-brief.md")
    for phrase in ["If a command this brief tells you to run is refused",
                   "If another command is refused, use your file tools and carry on"]:
        if phrase not in brief:
            fail(f"builder-brief: no '{phrase}'")


def check_milestone_merge_cost() -> None:
    """Issues #21-#23: a lane's step ends like a milestone; the merged result gets the whole suite;
    work that grows with the repository is checked for its cost."""
    orbit = read(ROOT / "commands" / "orbit.md")
    if "the end of each step is a milestone end" not in orbit:
        fail("commands/orbit.md: a feature lane's step does not end like a milestone")
    build = read(ROOT / "skills" / "build" / "SKILL.md")
    for phrase in ["or of a step of a feature lane", "a short status to the owner",
                   "run the whole suite on the merged result"]:
        if phrase not in build:
            fail(f"build: no '{phrase}'")
    code = read(ROOT / "skills" / "review" / "code-check.md")
    if "grows with the repository, the data or the test suite" not in code:
        fail("code-check: no check for work that grows with the repository")


def check_strict_fakes_real_data() -> None:
    """Lessons from a long AI product build (128 roadblocks grouped by cause): fakes as strict as their edge,
    data shaped like the real thing, tests that own their data, fallbacks that are counted, and checks on the
    live site only after the new version is running."""
    tests = read(ROOT / "skills" / "build" / "good-tests.md").lower()
    for phrase in ["as strict as the edge it replaces", "the edge's own serializer", "test what ships",
                   "shaped like the real thing", "more records than one page", "each test owns its data",
                   "passes when run alone"]:
        if phrase not in tests:
            fail(f"build/good-tests.md: no '{phrase}'")
    code = read(ROOT / "skills" / "review" / "code-check.md")
    for phrase in ["a fallback that logs and carries on", "the main path ran"]:
        if phrase not in code:
            fail(f"code-check: no '{phrase}'")
    keep = read(ROOT / "skills" / "keep-running" / "SKILL.md").lower()
    for phrase in ["fallbacks are counted", "the main path may never have worked"]:
        if phrase not in keep:
            fail(f"keep-running: no '{phrase}'")
    flight = read(ROOT / "skills" / "test-flight" / "SKILL.md")
    if "data shaped like the real thing" not in flight:
        fail("test-flight: end-to-end run does not ask for data shaped like the real thing")
    verify = read(ROOT / "skills" / "verify" / "SKILL.md")
    for phrase in ["Checked on the live product", "is the commit you mean to check"]:
        if phrase not in verify:
            fail(f"verify: no '{phrase}'")
    for case in ["build-fake-looser-than-edge", "build-tidy-test-data", "build-test-needs-order",
                 "review-silent-fallback", "verify-live-check-old-version"]:
        if not (ROOT / "evals" / case / "prompt.md").exists():
            fail(f"evals: no case '{case}'")


def check_corrections_and_claims() -> None:
    """Documents stay true to the product after approval: a correction keeps its ID and is swept through every
    document, an edited document's approval goes stale, every stated limit has a check, and a status claim
    about a feature comes from the code, not the task list."""
    orbit = read(ROOT / "commands" / "orbit.md")
    for phrase in ["| Correction |", "keeps its ID", "**The sweep.**", "republished only on the owner's yes",
                   "changed since approval", "git hash-object"]:
        if phrase not in orbit:
            fail(f"commands/orbit.md: no '{phrase}'")
    ignite = read(ROOT / "skills" / "ignite" / "SKILL.md")
    for phrase in ["## Scope changes and corrections", "**keeps its ID**", "fact's key words",
                   "republished only on the owner's yes"]:
        if phrase not in ignite:
            fail(f"skills/ignite: no '{phrase}'")
    prd = read(ROOT / "skills" / "ignite" / "templates" / "prd.md")
    scope = prd.split("## Scope changes", 1)[-1]
    for phrase in ["keeps its ID", "Old → new", "sweep"]:
        if phrase not in scope:
            fail(f"prd template: Scope changes has no '{phrase}'")
    state = read(ROOT / "skills" / "ignite" / "templates" / "state.md")
    for phrase in ["Documents and hash", "git hash-object", "changed since approval"]:
        if phrase not in state:
            fail(f"state template: no '{phrase}' in Gates")
    assemble = read(ROOT / "skills" / "assemble" / "SKILL.md")
    if "number, limit, cap or timing" not in assemble:
        fail("assemble: a stated limit must map to an acceptance check on a task")
    if '"The limit is in the design; the code will follow it."' not in assemble:
        fail("assemble: no red flag for a limit without a check")
    verify = read(ROOT / "skills" / "verify" / "SKILL.md")
    for phrase in ["## Status from code", "**not built**", '"The task list says done."']:
        if phrase not in verify:
            fail(f"verify: no '{phrase}'")
    for case in ["orbit-correction-keeps-id", "orbit-sweep-shared-page", "orbit-approval-stale",
                 "assemble-limit-without-check", "verify-status-from-code"]:
        if not (ROOT / "evals" / case / "graders" / "criteria.md").exists():
            fail(f"evals: no case '{case}'")


def main() -> int:
    data = check_json()
    check_versions(data)
    check_skills()
    check_name_clashes()
    check_existing_products()
    check_links()
    check_evals()
    check_field_feedback()
    check_field_feedback_v09()
    check_field_feedback_v010()
    check_governance_artifacts()
    check_test_craft()
    check_hosting_sourcing()
    check_agent_guardrails()
    check_agent_operations()
    check_value_and_autonomy()
    check_quality_drift()
    check_explainer_build_lessons()
    check_quality_designed_in()
    check_memory_retrieval_loops()
    check_builder_refusals()
    check_milestone_merge_cost()
    check_strict_fakes_real_data()
    check_corrections_and_claims()
    sys.path.insert(0, str(ROOT / "tests"))
    check_token_meter()
    check_free_router()
    check_hook()
    check_plugin_hook()
    check_hooks_v030()
    check_agents()
    check_team_view()
    check_security_step()
    check_session_scan()
    check_install()
    check_install_safety()
    check_install_complete()
    if failures:
        print(f"{len(failures)} problem(s):")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("All checks passed: JSON, versions, skills, links, evals, the session-start hook and the installers.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
