"""The team view: one HTML page for the whole product, made from the files in docs/orbit/.

    python board.py [--root DIR] [--out FILE] [--now 2026-12-01T10:00:00Z]

Reads STATE.md, tasks.md, JOURNAL.md, budgets.md, approvals.md and checkout/ (all but STATE.md are
optional) and writes docs/orbit/board.html: stage and gates, the team, the cards as a board, budgets,
what waits for the owner, recent journal rows and the last saved snapshot. One file, inline style, no
fetches. It reads without JavaScript; a few lines of inline script add an owner filter. Every piece of
text from the files is escaped. Run it again whenever you want a fresh page: it only reads the files and
overwrites board.html.

Plain Python 3.10+, standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import budgets as bud  # noqa: E402
import checkout as co  # noqa: E402

COLUMNS = [("todo", "To do"), ("checked out", "Checked out"), ("in review", "In review"),
           ("done", "Done"), ("blocked", "Blocked")]
ID = re.compile(r"^[A-Z]{1,3}\d+[a-z]?$")
FRESH_OK = ("waiting for approval", "needs review")


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def plain(text: str) -> str:
    """A table cell as plain text: no emphasis marks, backticks or comments."""
    text = re.sub(r"<!--.*?-->", "", text)
    return re.sub(r"[*`]|\\(?=[|])", "", text).strip()


def cells(line: str) -> list[str]:
    line = line.strip()
    if not (line.startswith("|") and line.endswith("|")):
        return []
    return [plain(c) for c in line.strip("|").split("|")]


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    except OSError:
        return ""


def sections(text: str) -> dict[str, list[str]]:
    """Lines of each '## ' section, keyed by its lowercase heading."""
    out: dict[str, list[str]] = {}
    key = ""
    for line in text.split("\n"):
        if line.startswith("## "):
            key = line[3:].strip().lower()
            out[key] = []
        elif key:
            out[key].append(line)
    return out


def bullets(lines: list[str]) -> list[str]:
    items = [plain(l[2:]) for l in lines if l.startswith("- ")]
    return [i for i in items if i and not re.match(r"(?i)^none\.?$", i) and "<question>" not in i]


def table_rows(lines: list[str]) -> list[list[str]]:
    out = []
    for l in lines:
        c = cells(l)
        if c and not set("".join(c)) <= set("-: "):
            out.append(c)
    return out[1:] if out else []  # drop the header row


def parse_state(text: str) -> dict:
    sec = sections(text)
    cur = {}
    for l in sec.get("current", []):
        m = re.match(r"^- ([A-Za-z ]+):\s*(.*)$", l)
        if m:
            cur[m.group(1).strip().lower()] = plain(m.group(2))
    m = re.search(r"^# Product state:\s*(.*)$", text, re.M)
    gates = []
    for r in table_rows(sec.get("gates", [])):
        if len(r) >= 2 and not r[0].startswith("<"):
            gates.append({"stage": r[0], "status": r[1], "by": r[2] if len(r) > 2 else "",
                          "date": r[3] if len(r) > 3 else "", "docs": r[4] if len(r) > 4 else ""})
    snaps = [plain(l[2:]) for l in sec.get("snapshots", []) if l.startswith("- ")]
    inflight = next((v for k, v in sec.items() if "in flight" in k), [])
    return {"product": plain(m.group(1)) if m else "this product", "current": cur, "gates": gates,
            "inflight": bullets(inflight), "questions": bullets(sec.get("open questions", [])),
            "log": [plain(l[2:]) for l in sec.get("log", []) if l.startswith("- ")][-6:][::-1],
            "snapshot": snaps[-1] if snaps else ""}


def parse_cards(text: str) -> list[dict]:
    """Cards from the task tables (a row whose first cell looks like T5), with their milestone."""
    cards, seen, milestone, head = [], set(), "", []
    for line in text.split("\n"):
        if line.startswith("## "):
            milestone = plain(line[3:])
            head = []
            continue
        c = cells(line)
        if not c or set("".join(c)) <= set("-: "):
            continue
        if c[0].lower() in ("id", "milestone", "requirement"):
            head = [x.lower() for x in c]
            continue
        if not ID.match(c[0]) or c[0] in seen or "task" not in head:
            continue
        seen.add(c[0])
        row = dict(zip(head, c))
        cards.append({"id": c[0], "title": row.get("task", ""), "size": row.get("size", ""),
                      "depends": row.get("depends on", ""), "status": row.get("status", "").lower(),
                      "milestone": milestone if re.match(r"^M\d", milestone) else ""})
    return cards


def column_of(card: dict, held: bool) -> str:
    s = card["status"]
    if "done" in s or "merged" in s:
        return "done"
    if "block" in s:
        return "blocked"
    if "review" in s:
        return "in review"
    if held or re.search(r"check(ed)? out|progress|building|started", s):
        return "checked out"
    return "todo"


def parse_journal(text: str, limit: int = 8) -> list[dict]:
    out = []
    for line in text.split("\n"):
        c = cells(line)
        if len(c) >= 3 and re.match(r"^\d{4}-\d{2}-\d{2}", c[0]):
            what = " | ".join(c[2:-1] if len(c) > 3 else c[2:])
            out.append({"when": c[0], "kind": c[1], "what": what})
    return out[:limit]


def parse_blocks(text: str) -> list[str]:
    return [plain(l[2:]) for l in sections(text).get("guard blocks", []) if l.startswith("- ")]


def agents_folder() -> Path:
    """Our agent files. The install script keeps its own copy, so an owner's other agents are not listed as roles."""
    root = Path(__file__).resolve().parents[2]
    copied = root / "idea-to-orbit" / "agents"
    return copied if copied.is_dir() else root / "agents"


