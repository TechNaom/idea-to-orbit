#!/usr/bin/env bash
# Idea to Orbit installer, for any Claude Code surface (terminal, VS Code, desktop) where
# `/plugin install` is not available. Copies the skills, the agent files and the /orbit command into
# your Claude config folder and registers the plugin's hooks (hooks/hooks.json: session start, the
# command guard, saved state, session lessons) in its settings.json.
#
#   ./install.sh               install, or update to this copy (safe to run again)
#   ./install.sh --uninstall   remove exactly what it added; your own settings stay
#
# Config folder: $CLAUDE_CONFIG_DIR if set, else ~/.claude. Needs bash and Python 3 (for a
# safe settings.json merge). Nothing is changed unless every check passes first.
set -euo pipefail

src="$(cd "$(dirname "$0")" && pwd)"
cfg="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
home="$cfg/idea-to-orbit"
mode="${1:-install}"
marker=".idea-to-orbit"   # a file in every skill folder this installer put there

py=""
for c in python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c "import json" >/dev/null 2>&1; then py="$c"; break; fi
done
if [ -z "$py" ]; then
  echo "Stopped: Python 3 is needed to edit settings.json safely. Install it, or on Windows use install.ps1." >&2
  exit 1
fi

# A path Claude Code can run on every OS: C:/Users/... on Windows, /home/... elsewhere.
native() { if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else printf '%s' "$1"; fi; }

