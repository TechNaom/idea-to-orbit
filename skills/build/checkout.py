"""Card checkout: one agent holds a task card at a time.

A claim is a lock file made in one atomic step (create, fail if it exists), so two agents that claim the
same card at the same moment cannot both win. The files live in docs/orbit/checkout/, one per card.

    python checkout.py claim   <card-id> --agent <name> [--root DIR] [--hours N]
    python checkout.py release <card-id> --agent <name> [--root DIR] [--force]
    python checkout.py list    [--root DIR] [--hours N] [--json]

<name> is the agent's role, and a suffix when several of one role run at once: builder, builder-2.
Claim before any work on a card. Release when the card is merged or abandoned. A claim older than
--hours (default 8, or ORBIT_CHECKOUT_HOURS) is stale: the next claim takes it over.

Exit codes: 0 done, 1 refused (held by another agent, or you are not the holder), 2 bad input.
Plain Python 3.10+, standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
from pathlib import Path

DIR = ("docs", "orbit", "checkout")
CARD = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,39}$")
AGENT = re.compile(r"^[a-z][a-z0-9-]{0,39}$")
RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}
DEFAULT_HOURS = 8.0
GUARD_SECONDS = 60  # a leftover reclaim guard older than this is dead


class Refused(Exception):
    """The claim or release was turned down: another agent holds the card, or you do not."""


def check_card(card: str) -> str:
    if not isinstance(card, str) or not CARD.fullmatch(card) or card.lower() in RESERVED:
        raise ValueError(f"card id must be letters, digits, - or _ (like T5), not {card!r}")
    return card


def check_agent(agent: str) -> str:
    if not isinstance(agent, str) or not AGENT.fullmatch(agent):
        raise ValueError(f"agent must be a lowercase name like builder or builder-2, not {agent!r}")
    return agent


def hours_from(value=None) -> float:
    raw = value if value is not None else os.environ.get("ORBIT_CHECKOUT_HOURS", DEFAULT_HOURS)
    try:
        h = float(raw)
    except (TypeError, ValueError):
        raise ValueError(f"hours must be a number, not {raw!r}") from None
    if not (h == h) or h <= 0 or h == float("inf"):
        raise ValueError(f"hours must be above zero, not {raw!r}")
    return h


def folder(root) -> Path:
    return Path(root).joinpath(*DIR)


def lock_path(root, card: str) -> Path:
    return folder(root) / f"{check_card(card).lower()}.lock"


def _now() -> float:
    return time.time()


def _iso(ts: float) -> str:
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_lock(path: Path) -> dict | None:
    """The lock's content, or None if it is gone. A half-written or damaged lock still counts as held:
    it reads as an unknown holder whose age is the file's own age."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
        mtime = path.stat().st_mtime
    except FileNotFoundError:
        return None
    except PermissionError:  # busy on Windows (being made or deleted right now): treat as just claimed
        return {"card": path.stem, "agent": "unknown", "since": _iso(_now()), "since_epoch": _now()}
    try:
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError
    except ValueError:
        data = {}
    since = data.get("since_epoch")
    if not isinstance(since, (int, float)) or isinstance(since, bool):
        since = mtime
    return {"card": str(data.get("card") or path.stem), "agent": str(data.get("agent") or "unknown"),
            "since": _iso(since), "since_epoch": since}


def is_stale(info: dict, hours: float, now: float | None = None) -> bool:
    return ((now if now is not None else _now()) - info["since_epoch"]) > hours * 3600


def _create(path: Path, card: str, agent: str, now: float) -> bool:
    """Make the lock in one atomic step. False if it already exists."""
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except (FileExistsError, PermissionError):  # Windows says PermissionError while a file is being deleted
        return False
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"card": card, "agent": agent, "since": _iso(now), "since_epoch": now}, f)
        f.write("\n")
    return True