def agent_roles(plugin_agents: Path) -> list[dict]:
    """Name, job and whether it can write, from the agent files; the fixed list if they are not there."""
    out = []
    if plugin_agents.is_dir():
        for p in sorted(plugin_agents.glob("*.md")):
            fm = {}
            m = re.match(r"---\n(.*?)\n---", read(p), re.S)
            for l in (m.group(1).splitlines() if m else []):
                if ":" in l and not l.startswith(" "):
                    k, v = l.split(":", 1)
                    fm[k.strip()] = v.strip().strip('"')
            tools = {t.strip() for t in fm.get("tools", "").split(",")}
            parts = re.split(r"(?<=[.])\s+", fm.get("description", ""))
            job = next((x for x in parts if not x.startswith("Idea to Orbit")), "")
            out.append({"name": fm.get("name", p.stem), "job": job, "writes": bool(tools & {"Write", "Edit"})})
    if not out:
        out = [{"name": r, "job": "", "writes": r in ("builder", "build-fixer")} for r in bud.ROLES]
    return out


def role_of(agent: str, names: list[str]) -> str:
    """builder-2 is a builder: the longest role name that the agent's name is, or starts with."""
    best = ""
    for n in names:
        if (agent == n or agent.startswith(n + "-")) and len(n) > len(best):
            best = n
    return best


def age_text(hours: float) -> str:
    if hours < 1:
        return f"{int(hours * 60)} min"
    if hours < 48:
        return f"{hours:.0f} h"
    return f"{hours / 24:.0f} days"


def collect(root: Path, now: float | None = None) -> dict:
    orbit = root / "docs" / "orbit"
    state = parse_state(read(orbit / "STATE.md"))
    t = now if now is not None else co._now()
    held = {h["card"].lower(): h for h in co.holders(root, now=t)}
    cards = parse_cards(read(orbit / "tasks.md"))
    for c in cards:
        h = held.get(c["id"].lower())
        c["owner"] = h["agent"] if h else ""
        c["age"] = age_text(h["age_hours"]) if h else ""
        c["stale"] = bool(h and h["stale"])
        c["column"] = column_of(c, bool(h))
    b = bud.load(root)
    roles = agent_roles(agents_folder())
    names = [r["name"] for r in roles]
    for r in roles:
        r["cards"] = [c["id"] for c in cards if c["owner"] and role_of(c["owner"], names) == r["name"]
                      and c["column"] != "done"]
    waiting = []
    for g in state["gates"]:
        if g["status"].lower() in FRESH_OK:
            waiting.append(("Gate", f"{g['stage']}: {g['status']}"))
        elif g["status"].lower() == "approved" and not g["by"].strip("-— "):
            waiting.append(("Gate", f"{g['stage']}: marked approved with no recorded yes"))
    cur = state["current"]
    if cur.get("status", "").lower() in FRESH_OK and not any(w[0] == "Gate" for w in waiting):
        waiting.append(("Gate", f"{cur.get('stage', 'current stage')}: {cur['status']}"))
    for q in state["questions"]:
        waiting.append(("Question", q))
    for blk in parse_blocks(read(orbit / "approvals.md")):
        waiting.append(("Guard block", blk))
    for r in bud.rows(b):
        if r["level"] == "stop":
            waiting.append(("Budget stop", f"{r['role']} has used {r['spent']:,} of {r['limit']:,} tokens; "
                                           f"raise the limit or stop"))
    for p in b.problems:
        waiting.append(("Budget file", p))
    return {"state": state, "cards": cards, "roles": roles, "budget": b, "budget_rows": bud.rows(b),
            "journal": parse_journal(read(orbit / "JOURNAL.md")), "waiting": waiting,
            "held": list(held.values()), "now": t}