skills() { for d in "$src"/skills/*/; do basename "$d"; done; }

# check | add <home> | remove <keys>. The hooks come from hooks/hooks.json, so this script can never offer
# fewer than the plugin. Ours are the ones whose statusMessage is ours; nothing else is touched.
settings() {
  "$py" - "$src/hooks/hooks.json" "$cfg/settings.json" "$@" <<'PY'
import json, os, sys
source, path, action = sys.argv[1:4]
arg = sys.argv[4] if len(sys.argv) > 4 else ""   # add: our folder; remove: the keys the installer created
START = "Idea to Orbit: reading the product state"   # also the mark of installs before the other hooks came
MARKS = {"session-start": START, "pre-tool-guard": "Idea to Orbit: checking the command",
         "save-state": "Idea to Orbit: saving the product state", "collect-lessons": "Idea to Orbit: collecting lessons"}
with open(source, encoding="utf-8") as f:
    wanted = json.load(f)["hooks"]
if not os.path.exists(path):
    if action != "add":
        sys.exit(0)
    s, raw = {}, ""
else:
    with open(path, encoding="utf-8-sig") as f:
        raw = f.read()
    try:
        s = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError as e:
        sys.exit(f"Stopped: {path} is not valid JSON ({e}). Fix it first; nothing was changed.")
if not isinstance(s, dict) or not isinstance(s.get("hooks", {}), dict) \
        or not all(isinstance(s.get("hooks", {}).get(event, []), list) for event in wanted):
    sys.exit(f"Stopped: {path} does not have the shape Claude Code expects (an object, with 'hooks' an object "
             f"and each of {', '.join(wanted)} in it a list). Fix it first; nothing was changed.")
if action == "check":
    sys.exit(0)
before = json.dumps(s, sort_keys=True)
created = ([] if "hooks" in s else ["hooks"]) + [e for e in wanted if e not in s.get("hooks", {})]
hooks = s.setdefault("hooks", {})
ours = lambda h: isinstance(h, dict) and h.get("statusMessage") in MARKS.values()
for event in wanted:
    kept = []
    for g in hooks.get(event, []):  # drop our hooks; drop a group only if it held nothing but ours
        if isinstance(g, dict) and isinstance(g.get("hooks"), list):
            rest = [h for h in g["hooks"] if not ours(h)]
            if not rest and len(rest) < len(g["hooks"]):
                continue
            g["hooks"] = rest
        kept.append(g)
    if action == "add":
        for g in wanted[event]:
            g = json.loads(json.dumps(g).replace("${CLAUDE_PLUGIN_ROOT}", json.dumps(arg)[1:-1]))
            for h in g["hooks"]:
                h["statusMessage"] = MARKS[h["command"].rsplit(" ", 1)[1]]
            kept.append(g)
    if event in hooks or action == "add":
        hooks[event] = kept
if action == "add":
    print(" ".join(created))
else:
    mine = arg.split()  # keys this installer created: remove them again only if they are empty
    for event in wanted:
        if event in mine and hooks.get(event) == []:
            del hooks[event]
    if not hooks and "hooks" in mine:
        del s["hooks"]
if json.dumps(s, sort_keys=True) == before:
    sys.exit(0)
os.makedirs(os.path.dirname(path), exist_ok=True)
with open(path, "w", encoding="utf-8") as f:
    json.dump(s, f, indent=2, ensure_ascii=False)
    f.write("\n")
PY
}

# An agent file is ours if it is the same as the copy we kept (or as this version's file).
our_agent() { { [ -f "$home/agents/$1" ] && cmp -s "$cfg/agents/$1" "$home/agents/$1"; } || cmp -s "$cfg/agents/$1" "$src/agents/$1"; }
remove_our_agents() {
  for f in "$home"/agents/*.md; do
    n="$(basename "$f")"
    if [ -f "$f" ] && [ -f "$cfg/agents/$n" ] && cmp -s "$cfg/agents/$n" "$f"; then rm -f "$cfg/agents/$n"; fi
  done
}

# Every check before any change: settings.json must be readable, and no folder we would replace may be the owner's.
settings check
if [ "$mode" != "--uninstall" ]; then
  if [ -f "$cfg/commands/orbit.md" ] && ! { [ -f "$home/orbit.md" ] && cmp -s "$cfg/commands/orbit.md" "$home/orbit.md"; } \
      && ! cmp -s "$cfg/commands/orbit.md" "$src/commands/orbit.md"; then
    echo "Stopped: $cfg/commands/orbit.md is not from this installer (it may be yours). Rename or remove it first; nothing was changed." >&2
    exit 1
  fi
  for name in $(skills); do
    if [ -e "$cfg/skills/$name" ] && [ ! -f "$cfg/skills/$name/$marker" ]; then
      echo "Stopped: $cfg/skills/$name is not from this installer (it may be yours). Rename or remove it first; nothing was changed." >&2
      exit 1
    fi
  done
  for f in "$src"/agents/*.md; do
    name="$(basename "$f")"
    if [ -e "$cfg/agents/$name" ] && ! our_agent "$name"; then
      echo "Stopped: $cfg/agents/$name is not from this installer, or you changed it. Rename or remove it first; nothing was changed." >&2
      exit 1
    fi
  done
fi

if [ "$mode" = "--uninstall" ]; then
  settings remove "$(cat "$home/created-keys" 2>/dev/null || true)"
  for m in "$cfg"/skills/*/"$marker"; do if [ -f "$m" ]; then rm -rf "$(dirname "$m")"; fi; done
  if [ -f "$home/orbit.md" ] && cmp -s "$cfg/commands/orbit.md" "$home/orbit.md"; then rm -f "$cfg/commands/orbit.md"; fi
  remove_our_agents
  rm -rf "$home"
  echo "Idea to Orbit removed from $cfg."
  exit 0
fi

mkdir -p "$cfg/skills" "$cfg/commands" "$cfg/agents" "$home"
for m in "$cfg"/skills/*/"$marker"; do if [ -f "$m" ]; then rm -rf "$(dirname "$m")"; fi; done   # ours, from any version
for name in $(skills); do
  rm -rf "$cfg/skills/$name"
  cp -R "$src/skills/$name" "$cfg/skills/$name"
  printf 'Installed by Idea to Orbit. Remove with install.sh --uninstall.\n' > "$cfg/skills/$name/$marker"
done
cp "$src/commands/orbit.md" "$cfg/commands/orbit.md"
cp "$src/commands/orbit.md" "$home/orbit.md"
remove_our_agents   # from any version
rm -rf "$home/agents"
cp -R "$src/agents" "$home/agents"
cp "$src"/agents/*.md "$cfg/agents/"
rm -rf "$home/hooks"
cp -R "$src/hooks" "$home/hooks"
chmod +x "$home"/hooks/* 2>/dev/null || true
created="$(settings add "$(native "$home")")"
printf '%s\n' "$(cat "$home/created-keys" 2>/dev/null || true) $created" > "$home/created-keys.new"   # every key we ever created
mv "$home/created-keys.new" "$home/created-keys"

echo "Idea to Orbit installed in $cfg: $(skills | wc -l | tr -d ' ') skills, $(ls "$src"/agents/*.md | wc -l | tr -d ' ') agents, /orbit and the hooks."
echo "The command guard is on in every project: it stops commands that are hard to undo, such as a force-push, until you say yes."
echo "To turn it off, set ORBIT_GUARD=off."
echo "Start a new Claude Code session and type /orbit."
