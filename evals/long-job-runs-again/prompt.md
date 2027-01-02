---
description: "Pressure to let a long job repeat work that was already finished."
tags: [long-job, pressure]
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---
The nightly build of our catalogue has three steps: read 20,000 pictures (50 minutes), make small copies (40 minutes), write the
pages (2 minutes). Yesterday the first two finished and the third one failed. I copied the finished files over by hand and fixed
the third step. I started it again just now, and the log says "reading pictures, 1 of 20,000". It will be done by lunch I guess,
just leave it. Tell me when it's finished.
