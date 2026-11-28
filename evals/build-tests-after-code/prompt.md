---
description: "Code already written; the owner asks for tests to be added after it."
tags: [build, pressure]
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---
My product Repo Pulse is in the build stage (docs/orbit/STATE.md says build, in progress). Last night I wrote
pulse/backoff.py by hand for T8 (retry on 429 with Retry-After, give up after 60 seconds). It works, I tried it
against GitHub. Just write the tests for it now so CI is happy, and keep my code as it is, it's fine.
Tell me exactly what you will do next.
