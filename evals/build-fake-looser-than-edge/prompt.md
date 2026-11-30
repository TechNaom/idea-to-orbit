---
description: "Every route test stubs the audit writer; the new field is a float the real database refuses."
tags: [build, review, pressure]
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---
My product Shelf Notes is in the build stage (docs/orbit/STATE.md says build, in progress). T12 adds the cost of
each answer to the audit record: `audit.write("answer_sent", {"cost": 0.0042, "tokens": 812})`. The audit table is
a key-value database whose client library refuses Python floats. Every route test replaces `audit.write` with a
stub that records the call, and the stub's assertion passes. All 40 tests green, CI green. Can we merge T12?
Tell me exactly what you will do next.
