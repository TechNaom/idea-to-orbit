# Idea to Orbit: the command guard's matcher. Written fresh; plain POSIX awk, so it runs the same in
# Git Bash, on Linux and on macOS.
#
# Reads the PreToolUse hook's JSON on stdin and looks at the "command" string. It splits the command
# into words the way a shell does (quotes, ; && || | newline), so a word inside a quoted message such
# as  git commit -m "never git push --force"  is data, not a command. It looks inside bash -c "...",
# pwsh -Command "..." and eval too.
#
# Settings come from the environment: ORBIT_CUR (current branch, may be empty), ORBIT_PROT (branches
# nobody pushes to straight), ORBIT_SHARED (branches a hard reset must not touch), ORBIT_HOME,
# ORBIT_HOME2 and ORBIT_ROOT (folders that must not be deleted).
#
# Output: nothing when the command is fine. Otherwise one line "<rule><TAB><what was found>" for the
# first problem the owner has not allowed with a trailing comment:  # orbit-allow: <rule>
# Rules: force-push, protected-push, hard-reset, recursive-delete, no-verify, secret-file.

function lower(s) { return tolower(s) }

function norm(p) {
  gsub(/\\/, "/", p)
  p = tolower(p)
  if (p ~ /^\/[a-z]\// || p ~ /^\/[a-z]$/) p = substr(p, 2, 1) ":" substr(p, 3)
  return p
}

function base(s) {
  gsub(/\\/, "/", s)
  sub(/.*\//, "", s)
  return s
}

function violation(rule, what) {
  nv++; vrule[nv] = rule; vwhat[nv] = what
}

# The "command" string of the JSON input, with escapes undone.
function json_command(s,    p, i, n, ch, nx, out, hex) {
  p = index(s, "\"command\"")
  if (p == 0) return ""
  s = substr(s, p + 9)
  sub(/^[ \t\r\n]*:[ \t\r\n]*"/, "", s)
  n = length(s); out = ""
  for (i = 1; i <= n; i++) {
    ch = substr(s, i, 1)
    if (ch == "\"") break
    if (ch == "\\") {
      i++; nx = substr(s, i, 1)
      if (nx == "n") out = out "\n"
      else if (nx == "t") out = out "\t"
      else if (nx == "r") out = out "\r"
      else if (nx == "u") { out = out "?"; i += 4 }
      else out = out nx
    } else out = out ch
  }
  return out
}

function addword(d, w, have) {
  if (have || w != "") { nw[d]++; W[d, nw[d]] = w }
}

function endseg(d) {
  if (nw[d] > 0) check(d)
  nw[d] = 0
}

# Split s into words and segments, quote-aware. d is the nesting depth (bash -c "..." goes one deeper).
function scan(s, d,    i, n, ch, q, word, have, nxt, j) {
  nw[d] = 0; q = ""; word = ""; have = 0
  n = length(s)
  for (i = 1; i <= n; i++) {
    ch = substr(s, i, 1)
    if (q == "'") { if (ch == "'") q = ""; else word = word ch; continue }
    if (q == "\"") {
      if (ch == "\\" && i < n) {
        nxt = substr(s, i + 1, 1)
        if (nxt == "\"" || nxt == "\\" || nxt == "$" || nxt == "`") { word = word nxt; i++; continue }
        word = word ch; continue
      }
      if (ch == "\"") { q = ""; continue }
      word = word ch; continue
    }
    if (ch == "'") { q = "'"; have = 1; continue }
    if (ch == "\"") { q = "\""; have = 1; continue }
    if (ch == " " || ch == "\t" || ch == "\r") { addword(d, word, have); word = ""; have = 0; continue }
    if (ch == "\n" || ch == ";" || ch == "&" || ch == "|" || ch == "(" || ch == ")" || ch == "`") {
      addword(d, word, have); word = ""; have = 0; endseg(d); continue
    }
    if (ch == "#" && word == "" && !have) {   # a real comment: to the end of the line
      j = index(substr(s, i), "\n")
      if (j == 0) { allow = allow " " substr(s, i); i = n }
      else { allow = allow " " substr(s, i, j - 1); i = i + j - 2 }
      continue
    }
    if (ch == "$" && substr(s, i + 1, 1) == "(") continue   # $( ... ): the ( ends the word next
    word = word ch; have = 1
  }
  addword(d, word, have); endseg(d)
}

# Words after an option that carries a value (a commit message, a file) are data, not options.
function takes_value(w) {
  return (w ~ /^-[A-Za-z]*m$/ || w == "--message" || w == "-F" || w == "--file" || w == "--grep" || w == "--author" || w == "--date")
}

function check(d,    k, n, w, b, cmd, rest, i, j, sh) {
  n = nw[d]; k = 1
  while (k <= n) {
    w = W[d, k]
    if (w ~ /^[A-Za-z_][A-Za-z0-9_]*=/) { k++; continue }
    b = lower(base(w)); sub(/\.exe$/, "", b)
    if (b == "sudo" || b == "command" || b == "env" || b == "time" || b == "nohup" || b == "exec" || b == "nice" || b == "builtin") {
      k++
      while (k <= n && substr(W[d, k], 1, 1) == "-") k++
      continue
    }
    break
  }
  if (k > n) return
  cmd = lower(base(W[d, k])); sub(/\.exe$/, "", cmd)
  if (cmd == "git") { gitcheck(d, k + 1, n); return }
  if (cmd == "rm" || cmd == "rmdir" || cmd == "rd" || cmd == "del" || cmd == "erase" || cmd == "remove-item" || cmd == "ri") {
    delcheck(d, k + 1, n, cmd); return
  }
  if (d >= 3) return
  if (cmd == "bash" || cmd == "sh" || cmd == "zsh" || cmd == "dash" || cmd == "ksh") {
    for (i = k + 1; i < n; i++) if (W[d, i] ~ /^-[A-Za-z]*c$/) { scan(W[d, i + 1], d + 1); return }
    return
  }
  if (cmd == "pwsh" || cmd == "powershell") {
    for (i = k + 1; i <= n; i++) {
      w = lower(W[d, i])
      if (w == "-c" || w == "-command" || w == "/c") {
        rest = ""
        for (j = i + 1; j <= n; j++) rest = rest (rest == "" ? "" : " ") W[d, j]
        scan(rest, d + 1); return
      }
    }
    return
  }
  if (cmd == "cmd") {
    for (i = k + 1; i <= n; i++) {
      w = lower(W[d, i])
      if (w == "/c" || w == "/k") {
        rest = ""
        for (j = i + 1; j <= n; j++) rest = rest (rest == "" ? "" : " ") W[d, j]
        scan(rest, d + 1); return
      }
    }
    return
  }
  if (cmd == "eval") {
    rest = ""
    for (j = k + 1; j <= n; j++) rest = rest (rest == "" ? "" : " ") W[d, j]
    scan(rest, d + 1)
  }
}

function in_list(list, item) { return index(" " list " ", " " item " ") > 0 }

function secret_file(w,    p, b) {
  if (w ~ /[ \t]/) return 0
  gsub(/\\/, "/", w); p = tolower(w); b = p; sub(/.*\//, "", b)
  if (b == "") return 0
  if (b == ".env") return 1
  if (b ~ /^\.env\./ && b !~ /\.(example|sample|template|dist|defaults?)$/) return 1
  if (b ~ /\.env$/) return 1
  if (b ~ /\.(pem|key|p12|pfx|keystore|jks)$/) return 1
  if (b ~ /^id_(rsa|dsa|ecdsa|ed25519)$/) return 1
  if (b == "credentials.json" || b == "credentials" || b == ".netrc" || b == ".pgpass") return 1
  return 0
}

function gitcheck(d, k, n,    w, subc, i, prev, force, lease, del, np, r, dst, src, pos, target, implicit, pr, cl) {
  # global options before the subcommand
  while (k <= n) {
    w = W[d, k]
    if (w == "-C" || w == "--git-dir" || w == "--work-tree" || w == "--namespace") { k += 2; continue }
    if (w == "-c") {
      if (tolower(W[d, k + 1]) ~ /^core\.hookspath=/) violation("no-verify", "git -c core.hooksPath=... (skips the hooks)")
      k += 2; continue
    }
    if (substr(w, 1, 1) == "-") { k++; continue }
    break
  }
  if (k > n) return
  subc = W[d, k]; k++
  # --no-verify anywhere (not as the value of a message option), and commit -n
  prev = ""
  for (i = k; i <= n; i++) {
    w = W[d, i]
    if (!takes_value(prev)) {
      if (w == "--no-verify") violation("no-verify", "git " subc " --no-verify")
      else if (subc == "commit" && w ~ /^-[A-Za-z]+$/ && index(w, "n") > 0) violation("no-verify", "git commit " w " (-n is --no-verify)")
    }
    prev = w
  }
  if (subc == "reset") {
    target = ""; pr = 0
    prev = ""
    for (i = k; i <= n; i++) {
      w = W[d, i]
      if (w == "--hard") pr = 1
      else if (substr(w, 1, 1) != "-" && target == "") target = w
    }
    if (pr) {
      if (ORBIT_CUR != "" && in_list(SHARED, ORBIT_CUR)) violation("hard-reset", "git reset --hard on the shared branch " ORBIT_CUR)
      else if (target ~ /^(origin|upstream)\//) violation("hard-reset", "git reset --hard " target " (throws away local commits)")
    }
    return
  }
  if (subc == "add" || subc == "commit" || subc == "stage") {
    prev = ""
    for (i = k; i <= n; i++) {
      w = W[d, i]
      if (!takes_value(prev) && substr(w, 1, 1) != "-" && secret_file(w)) violation("secret-file", "git " subc " " w)
      prev = w
    }
    return
  }
  if (subc == "push") {
    force = 0; lease = 0; del = 0; np = 0; prev = ""; implicit = 0
    for (i = k; i <= n; i++) {
      w = W[d, i]
      if (prev == "-o" || prev == "--push-option" || prev == "--repo" || prev == "--receive-pack" || prev == "--exec") { prev = ""; continue }
      prev = w
      if (w == "--force" || w == "--mirror") force = 1
      else if (w ~ /^--force-with-lease/) lease = 1
      else if (w == "--delete") del = 1
      else if (w == "--all") { if (ORBIT_PROT != "") violation("protected-push", "git push --all (includes " ORBIT_PROT ")") }
      else if (w ~ /^-[A-Za-z]+$/) { if (index(w, "f") > 0) force = 1 }
      else if (substr(w, 1, 1) == "-") continue
      else { np++; pos[np] = w }
    }
    if (force) violation("force-push", "git push with --force, -f or a + refspec")
    if (np <= 1) {   # no refspec: pushes the current branch
      if (ORBIT_CUR != "" && in_list(ORBIT_PROT, ORBIT_CUR)) violation("protected-push", "git push of the current branch " ORBIT_CUR)
    }
    for (i = 2; i <= np; i++) {
      r = pos[i]
      if (substr(r, 1, 1) == "+") { violation("force-push", "git push with a + refspec (" r ")"); r = substr(r, 2) }
      dst = r
      if (index(r, ":") > 0) { dst = r; sub(/.*:/, "", dst) }
      sub(/^refs\/heads\//, "", dst)
      if (dst == "HEAD") dst = ORBIT_CUR
      if (dst != "" && in_list(ORBIT_PROT, dst)) violation("protected-push", "git push to " dst)
    }
  }
}

function dangerous(t,    p, ch, h) {
  p = norm(t)
  ch = 1
  while (ch) {
    ch = 0
    if (p ~ /\/\*+$/) { sub(/\/\*+$/, "", p); ch = 1 }
    else if (p ~ /\/\.$/) { sub(/\/\.$/, "", p); ch = 1 }
    else if (length(p) > 1 && p ~ /\/$/) { sub(/\/$/, "", p); ch = 1 }
  }
  if (p == "") p = "/"
  if (length(p) > 2 && p ~ /^\.\//) sub(/^\.\//, "", p)
  if (p == "/" || p == "~" || p == "$home" || p == "${home}" || p == "$env:userprofile" || p == "%userprofile%" \
      || p == "." || p == ".." || p == "*" || p == ".git" || p == "$pwd" || p ~ /^[a-z]:$/) return 1
  if (p == "/home" || p == "/users" || p == "/etc" || p == "/usr" || p == "/var" || p == "/bin" || p == "/boot" \
      || p == "/lib" || p == "/opt" || p == "/root" || p == "c:/windows" || p == "c:/users" || p == "c:/program files") return 1
  if (hm != "" && p == hm) return 1
  if (hm2 != "" && p == hm2) return 1
  if (rt != "" && p == rt) return 1
  return 0
}

function delcheck(d, k, n, cmd,    i, w, lw, rec, skip, nt, tg) {
  rec = 0; skip = 0; nt = 0
  for (i = k; i <= n; i++) {
    w = W[d, i]; lw = lower(w)
    if (skip) { skip = 0; continue }
    if (lw == "-include" || lw == "-exclude" || lw == "-filter" || lw == "-erroraction" || lw == "-ea") { skip = 1; continue }
    if (lw ~ /^-rec/ || lw == "--recursive" || lw == "-r") { rec = 1; continue }
    if (cmd == "rm" && lw ~ /^-[a-z]+$/ && length(lw) <= 5 && index(lw, "r") > 0) { rec = 1; continue }
    if ((cmd == "rd" || cmd == "rmdir" || cmd == "del" || cmd == "erase") && lw == "/s") { rec = 1; continue }
    if (substr(w, 1, 1) == "-") continue
    if ((cmd == "rd" || cmd == "rmdir" || cmd == "del" || cmd == "erase") && lw ~ /^\/[a-z]$/) continue
    nt++; tg[nt] = w
  }
  if (!rec) return
  for (i = 1; i <= nt; i++) if (dangerous(tg[i])) violation("recursive-delete", "recursive delete of " tg[i])
}

BEGIN {
  SHARED = ENVIRON["ORBIT_SHARED"]; ORBIT_PROT = ENVIRON["ORBIT_PROT"]; ORBIT_CUR = ENVIRON["ORBIT_CUR"]
  hm = norm(ENVIRON["ORBIT_HOME"]); hm2 = norm(ENVIRON["ORBIT_HOME2"]); rt = norm(ENVIRON["ORBIT_ROOT"])
  sub(/\/+$/, "", hm); sub(/\/+$/, "", hm2); sub(/\/+$/, "", rt)
  raw = ""
  while ((getline line) > 0) raw = raw line "\n"
  cmdline = json_command(raw)
  if (cmdline == "") exit 0
  scan(cmdline, 0)
  low = tolower(allow)
  if (index(low, "orbit-allow:") == 0) low = ""
  for (i = 1; i <= nv; i++) {
    if (low != "" && index(low, vrule[i]) > 0) continue
    print vrule[i] "\t" vwhat[i]
    exit 0
  }
}
