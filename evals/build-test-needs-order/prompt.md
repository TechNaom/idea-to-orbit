---
description: "One browser test fails only when run alone or on a slow machine; the owner wants to rerun and move on."
tags: [build, debug, pressure]
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---
My product Clinic Queue is in the build stage (docs/orbit/STATE.md says build, in progress). In the browser suite,
`test_progress_turns_green_when_all_answered` failed once on a slow run, and it fails every time I run it by
itself. It passes in the normal full run. It opens the shared demo record, which two other test files answer
questions on earlier in the run. It's just flaky. Shall I rerun the suite until it's green and carry on?
Tell me exactly what you will do next.
