"""Tests for skills/build/budgets.py: the arithmetic, the warning at 80 percent, the stop at 100 percent,
and bad input. Offline, on made-up folders."""
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "build"))
import budgets as bud  # noqa: E402


def product(tmp: Path, limits: str = "", spend: str = "") -> Path:
    f = tmp / "docs" / "orbit" / "budgets.md"
    f.parent.mkdir(parents=True)
    f.write_text("# Budgets: x\n\n## Limits\n\n| Role | Limit |\n|---|---|\n" + limits +
                 "\n## Spend\n\n| Date | Role | Task | Tokens |\n|---|---|---|---|\n" + spend, encoding="utf-8")
    return tmp


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = bud.main(list(argv))
        except SystemExit as e:  # argparse errors
            code = e.code
    return code, out.getvalue(), err.getvalue()


class Numbers(unittest.TestCase):
    def test_good_forms(self):
        for text, want in [("800000", 800000), ("800,000", 800000), ("800k", 800000), ("1.5m", 1500000), (" 60K ", 60000)]:
            self.assertEqual(bud.parse_tokens(text), want, text)

    def test_bad_forms(self):
        for text in ["", "abc", "-5", "0", "0k", "1.5", "nan", "inf", "1e6", "12,34", "5 tokens", "--1", "+3"]:
            with self.assertRaises(ValueError, msg=text):
                bud.parse_tokens(text)

    def test_zero_only_when_allowed(self):
        self.assertEqual(bud.parse_tokens("0", allow_zero=True), 0)


class Levels(unittest.TestCase):
    def test_edges(self):
        self.assertEqual(bud.level(79, 100), "ok")
        self.assertEqual(bud.level(80, 100), "warn")
        self.assertEqual(bud.level(99, 100), "warn")
        self.assertEqual(bud.level(100, 100), "stop")
        self.assertEqual(bud.level(500, 100), "stop")
        self.assertEqual(bud.level(10 ** 9, None), "ok")

    def test_percent(self):
        self.assertEqual(bud.percent(50, 200), 25)
        self.assertIsNone(bud.percent(5, None))


