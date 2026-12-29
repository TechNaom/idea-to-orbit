"""The exam runner of the golden-set skill: it must catch wrong answers, and never read a broken file as good."""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

TOOL = pathlib.Path(__file__).resolve().parent.parent / "skills" / "golden-set" / "golden.py"
CASE = {"id": "days", "input": "how many days?", "must": ["30 days"], "must_not": ["14 days"], "wrong": "You have 14 days."}


class Golden(unittest.TestCase):
    def setUp(self):
        self.box = tempfile.TemporaryDirectory()
        self.addCleanup(self.box.cleanup)
        self.dir = pathlib.Path(self.box.name)

    def cases(self, *cases):
        path = self.dir / "cases.jsonl"
        path.write_text("\n".join(c if isinstance(c, str) else json.dumps(c) for c in cases), encoding="utf-8")
        return str(path)

    def tool(self, *args, says=None):
        if says is not None:
            script = self.dir / "ask.py"
            script.write_text(says, encoding="utf-8")
            args = (*args, "--", sys.executable, str(script))
        done = subprocess.run([sys.executable, str(TOOL), *args], capture_output=True, text=True, encoding="utf-8", timeout=60)
        return done.returncode, done.stdout + done.stderr

    def test_right_and_wrong_answers(self):
        cases = self.cases(CASE)
        self.assertEqual(self.tool("run", cases, "--min", "100", says="print('You have 30 DAYS.')")[0], 0)
        code, out = self.tool("run", cases, "--min", "100", says="print('30 days, not 14 days')")
        self.assertEqual(code, 1)
        self.assertIn("must not say", out)

    def test_the_question_arrives(self):
        case = {"id": "echo", "input": "ప్రశ్న?", "equals": "ప్రశ్న?"}
        says = "import sys; sys.stdout.reconfigure(encoding='utf-8'); sys.stdin.reconfigure(encoding='utf-8'); print(sys.stdin.read())"
        self.assertEqual(self.tool("run", self.cases(case), "--min", "100", says=says)[0], 0)

    def test_figures(self):
        case = {"id": "sum", "input": "total?", "number": "1,234.50"}
        for answer, code in (("It is 1234.5.", 0), ("Rs 1,234.50 in all", 0), ("11234.50", 1), ("1234", 1)):
            self.assertEqual(self.tool("run", self.cases(case), "--min", "100", says=f"print({answer!r})")[0], code, answer)

    def test_worse_stops_also_when_the_total_is_the_same(self):
        cases = self.cases({"id": "a", "input": "a", "must": ["yes a"]}, {"id": "b", "input": "b", "must": ["yes b"]})
        old = str(self.dir / "old.json")
        self.assertEqual(self.tool("run", cases, "--save", old, says="print('yes a')")[0], 0)
        code, out = self.tool("run", cases, "--compare", old, says="print('yes b')")
        self.assertEqual(code, 1)
        self.assertIn("right before, wrong now: a", out)

    def test_a_removed_case_is_seen(self):
        old = str(self.dir / "old.json")
        self.tool("run", self.cases(CASE, {"id": "x", "input": "x", "must": ["y"]}), "--save", old, says="print('30 days')")
        code, out = self.tool("run", self.cases(CASE), "--compare", old, says="print('30 days')")
        self.assertEqual(code, 1)
        self.assertIn("GONE", out)

    def test_a_program_that_fails_or_is_silent_is_wrong(self):
        for says in ("print('30 days'); raise SystemExit(3)", "pass"):
            self.assertEqual(self.tool("run", self.cases(CASE), "--min", "1", says=says)[0], 1)

    def test_a_slow_program_is_wrong(self):
        code, out = self.tool("run", self.cases(CASE), "--min", "1", "--seconds", "1", says="import time; time.sleep(20)")
        self.assertEqual(code, 1)
        self.assertIn("no answer in 1 seconds", out)

    def test_only_a_person_can_say(self):
        code, out = self.tool("run", self.cases({"id": "tone", "input": "hi", "person": "Is it friendly?"}), says="print('hello')")
        self.assertEqual(code, 0)
        self.assertIn("PERSON tone", out)
        self.assertNotIn("percent", out)

    def test_the_exam_is_tested(self):
        self.assertEqual(self.tool("check", self.cases(CASE))[0], 0)
        blind = {**CASE, "must": ["days"], "must_not": ["never"]}
        code, out = self.tool("check", self.cases(blind))
        self.assertEqual(code, 1)
        self.assertIn("this wrong answer passes", out)
        self.assertEqual(self.tool("check", self.cases({"id": "b", "input": "q", "must_not": ["x"]}))[0], 1)

    def test_a_broken_file_is_never_good(self):
        for bad in ("", "{", "[]", {**CASE, "mustnot": ["x"]}, {"id": "a", "input": "q"}, {**CASE, "must": []},
                    {**CASE, "input": " "}, {**CASE, "regex": "("}, {**CASE, "number": "many"}):
            self.assertEqual(self.tool("check", self.cases(bad))[0], 2, bad)
        self.assertEqual(self.tool("check", self.cases(CASE, CASE))[0], 2)
        self.assertEqual(self.tool("run", self.cases(CASE))[0], 2)
        self.assertEqual(self.tool("check", str(self.dir / "none.jsonl"))[0], 2)


if __name__ == "__main__":
    unittest.main()
