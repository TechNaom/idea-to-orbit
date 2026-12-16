"""Tests for skills/build/checkout.py: one holder per card, an atomic claim, stale claims, bad ids."""
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "build" / "checkout.py"
sys.path.insert(0, str(ROOT / "skills" / "build"))
import checkout as co  # noqa: E402


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = co.main(list(argv))
        except SystemExit as e:
            code = e.code
    return code, out.getvalue(), err.getvalue()


class Basics(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = self._t.name

    def tearDown(self):
        self._t.cleanup()

    def test_claim_then_second_agent_refused(self):
        self.assertEqual(run("claim", "T5", "--agent", "builder", "--root", self.root)[0], 0)
        code, _, err = run("claim", "T5", "--agent", "builder-2", "--root", self.root)
        self.assertEqual(code, 1)
        self.assertIn("held by builder", err)
        self.assertIn("Do not start", err)

    def test_same_agent_claims_again_without_trouble(self):
        run("claim", "T5", "--agent", "builder", "--root", self.root)
        code, out, _ = run("claim", "T5", "--agent", "builder", "--root", self.root)
        self.assertEqual(code, 0)
        self.assertIn("already yours", out)

    def test_card_ids_are_case_insensitive(self):
        run("claim", "T5", "--agent", "builder", "--root", self.root)
        self.assertEqual(run("claim", "t5", "--agent", "builder-2", "--root", self.root)[0], 1)

    def test_release_by_the_holder_then_others_can_claim(self):
        run("claim", "T5", "--agent", "builder", "--root", self.root)
        self.assertEqual(run("release", "T5", "--agent", "builder", "--root", self.root)[0], 0)
        self.assertEqual(run("claim", "T5", "--agent", "builder-2", "--root", self.root)[0], 0)

    def test_release_by_another_agent_refused_and_lock_stays(self):
        run("claim", "T5", "--agent", "builder", "--root", self.root)
        code, _, err = run("release", "T5", "--agent", "task-checker", "--root", self.root)
        self.assertEqual(code, 1)
        self.assertIn("Only the holder", err)
        self.assertEqual([h["agent"] for h in co.holders(self.root)], ["builder"])

    def test_force_release_is_the_owners_call(self):
        run("claim", "T5", "--agent", "builder", "--root", self.root)
        self.assertEqual(run("release", "T5", "--agent", "x", "--force", "--root", self.root)[0], 0)
        self.assertEqual(co.holders(self.root), [])

    def test_release_of_an_unclaimed_card_is_harmless(self):
        code, out, _ = run("release", "T9", "--agent", "builder", "--root", self.root)
        self.assertEqual(code, 0)
        self.assertIn("not claimed", out)

    def test_bad_card_ids_refused_and_nothing_written_outside(self):
        outside = Path(self.root) / "outside"
        for bad in ["../x", "..", "../../etc/passwd", "a/b", "a\\b", "", " ", "T5 ", "t5.lock", "CON", "nul", "T" * 41,
                    "T5\n", "-x", ".hidden", "a:b", "T5/../T6"]:
            code, _, err = run("claim", bad, "--agent", "builder", "--root", self.root)
            self.assertEqual(code, 2, repr(bad))
            self.assertEqual(run("release", bad, "--agent", "builder", "--root", self.root)[0], 2, repr(bad))
        self.assertEqual(co.holders(self.root), [])
        self.assertFalse(outside.exists())
        locks = list((Path(self.root) / "docs" / "orbit" / "checkout").glob("*")) if (Path(self.root) / "docs" / "orbit" / "checkout").exists() else []
        self.assertEqual(locks, [])

    def test_bad_agent_names_refused(self):
        for bad in ["", "Builder", "../x", "a b", "1x", "x" * 41]:
            self.assertEqual(run("claim", "T5", "--agent", bad, "--root", self.root)[0], 2, repr(bad))
        self.assertEqual(run("claim", "T5", "--root", self.root)[0], 2)

    def test_bad_hours_refused(self):
        for bad in ["0", "-1", "abc", "nan", "inf"]:
            self.assertEqual(run("claim", "T5", "--agent", "builder", "--hours", bad, "--root", self.root)[0], 2, bad)

    def test_list(self):
        run("claim", "T5", "--agent", "builder", "--root", self.root)
        code, out, _ = run("list", "--json", "--root", self.root)
        data = json.loads(out)
        self.assertEqual((code, data[0]["card"], data[0]["agent"], data[0]["stale"]), (0, "T5", "builder", False))
        self.assertIn("T5: builder", run("list", "--root", self.root)[1])


class Stale(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = self._t.name

    def tearDown(self):
        self._t.cleanup()

    def test_stale_claim_is_taken_over(self):
        old = time.time() - 9 * 3600
        co.claim(self.root, "T5", "builder", now=old)
        self.assertTrue(co.holders(self.root)[0]["stale"])
        msg = co.claim(self.root, "T5", "builder-2")
        self.assertIn("took over from builder", msg)
        self.assertEqual([h["agent"] for h in co.holders(self.root)], ["builder-2"])

    def test_fresh_claim_is_not_taken(self):
        co.claim(self.root, "T5", "builder", now=time.time() - 3600)
        with self.assertRaises(co.Refused):
            co.claim(self.root, "T5", "builder-2")

    def test_expiry_is_configurable(self):
        co.claim(self.root, "T5", "builder", now=time.time() - 3 * 3600)
        with self.assertRaises(co.Refused):
            co.claim(self.root, "T5", "builder-2", hours=4)
        co.claim(self.root, "T5", "builder-2", hours=2)
        os.environ["ORBIT_CHECKOUT_HOURS"] = "1"
        try:
            co.claim(self.root, "T6", "builder", now=time.time() - 2 * 3600)
            co.claim(self.root, "T6", "builder-2")
        finally:
            del os.environ["ORBIT_CHECKOUT_HOURS"]

    def test_damaged_lock_counts_as_held_until_it_is_old(self):
        folder = Path(self.root) / "docs" / "orbit" / "checkout"
        folder.mkdir(parents=True)
        lock = folder / "t5.lock"
        lock.write_text("{not json")
        with self.assertRaises(co.Refused):
            co.claim(self.root, "T5", "builder")
        old = time.time() - 10 * 3600
        os.utime(lock, (old, old))
        co.claim(self.root, "T5", "builder")
        self.assertEqual(co.holders(self.root)[0]["agent"], "builder")

    def test_leftover_reclaim_guard_does_not_block_forever(self):
        co.claim(self.root, "T5", "builder", now=time.time() - 10 * 3600)
        guard = Path(self.root) / "docs" / "orbit" / "checkout" / "t5.reclaim"
        guard.write_text("")
        with self.assertRaises(co.Refused):
            co.claim(self.root, "T5", "builder-2")
        old = time.time() - 600
        os.utime(guard, (old, old))
        co.claim(self.root, "T5", "builder-2")


def start(root, card, agent):
    return subprocess.Popen([sys.executable, str(SCRIPT), "claim", card, "--agent", agent, "--root", root],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


class Concurrent(unittest.TestCase):
    def test_only_one_process_wins_a_fresh_claim(self):
        for round_ in range(5):
            with tempfile.TemporaryDirectory() as root:
                procs = [start(root, "T5", f"builder-{i}") for i in range(6)]
                codes = [p.wait(timeout=60) for p in procs]
                for p in procs:
                    p.stdout.close()
                    p.stderr.close()
                self.assertEqual(sorted(codes), [0, 1, 1, 1, 1, 1], f"round {round_}: {codes}")
                self.assertEqual(len(co.holders(root)), 1)

    def test_only_one_process_wins_a_stale_takeover(self):
        for round_ in range(5):
            with tempfile.TemporaryDirectory() as root:
                co.claim(root, "T5", "builder", now=time.time() - 20 * 3600)
                procs = [start(root, "T5", f"builder-{i}") for i in range(2, 6)]
                codes = [p.wait(timeout=60) for p in procs]
                for p in procs:
                    p.stdout.close()
                    p.stderr.close()
                self.assertEqual(codes.count(0), 1, f"round {round_}: {codes}")
                holder = co.holders(root)
                self.assertEqual(len(holder), 1)
                self.assertFalse(holder[0]["stale"])


if __name__ == "__main__":
    unittest.main()
