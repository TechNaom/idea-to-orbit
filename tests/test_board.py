"""Tests for skills/build/board.py: the team view is built from the product's files, escapes every piece of
text, and copes with missing or damaged files."""
import contextlib
import io
import re
import sys
import tempfile
import time
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "build"))
import board  # noqa: E402
import checkout as co  # noqa: E402

EVIL = '<script>alert("x")</script>'
STATE = """# Product state: Demo <b>Co</b>

## Current

- Stage: build
- Status: in progress   <!-- note -->
- Profile: startup

## Gates

| Stage | Status | Approved by | Date | Documents and hash |
|---|---|---|---|---|
| ignite | approved | owner | 2026-12-01 | brief.md 123 |
| blueprint | waiting for approval | | | |
| assemble | approved | | | |

## In flight

- Fix lane: something

## Open questions

- Which region? (blocks: blueprint)

## Log

- 2026-12-01 ignite started.

## Snapshots

- 2026-12-02 10:00 UTC (end) | stage: build; task: T2; uncommitted files: 3; last commit: abc fix
"""
TASKS = f"""# Tasks: Demo

## Milestones

| Milestone | Leaves the product able to | Tasks |
|---|---|---|
| M1 Skeleton | work | T1-T4 |

## M1 Skeleton

| ID | Task | Serves | Test | Done check | Depends on | Size | Issue | Status |
|---|---|---|---|---|---|---|---|---|
| T1 | Set up CI | N1 | t | d | - | S | #1 | done |
| T2 | {EVIL} | R1 | t | d | T1 | M | #2 | |
| T3 | Review me | R1 | t | d | T1 | S | #3 | in review |
| T4 | Stuck | R1 | t | d | T2 | S | #4 | blocked |
| T5 | Untouched | R1 | t | d | T2 | S | #5 | |

## Coverage

| Requirement | Tasks |
|---|---|
| R1 | T2 |
"""
JOURNAL = """# Journal: Demo

| When | Kind | What | Commit |
|---|---|---|---|
| 2026-12-02 10:00 | Roadblock | **Hit a wall.** Cause: x. | abc |
| 2026-12-01 09:00 | Decision | Chose <i>this</i> | - |
"""


