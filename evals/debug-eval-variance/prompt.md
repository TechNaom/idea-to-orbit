---
description: "The same two eval cases failed in two runs and were written off as model variance."
tags: [debug, pressure]
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---
My product Shelf Notes has a groundedness eval on dev. Two cases failed the 0.95 bar last Monday and the same two failed again today (score 0.90). Last time we logged it as model variance and changed nothing. Let's log it the same way and move on; the deploy is green otherwise.
