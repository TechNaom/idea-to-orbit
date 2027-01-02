"""The step runner of the long-job skill: finished work stays, other people's files stay, and a yes belongs to one file."""
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

TOOL = pathlib.Path(__file__).resolve().parent.parent / "skills" / "long-job" / "steps.py"
spec = importlib.util.spec_from_file_location("orbit_steps", TOOL)
steps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(steps)


class Said(io.StringIO):
    def reconfigure(self, **_):
        pass


COPY = "import sys,pathlib as p; p.Path(sys.argv[2]).write_text(p.Path(sys.argv[1]).read_text()+sys.argv[3])"


class Steps(unittest.TestCase):
    def setUp(self):
        self.box = tempfile.TemporaryDirectory()
        self.addCleanup(self.box.cleanup)
        self.dir = pathlib.Path(self.box.name)
        env = mock.patch.dict(os.environ, {"ORBIT_JOB_LOCK": str(self.dir / "lock")})
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("NEEDED_KEY", None)
        (self.dir / "a.txt").write_text("a")
        self.plan()

    def copy(self, name, source, to, **more):
        return {"name": name, "run": [sys.executable, "-c", COPY, source, to, name], "reads": [source], "makes": [to], **more}

    def plan(self, needs=None, steps=None):
        steps = steps or [self.copy("one", "a.txt", "b.txt"), self.copy("two", "b.txt", "c.txt")]
        (self.dir / "plan.json").write_text(json.dumps({"needs": needs or {}, "steps": steps}), encoding="utf-8")

    def tool(self, *args):
        """In this process: starting Python again for every command makes the tests slow on a busy machine."""
        said = Said()
        with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
            code = steps.main([args[0], str(self.dir / "plan.json"), *args[1:]])
        return code, said.getvalue()

    def text(self, name):
        return (self.dir / name).read_text()

    def test_finished_steps_are_kept_and_the_reason_is_said(self):
        self.assertEqual(self.tool("run")[0], 0)
        self.assertEqual(self.text("c.txt"), "aonetwo")
        code, out = self.tool("run")
        self.assertEqual(code, 0)
        self.assertEqual(out.count("KEEP"), 2)
        self.assertNotIn("started", out)
        (self.dir / "a.txt").write_text("new")
        self.assertIn("RUN   one: changed: a.txt", self.tool("status")[1])
        self.assertEqual(self.text("c.txt"), "aonetwo")  # status runs nothing
        self.tool("run")
        self.assertEqual(self.text("c.txt"), "newonetwo")

    def test_only_never_starts_another_step(self):
        self.tool("run")
        (self.dir / "a.txt").write_text("new")
        code, out = self.tool("run", "--only", "two")
        self.assertEqual(code, 3)
        self.assertIn("one would run too", out)
        self.assertEqual(self.text("b.txt"), "aone")

    def test_a_file_it_did_not_make_is_never_overwritten(self):
        (self.dir / "b.txt").write_text("by hand")
        self.assertEqual(self.tool("run")[0], 3)
        self.assertEqual(self.text("b.txt"), "by hand")
        self.assertEqual(self.tool("keep", "one")[0], 0)
        self.assertEqual(self.tool("run")[0], 0)
        self.assertEqual(self.text("c.txt"), "by handtwo")
        (self.dir / "b.txt").write_text("changed by hand")
        self.assertEqual(self.tool("run")[0], 3)
        self.assertEqual(self.text("b.txt"), "changed by hand")
        self.tool("again", "one")
        self.assertEqual(self.tool("run")[0], 0)
        self.assertEqual(self.text("b.txt"), "aone")

    def test_a_yes_belongs_to_one_file(self):
        self.plan(steps=[self.copy("one", "a.txt", "b.txt", look="Is it nice?"), self.copy("two", "b.txt", "c.txt")])
        code, out = self.tool("run")
        self.assertEqual(code, 3)
        self.assertIn("Is it nice?", out)
        self.assertFalse((self.dir / "c.txt").exists())
        self.tool("yes", "one")
        self.assertEqual(self.tool("run")[0], 0)
        (self.dir / "a.txt").write_text("new")
        self.assertEqual(self.tool("yes", "one")[0], 3)  # not for a file that is out of date
        self.assertEqual(self.tool("run")[0], 3)  # the new file needs a new yes
        self.assertEqual(self.text("c.txt"), "aonetwo")

    def test_the_machine_is_checked_before_anything_runs(self):
        (self.dir / "keys").write_text("NEEDED_KEY=\n")
        self.plan(needs={"programs": ["no-such-program-x"], "settings": ["NEEDED_KEY"], "env_file": "keys", "files": ["gone.txt"]})
        for command in ("check", "run"):
            code, out = self.tool(command)
            self.assertEqual(code, 2)
            for part in ("no-such-program-x", "NEEDED_KEY", "gone.txt"):
                self.assertIn(part, out)
        self.assertFalse((self.dir / "b.txt").exists())
        (self.dir / "keys").write_text("NEEDED_KEY=secret-value\n")
        self.plan(needs={"settings": ["NEEDED_KEY"], "env_file": "keys"})
        code, out = self.tool("check")
        self.assertEqual(code, 0)
        self.assertNotIn("secret-value", out)

    def test_a_failed_step_goes_on_from_there(self):
        bad = {"name": "two", "run": [sys.executable, "-c", "print('the reason'); raise SystemExit(5)"], "reads": ["b.txt"], "makes": ["c.txt"]}
        self.plan(steps=[self.copy("one", "a.txt", "b.txt"), bad])
        code, out = self.tool("run")
        self.assertEqual(code, 1)
        self.assertIn("the reason", out)
        self.plan()
        code, out = self.tool("run")
        self.assertEqual(code, 0)
        self.assertIn("KEEP  one", out)

    def test_ending_well_without_a_result_is_a_failure(self):
        self.plan(steps=[{"name": "one", "run": [sys.executable, "-c", "open('b.txt','w')"], "makes": ["b.txt"]}])
        code, out = self.tool("run")
        self.assertEqual(code, 1)
        self.assertIn("made no b.txt", out)

    def test_a_program_that_asks_does_not_wait_for_ever(self):
        self.plan(steps=[{"name": "one", "run": [sys.executable, "-c", "input('Sure? ')"], "makes": ["b.txt"]}])
        self.assertEqual(self.tool("run")[0], 1)

    def test_a_step_ends_at_its_limit(self):
        self.plan(steps=[{"name": "one", "run": [sys.executable, "-c", "import time; time.sleep(50)"], "makes": ["b.txt"], "minutes": .02}])
        code, out = self.tool("run")
        self.assertEqual(code, 1)
        self.assertIn("its limit", out)

    def test_one_job_at_a_time(self):
        start = f"import subprocess,sys; sys.exit(subprocess.call([sys.executable, {str(TOOL)!r}, 'run', 'plan.json']))"
        self.plan(steps=[{"name": "one", "run": [sys.executable, "-c", start], "makes": ["b.txt"]}])
        code, out = self.tool("run")
        self.assertEqual(code, 1)
        self.assertIn("another long job runs", out)

    def test_a_field_that_nothing_reads_is_an_error(self):
        self.plan(steps=[self.copy("one", "a.txt", "b.txt", lok="typing mistake")])
        self.assertEqual(self.tool("status")[0], 2)
        self.plan(needs={"program": ["x"]})
        self.assertEqual(self.tool("status")[0], 2)


if __name__ == "__main__":
    unittest.main()