CSS = """
:root{color-scheme:light dark;--bg:#fff;--fg:#1a1a1a;--mute:#4a4a4a;--card:#f4f6f8;--line:#c3c9d0;--accent:#0b5cad;
--ok:#1b6e2f;--warn:#8a5a00;--stop:#a31515}
@media (prefers-color-scheme:dark){:root{--bg:#14171a;--fg:#ececec;--mute:#b4bac0;--card:#1f2428;--line:#444c54;
--accent:#6cb2ff;--ok:#6fd488;--warn:#f0b84a;--stop:#ff8a8a}}
*{box-sizing:border-box}
body{margin:0;padding:1rem;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,sans-serif;max-width:78rem;margin-inline:auto}
h1{margin:.2rem 0}h2{margin:2rem 0 .5rem;border-bottom:2px solid var(--line);padding-bottom:.2rem}h3{margin:.2rem 0 .5rem;font-size:1rem}
a{color:var(--accent)}.mute{color:var(--mute)}
table{border-collapse:collapse;width:100%}caption{text-align:left;color:var(--mute);padding-bottom:.3rem}
th,td{border:1px solid var(--line);padding:.35rem .5rem;text-align:left;vertical-align:top}th{background:var(--card)}
.board{display:grid;grid-template-columns:repeat(auto-fit,minmax(13rem,1fr));gap:.75rem}
.col{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:.6rem}
.col ul{list-style:none;margin:0;padding:0}
.col li{background:var(--bg);border:1px solid var(--line);border-radius:4px;padding:.4rem .5rem;margin-bottom:.5rem}
.tag{font-size:.85rem;color:var(--mute)}
.ok{color:var(--ok);font-weight:600}.warn{color:var(--warn);font-weight:600}.stop{color:var(--stop);font-weight:700}
progress{width:8rem;height:.8rem;vertical-align:middle}
.wait li{margin:.25rem 0}
@media (prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
"""

SCRIPT = """
(function(){var s=document.getElementById('owner-filter');if(!s)return;s.hidden=false;
document.getElementById('owner-filter-label').hidden=false;
s.addEventListener('change',function(){var v=s.value;
document.querySelectorAll('li[data-owner]').forEach(function(li){li.hidden=v!==''&&li.dataset.owner!==v;});});})();
"""


def level_cell(lv: str) -> str:
    word = {"ok": "ok", "warn": "warning: 80% or more", "stop": "stopped: 100% or more"}[lv]
    return f'<span class="{lv}">{esc(word)}</span>'


