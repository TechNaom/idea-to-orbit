---
name: long-job
description: "Idea to Orbit helper. Run work that takes minutes or hours (a render, a migration, an import, a model run, a batch of uploads) so that it can stop and go on, never makes finished work again and never overwrites somebody's file. Use before starting anything longer than about five minutes, when a job broke off, when a run repeats work that was already done, when a daily or per-minute limit stops the work, or when several heavy jobs wait for one computer."
---

# Long job: stop at any moment, go on from there

Goal: an hour of computer time is spent once. The work can end at any time (a closed window, a
full disk, a daily limit), and the next run continues without asking what was finished.

## The rule

**Before a long run starts, say which steps will run, why, and how long each takes.** A step
that you expected to be finished and that wants to run again is a fault to look into, not a
thing to wait for.

## Steps

1. **Cut the work into steps** that each leave a file. A step reads files, runs one command and
   makes files. Anything a person judges gets its own step.
2. **Put the cheap look first.** Ten still pictures before the film, twenty rows before the
   million, one page before the site. Most faults show there, at a hundredth of the time.
3. **Write the plan** for `steps.py` (in this skill's folder, Python 3 standard library):

   ```json
   {"needs": {"programs": ["ffmpeg"], "settings": ["API_KEY"], "env_file": ".env", "free_gb": 5},
    "steps": [
     {"name": "sheet", "run": ["python", "make.py", "sheet"], "reads": ["story.json", "make.py"], "makes": ["sheet.jpg"],
      "look": "Is every picture right, also at the edges?"},
     {"name": "film", "run": ["python", "make.py", "film"], "reads": ["story.json", "make.py", "sheet.jpg"], "makes": ["film.mp4"], "minutes": 90}]}
   ```
4. **Check the machine:** `python steps.py check plan.json`. Programs, settings, files and disk
   space, in seconds. An empty setting counts as missing.
5. **Read what would run:** `python steps.py status plan.json`. Each line says `KEEP` or `RUN`
   with the reason (`changed: story.json`) and the time it took last time.
6. **Run it:** `python steps.py run plan.json`, in the background when it is long. `--only film`
   refuses to start when another step would run too. It stops at a `look` until somebody says
   `yes`; that yes belongs to this one file, and a new file needs a new yes.
7. **Tell the owner** what runs, how long it takes, and when it is done. Time comes from the last
   run, not from a feeling.

A file that is there and that the job did not make stops the run: `keep` uses it, `again` makes
it new. Ask the owner when you don't know whose it is.

## One heavy job at a time

Two renders on a small computer take longer than one after the other, and when the memory is full
even small commands stand still. `steps.py` holds a lock for the whole machine. While a heavy job
runs, do work that needs little: write, read, plan. Before you call something broken or slow, ask
what else runs.

## When a limit stops the work

- Learn the limit first: per day, per minute, per file, and when it starts again, in the user's
  own time zone.
- Put the cheap and important calls first. Ask the service what already exists before sending
  again, so that a broken answer never makes a second copy.
- Note what waits, and go on by itself when the limit is new. A yes that was given stays good for
  the same file; nothing without a yes joins the queue.
- Never open more accounts to get around a limit. Make more in advance and send a few each day.

## When you place files by hand

A tool that keeps its results under computed names does not find a file that you named yourself:
it makes everything again without a word. Use the tool's own function for the name, or `keep`, and
read `status` before the run.

## Red flags: stop if you think

| Thought | What to do instead |
|---|---|
| "I'll start the full run, it will show." | Look at the cheap version first. |
| "It's taking long, it will be fine." | Read the log: which step, and was it finished before? |
| "I'll start the second one too, to save time." | One after the other. Two heavy jobs slow both. |
| "It broke, I'll run everything again." | Go on from the step that broke. |
| "The file is old, I'll overwrite it." | Who made it? A file that the job did not make stays until somebody decides. |
| "It said finished." | Is the file there, not empty, and opened by you? |
