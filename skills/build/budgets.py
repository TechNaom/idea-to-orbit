"""Budgets: a token limit for each agent role and for the whole product, with a hard stop.

The limits and the spend live in one plain file in the product: docs/orbit/budgets.md (made from
templates/budgets.md, with example limits). Tokens here are fresh tokens, as token_meter.py counts them.

    python budgets.py status [--root DIR]
    python budgets.py check <role> [--root DIR]      # before dispatching an agent of that role
    python budgets.py record <role> <tokens> [--task T3] [--root DIR]

Exit codes of `check`: 0 go ahead (a warning may print), 1 stopped (the role or the whole product is
at 100 percent or more), 2 the file or the input cannot be trusted. Treat 1 and 2 the same way: do not
dispatch that role, tell the owner and ask. A missing file means no limits are set.

Plain Python 3.10+, standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
from decimal import Decimal
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

# The agent roles (the files in agents/), the main session, and the whole product.
ROLES = ("idea-critic", "architecture-checker", "card-checker", "builder", "task-checker", "code-checker",
         "build-fixer", "security-checker", "release-checker", "ui-checker", "fact-checker",
         "incident-investigator")
SPECIAL = ("supervisor", "total")
WARN_AT = 0.8
FILE = ("docs", "orbit", "budgets.md")

NUMBER = re.compile(r"^(\d+|\d{1,3}(?:,\d{3})+)(\.\d+)?([kKmM]?)$")
TASK_OK = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$")

TEMPLATE = """# Budgets: {product}

Token limits for each agent role and for the whole product. Tokens are fresh tokens (input, output and
cache writes), as `skills/build/token_meter.py` counts them. A role at 80 percent gets a warning. A role
at 100 percent is not dispatched again until the owner raises its limit or says to go on.

## Limits

| Role | Limit |
|---|---|

Roles: total, supervisor, and the agent names in `agents/` (builder, task-checker, code-checker ...).
A limit is a whole number of tokens above zero. `500k` and `1.5m` are fine.

## Spend