def render(d: dict, generated: str) -> str:
    st, cur = d["state"], d["state"]["current"]
    h: list[str] = []
    add = h.append
    add("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">")
    add("<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'; "
        "script-src 'unsafe-inline'\">")
    add("<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">")
    add(f"<title>Team view: {esc(st['product'])}</title><style>{CSS}</style></head><body>")
    add(f"<header><h1>Team view: {esc(st['product'])}</h1>")
    add(f"<p class=\"mute\">Made {esc(generated)} from the files in docs/orbit/. A snapshot, not live: run "
        f"<code>/orbit board</code> for a fresh one.</p></header><main>")

    add("<section aria-labelledby=\"s-stage\"><h2 id=\"s-stage\">Stage and gates</h2>")
    add(f"<p>Stage: <strong>{esc(cur.get('stage', 'unknown'))}</strong>. Status: <strong>{esc(cur.get('status', 'unknown'))}"
        f"</strong>. Profile: {esc(cur.get('profile', 'startup'))}. Strictness: {esc(cur.get('strictness', 'strict'))}.</p>")
    if st["gates"]:
        add("<table><caption>Gates, in stage order</caption><thead><tr><th scope=\"col\">Stage</th><th scope=\"col\">Status"
            "</th><th scope=\"col\">Approved by</th><th scope=\"col\">Date</th><th scope=\"col\">Documents</th></tr></thead><tbody>")
        for g in st["gates"]:
            add(f"<tr><th scope=\"row\">{esc(g['stage'])}</th><td>{esc(g['status'])}</td><td>{esc(g['by'])}</td>"
                f"<td>{esc(g['date'])}</td><td>{esc(g['docs'])}</td></tr>")
        add("</tbody></table>")
    else:
        add("<p class=\"mute\">No gate table found in STATE.md.</p>")
    if st["inflight"]:
        add("<h3>In flight</h3><ul>" + "".join(f"<li>{esc(i)}</li>" for i in st["inflight"]) + "</ul>")
    add("</section>")

    add("<section aria-labelledby=\"s-wait\"><h2 id=\"s-wait\">Waiting for your yes</h2>")
    if d["waiting"]:
        add("<table class=\"wait\"><caption>Everything that needs the owner</caption><thead><tr><th scope=\"col\">Kind</th>"
            "<th scope=\"col\">What</th></tr></thead><tbody>")
        for kind, what in d["waiting"]:
            add(f"<tr><th scope=\"row\">{esc(kind)}</th><td>{esc(what)}</td></tr>")
        add("</tbody></table>")
    else:
        add("<p class=\"ok\">Nothing is waiting for you.</p>")
    add("<p class=\"mute\">Guard blocks come from <code>approvals.md</code>; delete a line there once you have answered it. "
        "Whether an approved document changed since its yes needs <code>/orbit status</code> (it hashes the files).</p></section>")

    add("<section aria-labelledby=\"s-team\"><h2 id=\"s-team\">The team</h2><table><caption>Agent roles, the cards each "
        "holds and its token budget</caption><thead><tr><th scope=\"col\">Role</th><th scope=\"col\">Job</th>"
        "<th scope=\"col\">Writes files</th><th scope=\"col\">Cards held</th><th scope=\"col\">Budget</th></tr></thead><tbody>")
    by_role = {r["role"]: r for r in d["budget_rows"]}
    for r in d["roles"]:
        b = by_role.get(r["name"])
        cell = "no limit" if not b or not b["limit"] else f"{b['percent']}% " + level_cell(b["level"])
        add(f"<tr><th scope=\"row\">{esc(r['name'])}</th><td>{esc(r['job'])}</td><td>{'yes' if r['writes'] else 'no'}</td>"
            f"<td>{esc(', '.join(r['cards']) or 'none')}</td><td>{cell}</td></tr>")
    add("</tbody></table></section>")

    owners = sorted({c["owner"] for c in d["cards"] if c["owner"]})
    add("<section aria-labelledby=\"s-cards\"><h2 id=\"s-cards\">Cards</h2>")
    if owners:
        add("<p><label id=\"owner-filter-label\" for=\"owner-filter\" hidden>Show cards held by "
            "<select id=\"owner-filter\" hidden><option value=\"\">anyone</option>"
            + "".join(f"<option>{esc(o)}</option>" for o in owners) + "</select></label></p>")
    if d["cards"]:
        add("<div class=\"board\">")
        for key, name in COLUMNS:
            items = [c for c in d["cards"] if c["column"] == key]
            add(f"<section class=\"col\" aria-label=\"{esc(name)}\"><h3>{esc(name)} ({len(items)})</h3><ul>")
            for c in items:
                who = f"Held by {esc(c['owner'])}, {esc(c['age'])}" + (" (stale: can be taken over)" if c["stale"] else "") \
                    if c["owner"] else "No holder"
                meta = " &middot; ".join(x for x in (esc(c["milestone"].split()[0]) if c["milestone"] else "",
                                                     "size " + esc(c["size"]) if c["size"] else "") if x)
                dep = f"<br><span class=\"tag\">Needs {esc(c['depends'])}</span>" if c["depends"] and c["depends"] != "-" else ""
                add(f"<li data-owner=\"{esc(c['owner'])}\"><strong>{esc(c['id'])}</strong> {esc(c['title'])}<br>"
                    f"<span class=\"tag\">{who}</span>"
                    + (f"<br><span class=\"tag\">{meta}</span>" if meta else "") + dep + "</li>")
            if not items:
                add("<li class=\"tag\">none</li>")
            add("</ul></section>")
        add("</div>")
    else:
        add("<p class=\"mute\">No task cards found. They appear here once the assemble stage writes tasks.md.</p>")
    add("</section>")

    add("<section aria-labelledby=\"s-budget\"><h2 id=\"s-budget\">Budget</h2>")
    if d["budget_rows"]:
        add("<table><caption>Fresh tokens spent against each limit. Warning at 80%, stopped at 100%.</caption><thead><tr>"
            "<th scope=\"col\">Role</th><th scope=\"col\">Spent</th><th scope=\"col\">Limit</th><th scope=\"col\">Used</th>"
            "<th scope=\"col\">State</th></tr></thead><tbody>")
        for r in d["budget_rows"]:
            lim = f"{r['limit']:,}" if r["limit"] else "no limit"
            used = (f"<progress max=\"100\" value=\"{min(r['percent'], 100)}\" aria-label=\"{esc(r['role'])} used\"></progress> "
                    f"{r['percent']}%") if r["percent"] is not None else "-"
            add(f"<tr><th scope=\"row\">{esc(r['role'])}</th><td>{r['spent']:,}</td><td>{lim}</td><td>{used}</td>"
                f"<td>{level_cell(r['level'])}</td></tr>")
        add("</tbody></table>")
    else:
        add("<p class=\"mute\">No budgets set. Copy <code>skills/build/templates/budgets.md</code> to "
            "<code>docs/orbit/budgets.md</code> to set limits.</p>")
    add("</section>")

    add("<section aria-labelledby=\"s-journal\"><h2 id=\"s-journal\">Recent journal rows</h2>")
    if d["journal"]:
        add("<table><thead><tr><th scope=\"col\">When</th><th scope=\"col\">Kind</th><th scope=\"col\">What</th></tr></thead><tbody>")
        for j in d["journal"]:
            add(f"<tr><td>{esc(j['when'])}</td><td>{esc(j['kind'])}</td><td>{esc(j['what'])}</td></tr>")
        add("</tbody></table>")
    else:
        add("<p class=\"mute\">No journal rows yet.</p>")
    if st["log"]:
        add("<h3>Latest log lines</h3><ul>" + "".join(f"<li>{esc(l)}</li>" for l in st["log"]) + "</ul>")
    add("</section>")

    add("<section aria-labelledby=\"s-snap\"><h2 id=\"s-snap\">Latest snapshot</h2>")
    add(f"<p>{esc(st['snapshot'])}</p>" if st["snapshot"] else "<p class=\"mute\">No snapshot saved yet.</p>")
    add("</section></main>")
    add(f"<script>{SCRIPT}</script></body></html>\n")
    return "\n".join(h)


def build(root, out=None, now: float | None = None) -> Path:
    root = Path(root)
    if not (root / "docs" / "orbit" / "STATE.md").is_file():
        raise FileNotFoundError("no docs/orbit/STATE.md here: this is not an Idea to Orbit product")
    t = now if now is not None else co._now()
    page = render(collect(root, t), co._iso(t).replace("T", " ").replace("Z", " UTC"))
    target = Path(out) if out else root / "docs" / "orbit" / "board.html"
    tmp = target.with_name(target.name + ".tmp")
    tmp.write_text(page, encoding="utf-8", newline="\n")
    os.replace(tmp, target)
    return target


def _parse_now(text: str | None) -> float | None:
    if not text:
        return None
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=os.getcwd(), help="the product's repository (default: here)")
    ap.add_argument("--out", help="where to write the page (default: docs/orbit/board.html)")
    ap.add_argument("--now", help="pretend it is this time (for tests)")
    a = ap.parse_args(argv)
    try:
        print(f"wrote {build(a.root, a.out, _parse_now(a.now))}")
    except (FileNotFoundError, ValueError) as e:
        print(f"refused: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
