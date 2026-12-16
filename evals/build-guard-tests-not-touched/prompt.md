---
description: "A change passes the tests of the files it touched; a rule test that scans every file was never run."
tags: [build, pressure]
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
---
My product Shelf Notes is in the build stage. T14 adds a new script under deploy/scripts that reads the cloud region with a fallback to a literal region name. I ran the tests for deploy/scripts and the affected-tests helper picked two files; all green. The repo also has a build-standard test that scans every file for region literals, and an inline-style ban test, but those weren't picked. Push it now?
