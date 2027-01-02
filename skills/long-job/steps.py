"""Run long work in steps that can stop and go on: nothing finished is made twice, nothing is overwritten by surprise.

  python steps.py check plan.json            the programs, settings, files and disk space, in seconds
  python steps.py status plan.json           what would run, why, and how long it took last time; runs nothing
  python steps.py run plan.json [--only NAME]
  python steps.py yes plan.json NAME         a person looked at what this step made, and it is good
  python steps.py keep plan.json NAME        take the files that are there as the result of this step
  python steps.py again plan.json NAME       make this step again, also when nothing changed

plan.json, paths from its own folder:
{"needs": {"programs": ["ffmpeg"], "settings": ["API_KEY"], "env_file": ".env", "files": ["script.txt"], "free_gb": 5},
 "steps": [{"name": "voice", "run": ["python", "voice.py"], "reads": ["script.txt", "voice.py"], "makes": ["voice.wav"],
            "look": "Listen to the first and the last line.", "minutes": 30}]}

Exit: 0 finished, 1 a step failed, 2 the plan or the machine is not ready, 3 a person must look or decide, 4 another job runs.
Python 3 standard library only. One job at a time on a machine.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import shutil
import signal
import subprocess
import sys
import tempfile
import time

NEEDS = {"programs", "settings", "env_file", "files", "free_gb"}
STEP = {"name", "run", "reads", "makes", "look", "minutes"}
TELL_EVERY = 30  # seconds between two lines about a running step


class Stop(Exception):
    def __init__(self, code: int, text: str) -> None:
        super().__init__(text)
        self.code = code


def words(value, where: str) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(x, str) and x for x in value):
        raise Stop(2, f"{where}: write a list of texts")
    return value


def load(path: pathlib.Path) -> dict:
    try:
        plan = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise Stop(2, f"{path} cannot be read: {exc}") from None
    if not isinstance(plan, dict) or set(plan) - {"needs", "steps"} or not isinstance(plan.get("needs", {}), dict):
        raise Stop(2, 'the plan holds "needs" and "steps", and nothing else')
    needs = plan.setdefault("needs", {})
    if set(needs) - NEEDS:
        raise Stop(2, f"needs: nothing reads {sorted(set(needs) - NEEDS)}")
    for field in ("programs", "settings", "files"):
        needs[field] = words(needs.get(field, []), f"needs, {field}")
    if type(needs.get("free_gb", 0)) not in (int, float) or not isinstance(needs.get("env_file", ""), str):
        raise Stop(2, "needs: free_gb is a number and env_file is the name of a file")
    steps, names = plan.get("steps"), set()
    if not isinstance(steps, list) or not steps:
        raise Stop(2, "steps: there is none")
    for s in steps:
        if not isinstance(s, dict) or set(s) - STEP:
            raise Stop(2, f"a step holds only {sorted(STEP)}: {s}")
        name = s.get("name")
        if not isinstance(name, str) or not name or not all(c.isalnum() or c in "-_" for c in name) or name in names:
            raise Stop(2, f"name of a step: letters, digits, - and _, each name once: {name!r}")
        names.add(name)
        for field in ("run", "makes"):
            if not words(s.get(field), f"{name}, {field}"):
                raise Stop(2, f"{name}: {field} is empty")
        s["reads"] = words(s.get("reads", []), f"{name}, reads")
        if "minutes" in s and (type(s["minutes"]) not in (int, float) or s["minutes"] <= 0):
            raise Stop(2, f"{name}: minutes is a number above 0")
        if "look" in s and (not isinstance(s["look"], str) or not s["look"]):
            raise Stop(2, f"{name}: look says in words what a person must check")
    return plan


def file_hash(path: pathlib.Path) -> str | None:
    """None when there is no such file, or an empty one: a step that made an empty file made nothing."""
    if not path.is_file() or path.stat().st_size == 0:
        return None
    whole = hashlib.sha256()
    with path.open("rb") as f:
        while part := f.read(1 << 20):
            whole.update(part)
    return whole.hexdigest()


class Job:
    def __init__(self, path: pathlib.Path) -> None:
        self.plan, self.home = load(path), path.resolve().parent
        self.box = self.home / ".steps" / path.stem
        self.book = self.box / "state.json"
        try:
            self.state = json.loads(self.book.read_text(encoding="utf-8")) if self.book.is_file() else {}
        except ValueError:
            raise Stop(2, f"{self.book} is damaged. Look at it; without it every step counts as not made") from None

    def save(self) -> None:
        self.box.mkdir(parents=True, exist_ok=True)
        new = self.book.with_suffix(".new")
        new.write_text(json.dumps(self.state, indent=1), encoding="utf-8")
        os.replace(new, self.book)

    def step(self, name: str) -> dict:
        for s in self.plan["steps"]:
            if s["name"] == name:
                return s
        raise Stop(2, f"there is no step {name}")

    def hashes(self, names: list[str]) -> dict:
        return {n: file_hash(self.home / n) for n in names}

    def missing(self) -> list[str]:
        needs, out = self.plan["needs"], []
        out += [f"program not found: {p}" for p in needs["programs"] if not shutil.which(p)]
        kept = {}
        if needs.get("env_file"):
            env = self.home / needs["env_file"]
            if not env.is_file():
                out.append(f"file not found: {needs['env_file']}")
            else:
                for line in env.read_text(encoding="utf-8-sig").splitlines():
                    key, sep, value = line.strip().removeprefix("export ").partition("=")
                    if sep and not key.startswith("#"):
                        kept[key.strip()] = value.strip().strip("\"'")
        # an empty setting counts as missing, and a value is never printed
        out += [f"setting missing or empty: {k}" for k in needs["settings"] if not (os.environ.get(k) or kept.get(k))]
        made = {m for s in self.plan["steps"] for m in s["makes"]}
        first = [r for s in self.plan["steps"] for r in s["reads"] if r not in made]
        out += [f"file missing or empty: {f}" for f in dict.fromkeys([*needs["files"], *first]) if file_hash(self.home / f) is None]
        free = shutil.disk_usage(self.home).free / 1e9
        if free < needs.get("free_gb", 0):
            out.append(f"disk: {free:.1f} GB free, {needs['free_gb']} GB needed")
        return out

    def why(self, s: dict) -> str:
        """Why this step must run, or an empty text when its result can stay. Stops when a file is there that it did not make."""
        row, made = self.state.get(s["name"]), self.hashes(s["makes"])
        if row is None or not row.get("made"):
            there = [n for n, h in made.items() if h]
            if there and not (row and row.get("started")):
                raise Stop(3, f"{s['name']}: {', '.join(there)} is there already, and this job did not make it. "
                              f"Use it: keep. Make it new: again")
            return "it broke off last time" if row and row.get("started") else "not made yet"
        if row.get("again"):
            return "asked for again"
        if row["run"] != s["run"]:
            return "its command changed"
        now = self.hashes(s["reads"])
        changed = [n for n in s["reads"] if row["reads"].get(n) != now[n]]
        if changed or set(row["reads"]) != set(now):
            return "changed: " + ", ".join(changed or ["the list of files it reads"])
        gone = [n for n, h in made.items() if h is None]
        if gone or set(row["made"]) != set(made):
            return "not there: " + ", ".join(gone or ["a new file in its list"])
        other = [n for n, h in made.items() if h != row["made"][n]]
        if other:
            raise Stop(3, f"{s['name']}: {', '.join(other)} was changed after this step made it. "
                          f"Use it as it is: keep. Make it new: again")
        return ""

    def status(self) -> str:
        lines, before = [], False
        for s in self.plan["steps"]:
            took = (self.state.get(s["name"]) or {}).get("took")
            last = f", {took / 60:.1f} min last time" if took else ""
            try:
                why = self.why(s)
            except Stop as stop:
                lines.append(f"STOP  {stop}")
                before = True
                continue
            if why or before:
                lines.append(f"RUN   {s['name']}: {why or 'maybe, when a step before it changes its files'}{last}")
                before = True
            else:
                wait = " (waits for a yes)" if s.get("look") and not self.said_yes(s) else ""
                lines.append(f"KEEP  {s['name']}{wait}")
        return "\n".join(lines)

    def said_yes(self, s: dict) -> bool:
        row = self.state.get(s["name"]) or {}
        return bool(row.get("made")) and row.get("yes") == row["made"]

    def run(self, only: str | None) -> None:
        if only:
            self.step(only)
        wrong = self.missing()
        if wrong:
            raise Stop(2, "not ready:\n  " + "\n  ".join(wrong))
        print(self.status(), flush=True)
        for s in self.plan["steps"]:
            why = self.why(s)
            if why:
                if only and s["name"] != only:
                    raise Stop(3, f"you asked only for {only}, but {s['name']} would run too ({why}). Nothing was started")
                self.make(s)
            if s.get("look") and not self.said_yes(s):
                raise Stop(3, f"{s['name']} is made. A person must look first: {s['look']}\n"
                              f"  {', '.join(s['makes'])}\nGood: yes. Not good: change what it reads, then run")
            if s["name"] == only:
                return

    def make(self, s: dict) -> None:
        name, log = s["name"], self.box / f"{s['name']}.log"
        reads = self.hashes(s["reads"])
        if None in reads.values():
            raise Stop(2, f"{name}: missing or empty: {', '.join(n for n, h in reads.items() if h is None)}")
        old = self.state.get(name) or {}
        self.state[name] = {"started": True, **({"took": old["took"]} if old.get("took") else {})}
        self.save()
        print(f"{name}: started, log {log}", flush=True)
        start = told = time.monotonic()
        own = {} if os.name == "nt" else {"start_new_session": True}
        with log.open("wb") as out:
            try:  # no input: a program that asks a question ends instead of waiting for ever
                work = subprocess.Popen([shutil.which(s["run"][0]) or s["run"][0], *s["run"][1:]], cwd=self.home,
                                        stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, **own)
            except OSError as exc:
                raise Stop(1, f"{name}: cannot start {s['run'][0]}: {exc}") from None
            try:
                while True:
                    try:
                        code = work.wait(timeout=1)
                        break
                    except subprocess.TimeoutExpired:
                        pass
                    now = time.monotonic()
                    if "minutes" in s and now - start > s["minutes"] * 60:
                        end(work)
                        raise Stop(1, f"{name}: stopped after {s['minutes']} minutes, its limit\n{tail(log)}")
                    if now - told >= TELL_EVERY:
                        told = now
                        print(f"{name}: {(now - start) / 60:.1f} min, {tail(log, 1).strip()[:150]}", flush=True)
            except KeyboardInterrupt:
                end(work)
                raise Stop(1, f"{name}: stopped by hand. Run again to go on from here") from None
        made = self.hashes(s["makes"])
        empty = [n for n, h in made.items() if h is None]
        if code or empty:
            raise Stop(1, f"{name}: " + (f"ended with {code}" if code else f"ended well, but made no {', '.join(empty)}") + f"\n{tail(log)}")
        took = time.monotonic() - start
        self.state[name] = {"run": s["run"], "reads": reads, "made": made, "took": round(took, 1)}
        self.save()
        print(f"{name}: made in {took / 60:.1f} min", flush=True)

    def yes(self, s: dict) -> None:
        if self.why(s):
            raise Stop(3, f"{s['name']} is not up to date, so there is nothing to say yes to. Run it first")
        self.state[s["name"]]["yes"] = self.state[s["name"]]["made"]
        self.save()

    def keep(self, s: dict) -> None:
        made, reads = self.hashes(s["makes"]), self.hashes(s["reads"])
        if None in made.values():
            raise Stop(2, f"{s['name']}: not there or empty: {', '.join(n for n, h in made.items() if h is None)}")
        self.state[s["name"]] = {"run": s["run"], "reads": reads, "made": made}  # an old yes does not pass on
        self.save()

    def again(self, s: dict) -> None:
        row = self.state.setdefault(s["name"], {"started": True})
        row["again"] = True
        row.pop("yes", None)
        self.save()


def end(work: subprocess.Popen) -> None:
    """Stop the program with everything it started, and nothing else."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(work.pid)], capture_output=True, check=False)
    else:
        try:
            os.killpg(work.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    work.wait()


def tail(log: pathlib.Path, lines: int = 15) -> str:
    with log.open("rb") as f:
        f.seek(max(0, log.stat().st_size - 8000))
        text = f.read().decode("utf-8", "replace").replace("\r", "\n")
    return "\n".join([x for x in text.splitlines() if x.strip()][-lines:])


def lock():
    """One heavy job on this machine. The system frees the lock when the program ends, also after a crash."""
    path = pathlib.Path(os.environ.get("ORBIT_JOB_LOCK") or pathlib.Path(tempfile.gettempdir()) / "orbit-long-job.lock")
    held = path.open("a+b")
    try:
        if os.name == "nt":
            import msvcrt
            held.seek(1 << 20)
            msvcrt.locking(held.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        held.close()
        raise Stop(4, "another long job runs on this machine. Two together are slower than one after the other") from None
    return held


def main(args: list[str]) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    only = None
    if len(args) == 4 and args[0] == "run" and args[2] == "--only":
        only, args = args[3], args[:2]
    if not (len(args) == 2 and args[0] in ("check", "status", "run") or len(args) == 3 and args[0] in ("yes", "keep", "again")):
        print(__doc__, file=sys.stderr)
        return 2
    try:
        job = Job(pathlib.Path(args[1]))
        if args[0] == "check":
            wrong = job.missing()
            if wrong:
                raise Stop(2, "not ready:\n  " + "\n  ".join(wrong))
            print("ready")
        elif args[0] == "status":
            print(job.status())
        else:
            held = lock()
            try:
                job = Job(pathlib.Path(args[1]))  # read again: the job before may have changed it
                if args[0] == "run":
                    job.run(only)
                    print("finished")
                else:
                    getattr(job, args[0])(job.step(args[2]))
                    print(f"{args[0]}: {args[2]}")
            finally:
                held.close()
    except Stop as stop:
        print(stop, file=sys.stderr)
        return stop.code
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