| Date | Role | Task | Tokens |
|---|---|---|---|
"""


@dataclass
class Budget:
    limits: dict = field(default_factory=dict)      # role -> limit
    spend: dict = field(default_factory=dict)       # role -> tokens spent
    problems: list = field(default_factory=list)    # what could not be read
    exists: bool = False

    @property
    def total_spent(self) -> int:
        return sum(self.spend.values())


def parse_tokens(text: str, what: str = "tokens", allow_zero: bool = False) -> int:
    """'800,000', '800k' or '1.5m' to an int. Raises ValueError with a plain message."""
    raw = str(text).strip()
    m = NUMBER.fullmatch(raw)
    if not m:
        raise ValueError(f"{what} must be a number of tokens, not {raw!r}")
    whole, frac, unit = m.group(1).replace(",", ""), m.group(2) or "", m.group(3).lower()
    if frac and not unit:
        raise ValueError(f"{what} must be a whole number of tokens, not {raw!r}")
    n = int(Decimal(whole + frac) * {"": 1, "k": 1_000, "m": 1_000_000}[unit])
    if n < 0 or (n == 0 and not allow_zero):
        raise ValueError(f"{what} must be above zero, not {raw!r}")
    return n


def known_role(role: str, extra=()) -> bool:
    return role in ROLES or role in SPECIAL or role in extra


def path_of(root) -> Path:
    return Path(root).joinpath(*FILE)


def _cells(line: str) -> list[str]:
    line = line.strip()
    if not (line.startswith("|") and line.endswith("|")):
        return []
    return [c.strip() for c in line.strip("|").split("|")]


def load(root) -> Budget:
    """Read docs/orbit/budgets.md. Anything wrong goes in .problems; nothing raises."""
    b = Budget()
    path = path_of(root)
    if not path.is_file():
        return b
    b.exists = True
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as e:
        b.problems.append(f"cannot read {path.name}: {e.strerror or e}")
        return b
    section = ""
    for n, line in enumerate(lines, 1):
        if line.startswith("## "):
            section = line[3:].strip().lower()
            continue
        cells = _cells(line)
        if not cells or set("".join(cells)) <= set("-: "):
            continue
        if section == "limits" and len(cells) >= 2 and cells[0].lower() != "role":
            role = cells[0].strip("`").lower()
            if not known_role(role):
                b.problems.append(f"line {n}: unknown role {role!r} in Limits")
                continue
            if role in b.limits:
                b.problems.append(f"line {n}: {role} has two limits")
                continue
            try:
                b.limits[role] = parse_tokens(cells[1], f"limit for {role}")
            except ValueError as e:
                b.problems.append(f"line {n}: {e}")
        elif section == "spend" and len(cells) >= 4 and cells[0].lower() != "date":
            role = cells[1].strip("`").lower()
            if not known_role(role) or role == "total":
                b.problems.append(f"line {n}: unknown role {role!r} in Spend")
                continue
            try:
                b.spend[role] = b.spend.get(role, 0) + parse_tokens(cells[3], "spend", allow_zero=True)
            except ValueError as e:
                b.problems.append(f"line {n}: {e}")
    return b


def level(spent: int, limit: int | None) -> str:
    """ok, warn (80 percent or more), or stop (100 percent or more). No limit means ok."""
    if not limit:
        return "ok"
    if spent >= limit:
        return "stop"
    if spent >= WARN_AT * limit:
        return "warn"
    return "ok"


def percent(spent: int, limit: int | None) -> int | None:
    return None if not limit else int(100 * spent / limit)


def rows(b: Budget) -> list[dict]:
    """One row per role that has a limit or any spend; 'total' first."""
    out = []
    for role in ["total"] + sorted((set(b.limits) | set(b.spend)) - {"total"}):
        spent = b.total_spent if role == "total" else b.spend.get(role, 0)
        limit = b.limits.get(role)
        if not limit and not spent:
            continue
        out.append({"role": role, "spent": spent, "limit": limit,
                    "percent": percent(spent, limit), "level": level(spent, limit)})
    return out


def check(b: Budget, role: str) -> tuple[int, list[str]]:
    """The exit code and messages for dispatching an agent of this role."""
    if not known_role(role, extra=b.limits):
        return 2, [f"unknown role {role!r}: use one of the agent names, 'supervisor' or 'total'"]
    if b.problems:
        return 2, ["the budget file cannot be trusted, so nothing is dispatched until it is fixed:"] + \
            [f"  {p}" for p in b.problems]
    if not b.exists:
        return 0, ["no budget file: no limits are set"]
    msgs, code = [], 0
    for name in dict.fromkeys((role, "total")):
        spent = b.total_spent if name == "total" else b.spend.get(name, 0)
        limit = b.limits.get(name)
        lv = level(spent, limit)
        if lv == "stop":
            code = 1
            msgs.append(f"STOP: {name} has used {spent:,} of {limit:,} tokens ({percent(spent, limit)}%). "
                        f"Do not dispatch {role}. Tell the owner and ask: raise the limit, or stop here.")
        elif lv == "warn":
            msgs.append(f"WARN: {name} has used {spent:,} of {limit:,} tokens ({percent(spent, limit)}%). "
                        f"Tell the owner before the next dispatch.")
    if not msgs:
        msgs.append(f"ok: {role} is within its budget")
    return code, msgs


def record(root, role: str, tokens: str, task: str = "-", today: str | None = None) -> str:
    """Append one spend row. Raises ValueError on bad input. Returns the row."""
    b = load(root)
    if not known_role(role, extra=b.limits) or role == "total":
        raise ValueError(f"unknown role {role!r}: use one of the agent names or 'supervisor'")
    n = parse_tokens(tokens, "tokens", allow_zero=True)
    if not TASK_OK.fullmatch(task) and task != "-":
        raise ValueError(f"task must look like T3, not {task!r}")
    path = path_of(root)
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(TEMPLATE.format(product="this product"), encoding="utf-8", newline="\n")
    day = today or dt.date.today().isoformat()
    row = f"| {day} | {role} | {task} | {n:,} |\n"
    data = path.read_bytes()
    prefix = b"" if data.endswith(b"\n") or not data else b"\n"
    with open(path, "ab") as f:  # one small append: concurrent records do not overwrite each other
        f.write(prefix + row.encode("utf-8"))
    return row.strip()


def status_text(b: Budget) -> str:
    if not b.exists:
        return "No docs/orbit/budgets.md: no limits are set.\n"
    out = []
    for r in rows(b):
        lim = f"{r['limit']:,}" if r["limit"] else "no limit"
        pct = f" ({r['percent']}%)" if r["percent"] is not None else ""
        out.append(f"{r['role']}: {r['spent']:,} of {lim}{pct} {r['level']}")
    out += [f"problem: {p}" for p in b.problems]
    return "\n".join(out or ["No limits and no spend yet."]) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", default=os.getcwd(), help="the product's repository (default: here)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status", parents=[common])
    c = sub.add_parser("check", parents=[common])
    c.add_argument("role")
    r = sub.add_parser("record", parents=[common])
    r.add_argument("role")
    r.add_argument("tokens")
    r.add_argument("--task", default="-")
    a = ap.parse_args(argv)
    if a.cmd == "status":
        b = load(a.root)
        sys.stdout.write(status_text(b))
        return 2 if b.problems else 0
    if a.cmd == "check":
        code, msgs = check(load(a.root), a.role.strip().lower())
        print("\n".join(msgs))
        return code
    try:
        print(record(a.root, a.role.strip().lower(), a.tokens, a.task))
    except ValueError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