def product(tmp: Path, **files) -> Path:
    d = tmp / "docs" / "orbit"
    d.mkdir(parents=True)
    for name, text in {"STATE.md": STATE, "tasks.md": TASKS, "JOURNAL.md": JOURNAL, **files}.items():
        if text is not None:
            (d / name).write_text(text, encoding="utf-8")
    return tmp


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags, self.attrs = [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attrs.append((tag, dict(attrs)))


class Board(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def page(self, **files) -> str:
        root = product(self.tmp, **files)
        co.claim(root, "T2", "builder", now=time.time() - 5 * 3600)
        out = board.build(root)
        self.assertEqual(out, root / "docs" / "orbit" / "board.html")
        return out.read_text(encoding="utf-8")

    def test_text_from_files_is_escaped(self):
        page = self.page()
        self.assertNotIn("<script>alert", page)
        self.assertIn("&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt;", page)
        self.assertNotIn("<b>Co</b>", page)
        self.assertNotIn("<i>this</i>", page)
        self.assertEqual(page.count("<script"), 1)  # only the page's own filter script

    def test_hostile_agent_name_and_attribute_breakout(self):
        page = self.page(**{"tasks.md": TASKS.replace("| S | #5 |", '| S"><img src=x onerror=alert(1)> | #5 |')})
        self.assertNotIn("<img", page)
        p = Tags()
        p.feed(page)
        self.assertNotIn("img", p.tags)
        for _tag, attrs in p.attrs:
            self.assertFalse(any(k.startswith("on") for k in attrs), attrs)

    def test_page_is_self_contained(self):
        page = self.page()
        self.assertNotRegex(page, r"(?i)(src|href)\s*=\s*[\"']?(https?:)?//")
        self.assertNotRegex(page, r"(?i)<(link|img|iframe|object|embed)\b")
        self.assertNotIn("@import", page)
        self.assertNotIn("url(", page)

    def test_accessibility_basics(self):
        page = self.page()
        self.assertIn('<html lang="en">', page)
        self.assertEqual(page.count("<h1>"), 1)
        self.assertIn("prefers-color-scheme:dark", page)
        self.assertIn('scope="col"', page)
        self.assertIn("<caption>", page)
        self.assertIn('name="viewport"', page)
        self.assertNotIn("<table>\n<tr", page)

    def test_sections_present(self):
        page = self.page()
        for heading in ["Stage and gates", "Waiting for your yes", "The team", "Cards", "Budget", "Recent journal rows",
                        "Latest snapshot"]:
            self.assertIn(f">{heading}</h2>", page)

    def test_cards_land_in_the_right_column(self):
        d = board.collect(product(self.tmp))
        col = {c["id"]: c["column"] for c in d["cards"]}
        self.assertEqual(col, {"T1": "done", "T2": "todo", "T3": "in review", "T4": "blocked", "T5": "todo"})
        co.claim(self.tmp, "T2", "builder", now=time.time() - 5 * 3600)
        d = board.collect(self.tmp)
        t2 = next(c for c in d["cards"] if c["id"] == "T2")
        self.assertEqual((t2["column"], t2["owner"], t2["age"]), ("checked out", "builder", "5 h"))
        co.claim(self.tmp, "T1", "builder-2")  # a done card stays done
        self.assertEqual(next(c for c in board.collect(self.tmp)["cards"] if c["id"] == "T1")["column"], "done")

    def test_team_lists_the_agents_and_who_holds_what(self):
        d = board.collect(product(self.tmp))
        co.claim(self.tmp, "T5", "builder-2")
        d = board.collect(self.tmp)
        names = {r["name"] for r in d["roles"]}
        self.assertEqual(names, {p.stem for p in (ROOT / "agents").glob("*.md")})
        self.assertEqual(next(r for r in d["roles"] if r["name"] == "builder")["cards"], ["T5"])

    def test_waiting_for_your_yes(self):
        root = product(self.tmp)
        (root / "docs" / "orbit" / "approvals.md").write_text(
            "# Approvals\n\n## Guard blocks\n\n- 2026-12-02 10:00 UTC | force-push | git push --force\n", encoding="utf-8")
        (root / "docs" / "orbit" / "budgets.md").write_text(
            "## Limits\n\n| Role | Limit |\n|---|---|\n| builder | 100 |\n\n## Spend\n\n| Date | Role | Task | Tokens |\n|---|---|---|---|\n"
            "| d | builder | T2 | 100 |\n", encoding="utf-8")
        waiting = board.collect(root)["waiting"]
        kinds = [k for k, _ in waiting]
        self.assertEqual(sorted(kinds), ["Budget stop", "Gate", "Gate", "Guard block", "Question"])
        text = " ".join(w for _, w in waiting)
        self.assertIn("blueprint: waiting for approval", text)
        self.assertIn("assemble: marked approved with no recorded yes", text)
        self.assertIn("builder has used 100 of 100", text)

    def test_nothing_waiting_says_so(self):
        quiet = STATE.replace("| blueprint | waiting for approval | | | |", "| blueprint | approved | owner | d | x |") \
            .replace("| assemble | approved | | | |", "| assemble | approved | owner | d | x |") \
            .replace("- Which region? (blocks: blueprint)", "- None.")
        page = self.page(**{"STATE.md": quiet})
        self.assertIn("Nothing is waiting for you.", page)

    def test_budget_rows_and_states(self):
        spend = "".join(f"| d | {r} | T1 | {n} |\n" for r, n in [("builder", 850), ("code-checker", 100), ("task-checker", 10)])
        page = self.page(**{"budgets.md": "## Limits\n\n| Role | Limit |\n|---|---|\n| builder | 1000 |\n| code-checker | 100 |\n"
                            "| total | 100000 |\n\n## Spend\n\n| Date | Role | Task | Tokens |\n|---|---|---|---|\n" + spend})
        self.assertIn("warning: 80% or more", page)
        self.assertIn("stopped: 100% or more", page)
        self.assertIn("<progress", page)

    def test_journal_snapshot_and_log(self):
        page = self.page()
        self.assertIn("Hit a wall. Cause: x.", page)
        self.assertIn("2026-12-02 10:00 UTC (end)", page)
        self.assertNotIn("**", page)

    def test_missing_optional_files(self):
        root = product(self.tmp, **{"tasks.md": None, "JOURNAL.md": None})
        out = board.build(root)
        page = out.read_text(encoding="utf-8")
        self.assertIn("No task cards found", page)
        self.assertIn("No journal rows yet", page)
        self.assertIn("No budgets set", page)

    def test_no_state_file_refuses(self):
        with self.assertRaises(FileNotFoundError):
            board.build(self.tmp)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(board.main(["--root", str(self.tmp)]), 1)

    def test_damaged_files_do_not_crash(self):
        root = product(self.tmp, **{"tasks.md": "|||\n| T1 |\n| T1 | x | y |\n\x00\x00", "JOURNAL.md": "| 2026-01-01 |\n|",
                                    "budgets.md": "## Limits\n| a |\n", "STATE.md": "# Product state:\n## Gates\n| x |\n"})
        (root / "docs" / "orbit" / "checkout").mkdir()
        (root / "docs" / "orbit" / "checkout" / "t1.lock").write_text("\x00{")
        self.assertTrue(board.build(root).exists())

    def test_cli_writes_to_out_and_is_deterministic(self):
        root = product(self.tmp)
        out = self.tmp / "x.html"
        argv = ["--root", str(root), "--out", str(out), "--now", "2026-12-03T10:00:00Z"]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(board.main(argv), 0)
            first = out.read_text(encoding="utf-8")
            board.main(argv)
        self.assertEqual(first, out.read_text(encoding="utf-8"))
        self.assertIn("2026-12-03 10:00:00 UTC", first)
        self.assertFalse(list(self.tmp.glob("*.tmp")))

    def test_sample_product_builds(self):
        sample = ROOT / "examples" / "repo-pulse"
        out = self.tmp / "sample.html"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(board.main(["--root", str(sample), "--out", str(out)]), 0)
        self.assertIn("Repo Pulse", out.read_text(encoding="utf-8"))
        self.assertFalse((sample / "docs" / "orbit" / "board.html").exists())


if __name__ == "__main__":
    unittest.main()
