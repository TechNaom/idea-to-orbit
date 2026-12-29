#!/usr/bin/env python3
"""An exam for anything that answers questions. Python 3 standard library only.

  golden.py check cases.jsonl
  golden.py run cases.jsonl [--save out.json] [--compare old.json] [--min 90] [--seconds 60] -- <program> [arguments]

The program gets one question on standard input and prints its answer. Exit codes: 0 good, 1 the exam or the answers
failed, 2 the file or the call is wrong (never read as "good").
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

RULES = ("must", "must_not", "number", "equals", "regex")
FIELDS = {"id", "input", "source", "tags", "wrong", "person", *RULES}
FIGURE = re.compile(r"(?<![\w.,])-?\d[\d,]*(?:\.\d+)?(?!\w)")


class Bad(Exception):
    """The file or the call is wrong."""


def many(value) -> list[str]:
    values = value if isinstance(value, list) else [value]
    if not values or not all(isinstance(v, str) and v.strip() for v in values):
        raise Bad(f"expected text or a list of texts, got {value!r}")
    return values


def load(path: Path) -> list[dict]:
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError) as error:
        raise Bad(f"{path}: {error}") from None
    cases, seen = [], set()
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            case = json.loads(line)
            if not isinstance(case, dict):
                raise Bad("not a case")
            name = case.get("id")
            if not isinstance(name, str) or not name or name in seen:
                raise Bad(f"id missing or used twice: {name!r}")
            if not isinstance(case.get("input"), str) or not case["input"].strip():
                raise Bad("no input")
            if unknown := set(case) - FIELDS:
                raise Bad(f"unknown field {sorted(unknown)}; nothing would read it")
            if not any(rule in case for rule in RULES) and not case.get("person"):
                raise Bad("no rule: nothing decides whether an answer is right")
            for field in ("must", "must_not", "wrong", "tags"):
                if field in case:
                    case[field] = many(case[field])
            if "equals" in case and not isinstance(case["equals"], str):
                raise Bad("equals must be text")
            if "number" in case:
                case["number"] = str(Decimal(str(case["number"]).replace(",", "")))
            if "regex" in case:
                re.compile(case["regex"])
        except (Bad, ValueError, TypeError, InvalidOperation, re.error) as error:
            raise Bad(f"{path}, line {number}: {error}") from None
        seen.add(name)
        cases.append(case)
    if not cases:
        raise Bad(f"{path}: no cases")
    return cases


def coded(case: dict) -> bool:
    return any(rule in case for rule in RULES)


def faults(case: dict, answer: str) -> list[str]:
    """Why this answer is wrong; an empty list means right."""
    low, out = answer.casefold(), []
    out += [f"missing: {t}" for t in case.get("must", []) if t.casefold() not in low]
    out += [f"must not say: {t}" for t in case.get("must_not", []) if t.casefold() in low]
    if "equals" in case and answer.strip() != case["equals"].strip():
        out.append(f"not equal to: {case['equals']}")
    if "regex" in case and not re.search(case["regex"], answer):
        out.append(f"does not fit: {case['regex']}")
    if "number" in case and Decimal(case["number"]) not in [Decimal(f.replace(",", "")) for f in FIGURE.findall(answer)]:
        out.append(f"figure missing: {case['number']}")
    if not answer.strip():
        out.append("empty answer")
    return out


def check(cases: list[dict]) -> int:
    """Tests the exam: it must catch the wrong answers it was given."""
    broken = 0
    for case in filter(coded, cases):
        only_bans = not any(rule in case for rule in RULES if rule != "must_not")
        if only_bans:
            print(f"WEAK   {case['id']}: only must_not, so almost any answer passes")
        if "wrong" not in case:
            print(f"NOTE   {case['id']}: no wrong answer to test it with")
        for wrong in case.get("wrong", []):
            if not faults(case, wrong):
                broken += 1
                print(f"BROKEN {case['id']}: this wrong answer passes: {wrong}")
        broken += only_bans
    tested = sum("wrong" in c for c in cases if coded(c))
    print(f"{len(cases)} cases, {tested} tested with a wrong answer, {broken} to repair")
    return 1 if broken else 0


def ask(program: list[str], question: str, seconds: float) -> tuple[str, str]:
    """The answer, and what went wrong with the program."""
    try:
        run = subprocess.run(program, input=question, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=seconds)
    except subprocess.TimeoutExpired:
        return "", f"no answer in {seconds:g} seconds"
    except OSError as error:
        raise Bad(f"cannot start {program[0]}: {error}") from None
    return run.stdout, f"the program stopped with code {run.returncode}" if run.returncode else ""


def earlier(path: Path) -> dict[str, bool]:
    try:
        old = json.loads(path.read_text(encoding="utf-8"))["cases"]
        return {name: bool(result["right"]) for name, result in old.items() if result["right"] is not None}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise Bad(f"{path} is not a saved result: {error}") from None


def run(cases: list[dict], program: list[str], save: Path | None, old: dict[str, bool], least: float, seconds: float) -> int:
    results, worse, marked, right = {}, [], 0, 0
    for case in cases:
        answer, trouble = ask(program, case["input"], seconds)
        why = [trouble] if trouble else faults(case, answer) if coded(case) else []
        good = not why if trouble or coded(case) else None  # None: only a person can say
        results[case["id"]] = {"right": good, "why": why, "answer": answer.strip()}
        if good is not None:
            marked, right = marked + 1, right + good
        if good is False:
            print(f"WRONG  {case['id']}: {'; '.join(why)}")
            if old.get(case["id"]):
                worse.append(case["id"])
        if case.get("person"):
            print(f"PERSON {case['id']}: {case['person']}")
    gone = sorted(set(old) - set(results))
    share = 100 * right / marked if marked else 0.0
    print(f"{right} of {marked} right ({share:.1f} percent)" if marked else "nothing was marked by code; a person has to judge")
    if worse:
        print("WORSE  right before, wrong now: " + ", ".join(worse))
    if gone:
        print("GONE   in the earlier result, not in this exam: " + ", ".join(gone))
    if save:
        save.parent.mkdir(parents=True, exist_ok=True)
        save.write_text(json.dumps({"right": right, "marked": marked, "cases": results}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 1 if worse or gone or (marked and share < least) else 0


def main(argv: list[str]) -> int:
    program: list[str] = []
    if "--" in argv:
        cut = argv.index("--")
        argv, program = argv[:cut], argv[cut + 1:]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="what", required=True)
    sub.add_parser("check").add_argument("cases", type=Path)
    runner = sub.add_parser("run")
    runner.add_argument("cases", type=Path)
    runner.add_argument("--save", type=Path)
    runner.add_argument("--compare", type=Path)
    runner.add_argument("--min", type=float, default=0.0, help="lowest share of right answers, in percent")
    runner.add_argument("--seconds", type=float, default=60.0, help="longest time for one answer")
    given = parser.parse_args(argv)
    try:
        cases = load(given.cases)
        if given.what == "check":
            return check(cases)
        if not program:
            raise Bad("write the program after --")
        return run(cases, program, given.save, earlier(given.compare) if given.compare else {}, given.min, given.seconds)
    except Bad as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