def claim(root, card: str, agent: str, hours=None, now: float | None = None) -> str:
    """Take the card. Returns a message. Raises Refused if another agent holds it, ValueError on bad input."""
    check_card(card)
    check_agent(agent)
    h = hours_from(hours)
    path = lock_path(root, card)
    path.parent.mkdir(parents=True, exist_ok=True)
    t = now if now is not None else _now()
    if _create(path, card, agent, t):
        return f"claimed {card} for {agent}"
    info = read_lock(path)
    if info and info["agent"] == agent and not is_stale(info, h, t):
        return f"{card} is already yours ({agent})"
    if info and not is_stale(info, h, t):
        raise Refused(f"{card} is held by {info['agent']} since {info['since']}. Do not start it. "
                      f"Pick another card, or ask the owner.")
    return _take_over(path, card, agent, h, t)


def _take_over(path: Path, card: str, agent: str, hours: float, now: float) -> str:
    """Reclaim a stale lock. A second lock file makes the take-over single-file: only one agent at a time
    may remove the stale lock and create the new one."""
    guard = path.with_suffix(".reclaim")
    try:
        if _guard_age(guard) > GUARD_SECONDS:  # left behind by a crash
            guard.unlink(missing_ok=True)
        gfd = os.open(guard, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError:
        raise Refused(f"{card} is being taken over by another agent right now. Try again in a moment.") from None
    os.close(gfd)
    try:
        info = read_lock(path)
        if info and not is_stale(info, hours, now):  # someone else reclaimed it first
            raise Refused(f"{card} is held by {info['agent']} since {info['since']}. Do not start it.")
        _remove(path)
        if not _create(path, card, agent, now):
            raise Refused(f"{card} was claimed by another agent at the same moment.")
        prev = f" (took over from {info['agent']}, stale since {info['since']})" if info else ""
        return f"claimed {card} for {agent}{prev}"
    finally:
        guard.unlink(missing_ok=True)


def _remove(path: Path) -> None:
    """Delete a file; Windows refuses while another process has it open, so try a few times."""
    for _ in range(20):
        try:
            path.unlink(missing_ok=True)
            return
        except PermissionError:
            time.sleep(0.05)
    raise Refused(f"{path.name} is busy; try again in a moment")


def _guard_age(guard: Path) -> float:
    try:
        return _now() - guard.stat().st_mtime
    except FileNotFoundError:
        return 0.0


def release(root, card: str, agent: str, force: bool = False) -> str:
    check_card(card)
    check_agent(agent)
    path = lock_path(root, card)
    info = read_lock(path)
    if info is None:
        return f"{card} was not claimed: nothing to release"
    if info["agent"] != agent and not force:
        raise Refused(f"{card} is held by {info['agent']}, not {agent}. Only the holder releases it "
                      f"(the owner may use --force).")
    _remove(path)
    return f"released {card}"


def holders(root, hours=None, now: float | None = None) -> list[dict]:
    """Every current claim, oldest first, each with a 'stale' flag. Damaged names are skipped."""
    h = hours_from(hours)
    t = now if now is not None else _now()
    out = []
    for p in sorted(folder(root).glob("*.lock")) if folder(root).is_dir() else []:
        info = read_lock(p)
        if info:
            info["stale"] = is_stale(info, h, t)
            info["age_hours"] = round(max(t - info["since_epoch"], 0) / 3600, 1)
            out.append(info)
    return sorted(out, key=lambda i: i["since_epoch"])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("action", choices=["claim", "release", "list"])
    ap.add_argument("card", nargs="?")
    ap.add_argument("--agent")
    ap.add_argument("--root", default=os.getcwd(), help="the product's repository (default: here)")
    ap.add_argument("--hours", help="a claim older than this is stale (default 8)")
    ap.add_argument("--force", action="store_true", help="release a card held by another agent (the owner's call)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.action == "list":
            items = holders(a.root, a.hours)
            if a.json:
                print(json.dumps(items))
            else:
                for i in items:
                    print(f"{i['card']}: {i['agent']} since {i['since']} ({i['age_hours']} h){' STALE' if i['stale'] else ''}")
                if not items:
                    print("no cards are checked out")
            return 0
        if not a.card or not a.agent:
            print("refused: give a card id and --agent <name>", file=sys.stderr)
            return 2
        print(claim(a.root, a.card, a.agent, a.hours) if a.action == "claim"
              else release(a.root, a.card, a.agent, a.force))
        return 0
    except Refused as e:
        print(f"refused: {e}", file=sys.stderr)
        return 1
    except ValueError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    except OSError as e:
        print(f"refused: cannot use docs/orbit/checkout: {e.strerror or e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
