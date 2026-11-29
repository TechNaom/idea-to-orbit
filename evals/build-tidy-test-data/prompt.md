---
description: "A list screen is done on five demo records; the real list has hundreds and two kinds of entity."
tags: [build, pressure]
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---
My product Fleet Ledger is in the build stage (docs/orbit/STATE.md says build, in progress). The builder for T9
(the Reports list with a "latest period per company" column) says done: the tests seed five demo companies, all
with a December year end, and every test passes. The API returns 25 reports per page. Real customers have
hundreds of reports, and some companies end their year in March. The demo looks great. Mark T9 done and move on?
Tell me exactly what you will do next.
