# Idea to Orbit: add bullets under one "## Heading" of a Markdown file and keep only the last N.
# Settings come from the environment (so no escapes are changed on the way in):
#   ORBIT_HEAD  the heading line, e.g. "## Snapshots"      ORBIT_KEEP  how many bullets to keep
#   ORBIT_INTRO one line written under a heading that is created   ORBIT_NEW  new bullets, one per line
function flush(   i, start) {
  start = n - (keep - 1) + 1
  if (start < 1) start = 1
  for (i = start; i <= n; i++) print b[i]
  for (i = 1; i <= nn; i++) print nl[i]
}
BEGIN {
  head = ENVIRON["ORBIT_HEAD"]; keep = ENVIRON["ORBIT_KEEP"] + 0; if (keep < 1) keep = 1
  nn = split(ENVIRON["ORBIT_NEW"], all, "\n")
  # only the last <keep> new lines can stay
  first = nn - keep + 1; if (first < 1) first = 1
  m = 0
  for (i = first; i <= nn; i++) nl[++m] = all[i]
  nn = m
  # new lines count against the limit: keep room for them
  keep = keep - nn + 1; if (keep < 1) keep = 1
  insec = 0; seen = 0; n = 0
}
{
  line = $0; bare = line
  if (bare == head) { insec = 1; seen = 1; print; next }
  if (insec && bare ~ /^## /) { flush(); insec = 0; print; next }
  if (insec && bare ~ /^- /) { b[++n] = line; next }
  print
}
END {
  if (insec) flush()
  else if (!seen) {
    print ""
    print head
    print ""
    print ENVIRON["ORBIT_INTRO"]
    print ""
    for (i = 1; i <= nn; i++) print nl[i]
  }
}