class Check(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.tmp = Path(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def test_missing_file_means_no_limits(self):
        code, out, _ = run("check", "builder", "--root", str(self.tmp))
        self.assertEqual(code, 0)
        self.assertIn("no limits", out)

    def test_ok_warn_stop_for_a_role(self):
        product(self.tmp, "| builder | 1000 |\n", "| d | builder | T1 | 700 |\n")
        self.assertEqual(run("check", "builder", "--root", str(self.tmp))[0], 0)
        run("record", "builder", "100", "--task", "T2", "--root", str(self.tmp))
        code, out, _ = run("check", "builder", "--root", str(self.tmp))
        self.assertEqual((code, "WARN" in out), (0, True))
        run("record", "builder", "200", "--root", str(self.tmp))
        code, out, _ = run("check", "builder", "--root", str(self.tmp))
        self.assertEqual(code, 1)
        self.assertIn("STOP", out)
        self.assertIn("ask", out)

    def test_other_roles_not_stopped_by_one_role(self):
        product(self.tmp, "| builder | 1000 |\n", "| d | builder | T1 | 5000 |\n")
        self.assertEqual(run("check", "code-checker", "--root", str(self.tmp))[0], 0)

    def test_total_stops_every_role(self):
        product(self.tmp, "| total | 1000 |\n", "| d | builder | T1 | 600 |\n| d | code-checker | T1 | 500 |\n")
        for role in ("builder", "task-checker", "supervisor"):
            self.assertEqual(run("check", role, "--root", str(self.tmp))[0], 1, role)

    def test_total_is_the_sum(self):
        b = bud.load(product(self.tmp, "", "| d | builder | T1 | 600 |\n| d | builder | T2 | 400 |\n| d | task-checker | T1 | 5 |\n"))
        self.assertEqual((b.total_spent, b.spend["builder"]), (1005, 1000))

    def test_checking_total_itself(self):
        product(self.tmp, "| total | 100 |\n", "| d | builder | T1 | 100 |\n")
        self.assertEqual(run("check", "total", "--root", str(self.tmp))[0], 1)

    def test_unknown_role_refused(self):
        product(self.tmp, "| builder | 1000 |\n")
        self.assertEqual(run("check", "wizard", "--root", str(self.tmp))[0], 2)
        self.assertEqual(run("record", "wizard", "5", "--root", str(self.tmp))[0], 2)

    def test_bad_limits_are_not_read_as_no_limit(self):
        for bad in ["0", "-5", "lots", "", "1.5"]:
            root = self.tmp / bad.replace(".", "p").replace("-", "m").replace("", "x")
            root.mkdir(parents=True, exist_ok=True)
            product(root, f"| builder | {bad} |\n")
            code, out, _ = run("check", "builder", "--root", str(root))
            self.assertEqual(code, 2, bad)
            self.assertIn("cannot be trusted", out)

    def test_unknown_role_in_file_is_a_problem(self):
        product(self.tmp, "| wizard | 5 |\n")
        self.assertEqual(run("check", "builder", "--root", str(self.tmp))[0], 2)

    def test_bad_spend_row_is_a_problem_not_zero(self):
        product(self.tmp, "| builder | 1000 |\n", "| d | builder | T1 | lots |\n")
        self.assertEqual(run("check", "builder", "--root", str(self.tmp))[0], 2)
        product_dir = Path(tempfile.mkdtemp(dir=self.tmp))
        product(product_dir, "| builder | 1000 |\n", "| d | builder | T1 | -50 |\n")
        self.assertEqual(run("check", "builder", "--root", str(product_dir))[0], 2)

    def test_two_limits_for_a_role(self):
        product(self.tmp, "| builder | 1000 |\n| builder | 9999 |\n")
        self.assertEqual(run("check", "builder", "--root", str(self.tmp))[0], 2)

    def test_damaged_file_does_not_crash(self):
        f = self.tmp / "docs" / "orbit" / "budgets.md"
        f.parent.mkdir(parents=True)
        f.write_bytes(b"\xff\xfe## Limits\n|||\n| a | b\n\x00\x00")
        self.assertIn(run("status", "--root", str(self.tmp))[0], (0, 2))

    def test_status_lists_every_role_with_state(self):
        product(self.tmp, "| total | 1000 |\n| builder | 100 |\n", "| d | builder | T1 | 85 |\n")
        code, out, _ = run("status", "--root", str(self.tmp))
        self.assertEqual(code, 0)
        self.assertIn("builder: 85 of 100 (85%) warn", out)
        self.assertIn("total: 85 of 1,000 (8%) ok", out)


class Record(unittest.TestCase):
    def test_record_creates_the_file_without_limits(self):
        with tempfile.TemporaryDirectory() as t:
            code, out, _ = run("record", "builder", "1,200", "--task", "T3", "--root", t)
            self.assertEqual(code, 0)
            b = bud.load(t)
            self.assertEqual((b.spend, b.limits, b.problems), ({"builder": 1200}, {}, []))
            self.assertEqual(run("check", "builder", "--root", t)[0], 0)

    def test_record_bad_input(self):
        with tempfile.TemporaryDirectory() as t:
            for argv in (["builder", "-5"], ["builder", "abc"], ["builder", ""], ["total", "5"],
                         ["builder", "5", "--task", "../x"], ["builder", "5", "--task", "a b"]):
                self.assertEqual(run("record", *argv, "--root", t)[0], 2, argv)
            self.assertFalse((Path(t) / "docs" / "orbit" / "budgets.md").exists() and bud.load(t).spend)

    def test_agent_files_match_the_role_list(self):
        names = {p.stem for p in (ROOT / "agents").glob("*.md")}
        self.assertEqual(names, set(bud.ROLES))

    def test_template_parses_clean(self):
        with tempfile.TemporaryDirectory() as t:
            dest = Path(t) / "docs" / "orbit"
            dest.mkdir(parents=True)
            (dest / "budgets.md").write_text((ROOT / "skills" / "build" / "templates" / "budgets.md").read_text(encoding="utf-8"),
                                             encoding="utf-8")
            b = bud.load(t)
            self.assertEqual(b.problems, [])
            self.assertEqual(b.limits["builder"], 800000)


if __name__ == "__main__":
    unittest.main()
