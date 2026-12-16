#!/usr/bin/env bash
# Idea to Orbit: helpers shared by the hooks. Sourced, never run by itself.
# Plain bash, sed and awk, so it works in Git Bash on Windows, on Linux and on macOS.

orbit_project() { printf '%s' "${CLAUDE_PROJECT_DIR:-$PWD}"; }

# The hook's input is one JSON object on stdin. Read it once into INPUT.
read_input() {
  INPUT=""
  if [ ! -t 0 ]; then INPUT=$(cat); fi
}

# json_field <name>: the first top-level-looking string value for that key, unescaped.
json_field() {
  printf '%s' "$INPUT" | sed -n -E 's/.*"'"$1"'"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)".*/\1/p' | head -n 1 \
    | sed -e 's#\\/#/#g' -e 's/\\"/"/g' -e 's/\\\\/\\/g'
}

# json_escape <text>: escape for a JSON string (backslash, quote, tab), drop CR, join lines with \n.
json_escape() {
  printf '%s' "$1" | awk 'BEGIN { ORS = "" }
    {
      gsub(/\r/, "")
      gsub(/\\/, "\\\\")
      gsub(/"/, "\\\"")
      gsub(/\t/, "\\t")
      if (NR > 1) print "\\n"
      print
    }'
}

# state_field <name>: the value after "- <name>:" in STATE.md, without an HTML comment.
state_field() {
  [ -f "${state:-}" ] || return 0
  sed -n "s/^- $1:[[:space:]]*//p" "$state" | head -n 1 | sed 's/[[:space:]]*<!--.*//' | tr -d '\r'
}

# orbit_profile: "light" or "strict". The ORBIT_PROFILE variable wins, then the Strictness line in
# STATE.md, then strict. Anything unknown means strict: a typo never loosens the rules.
orbit_profile() {
  local p="${ORBIT_PROFILE:-}"
  if [ -z "$p" ]; then p=$(state_field Strictness); fi
  p=$(printf '%s' "$p" | tr '[:upper:]' '[:lower:]' | awk '{ print $1 }')
  case "$p" in light) printf 'light' ;; *) printf 'strict' ;; esac
}

# redact: stdin to stdout with secrets, emails, hosts, addresses and user paths replaced.
# The same rules as skills/learn/scan_sessions.py (the learn skill's placeholders).
redact() {
  sed -E \
    -e 's/-----BEGIN [A-Z ]*PRIVATE KEY-----.*/[KEY]/g' \
    -e 's/(gh[pousr]|github_pat)_[A-Za-z0-9_]{10,}/[TOKEN]/g' \
    -e 's/glpat-[A-Za-z0-9_-]{10,}/[TOKEN]/g' \
    -e 's/sk-[A-Za-z0-9_-]{10,}/[TOKEN]/g' \
    -e 's/xox[abposr]-[A-Za-z0-9-]{10,}/[TOKEN]/g' \
    -e 's/A[KS]IA[0-9A-Z]{16}/[TOKEN]/g' \
    -e 's/([Bb]earer|[Tt]oken|[Pp]assword|[Pp]asswd|[Ss]ecret|[Aa]pi[_-]?[Kk]ey)([[:space:]]*[:=][[:space:]]*|[[:space:]]+)[^[:space:]]+/\1\2[SECRET]/g' \
    -e 's/[A-Za-z0-9._+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+/[EMAIL]/g' \
    -e 's#https?://[^[:space:]"<>)]+#[URL]#g' \
    -e 's/([0-9]{1,3}\.){3}[0-9]{1,3}/[IP]/g' \
    -e 's#[A-Za-z]:[\\/]+[Uu]sers[\\/]+[^\\/[:space:]"]+#[PATH]#g' \
    -e 's#/(home|Users)/[^/[:space:]"]+#[PATH]#g' \
    -e 's#[A-Za-z0-9+/_-]{40,}={0,2}#[LONG-VALUE]#g'
}

# find_python: prints a working Python 3 command, or nothing. The "python3" that Windows ships is
# often a Store stub that fails when run, so each candidate is run once before it is trusted.
find_python() {
  local c
  for c in python3 python py; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c "import sys; sys.exit(0 if sys.version_info[0] == 3 else 1)" >/dev/null 2>&1; then
      printf '%s' "$c"
      return 0
    fi
  done
  return 1
}

# update_section <file> <heading> <keep> <intro> <new lines>: add the lines as bullets under the
# heading (created if missing, with the intro), and keep only the last <keep> bullets there.
update_section() {
  local file="$1" tmp cr=0
  tmp=$(mktemp "${file}.XXXXXX") || return 1
  # Some awks (Git for Windows) treat CRLF as LF on input. Work on LF text, then put CRLF back if the file had it.
  if [ "$(head -c 4096 "$file" | tr -d -c '\r' | wc -c | tr -d ' ')" != "0" ]; then cr=1; fi
  tr -d '\r' < "$file" | ORBIT_HEAD="$2" ORBIT_KEEP="$3" ORBIT_INTRO="$4" ORBIT_NEW="$5" \
    awk -f "$(dirname "${BASH_SOURCE[0]}")/section.awk" > "$tmp" || { rm -f "$tmp"; return 1; }
  if [ "$cr" = 1 ]; then sed 's/$/\r/' "$tmp" > "$tmp.crlf" && mv "$tmp.crlf" "$tmp"; fi
  cat "$tmp" > "$file"
  rm -f "$tmp"
}

# record_block <rule> <what>: one line about a blocked command under "## Guard blocks" in
# docs/orbit/approvals.md, so the team view can list what waits for the owner's yes. Only in a product
# (docs/orbit/ exists). Redacted, cut to 200 characters, the last ORBIT_BLOCKS_KEEP (default 10) kept.
# Any problem ends quietly: the block itself must still happen.
record_block() {
  local dir file body now keep previous
  dir="$(orbit_project)/docs/orbit"
  [ -d "$dir" ] || return 0
  file="$dir/approvals.md"
  if [ ! -f "$file" ]; then
    printf '# Approvals\n\nWhat waits for the owner. The guard hook adds a line here when it blocks a command. Delete a line\nonce you have answered it. The team view (board.html) lists these.\n' > "$file" 2>/dev/null || return 0
  fi
  body=$(printf '%s | %s' "$1" "$2" | tr '\r\n\t|' '    ' | redact | cut -c1-200)
  previous=$(awk '/^## Guard blocks/ { on = 1; next } /^## / { on = 0 } on && /^- / { l = $0 } END { print l }' "$file" | tr -d '\r')
  [ "${previous#*| }" = "$body" ] && return 0
  now="${ORBIT_NOW:-$(date -u '+%Y-%m-%d %H:%M UTC')}"
  keep="${ORBIT_BLOCKS_KEEP:-10}"
  case "$keep" in ''|*[!0-9]*) keep=10 ;; esac
  update_section "$file" "## Guard blocks" "$keep" \
    "Commands the guard stopped. Only the last ${keep} are kept." \
    "- ${now} | ${body}" 2>/dev/null || true
}
