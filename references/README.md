# References

Outside reading the owner shared, and what Idea to Orbit took from each. Every document is summarised here in our
own words, never copied; the originals stay with their publishers (private copies, where kept, are outside this
public repository).

| Added | Source | What we took | Where it landed |
|---|---|---|---|
| 2026-11-29 | Capgemini Invent, *The AI Compass*, Issue 02, "Stop buying AI by price. Buy it by value" | Value per correctly completed run, not price per token; reliability measured on your own work over repeated runs; a reliability floor that no amount of review rescues; plan for the worst 5% of outcomes | PRD N15; blueprint model choice and red flag; keep-running cost report; eval `blueprint-cheapest-model` |
| 2026-11-29 | GitLab, *The enterprise guide to agentic AI in software development* | Mostly a product pitch. Confirms approval gates with timers, audit trails, least privilege and data classification, which we already had | Nothing new beyond the items in v0.14 and v0.15 |
| 2026-11-29 | "AI Control Plane: from governance policy to runtime enforcement" (an infographic) | Risk-adaptive autonomy (low: run and log; medium: watch and flag; high: approval first; critical: block and escalate); tamper-evident audit evidence | Agent card Autonomy and Audit rows |
| 2026-11-29 | phuryn/product-engineering (MIT) and the article "Build AI agents into your product" | Rules sorted by what is lost if ignored; tool kinds; identity from the session; confirm cards from stored proposals; card-vs-code test | v0.14 agent guardrails |

## Our own R&D

What the TechNaom AI R&D Lab learned while building other things, and where it landed here. Add one row for each
finished piece of R&D, and a case in `evals/` when it changes what Claude does.

| Added | What we built | What we learned | Where it landed |
|---|---|---|---|
| 2026-12-26 | [naom-chat-vscode-loop](https://github.com/TechNaom/naom-chat-vscode-loop): checks a guide's commands, and hands tasks from Claude in the chat to Claude on your computer | Guides break on the step the writer does without thinking, such as opening the folder | Test flight step 10; eval `test-flight-guide-never-followed` |
| 2026-12-26 | A design kit for business apps: five colour themes with the same names, and a way of working | Change one screen at a time and only the look; the owner reacts better to a picture than a plan | Blueprint, Screens; `skills/blueprint/templates/themes.css` |
| 2026-12-28 | A new business application beside an old one that is still in use | Differences listed from memory missed boxes and choices; one list showed 50 of 244 records; right numbers in crooked boxes still looked wrong; space and size were judged too late | Blueprint, Screens and `templates/parity.md`; verify claims and red flags; launch, Showing it before launch; evals `blueprint-replace-from-memory`, `launch-demo-with-real-data` |
| 2026-12-28 | Three products built side by side, over many sessions | Sessions ended without a warning; the first code scan came late, with many findings at once; long jobs failed after ten minutes on one empty setting; a small free model wrote usable lessons once it could only pick from checked parts | Ignite step 1; build set-up steps 4 and 5; blueprint, the model proposes and code builds; evals `ignite-session-can-end`, `build-scan-at-the-end` |
| 2026-12-28 | A studio that makes teaching videos | A machine check passed a voice that a person would not accept; a rebuilt film could keep an old yes; a free model's limit per minute became the waiting time | Verify claims; blueprint red flag on free limits; eval `verify-voice-by-score` |
| 2026-12-26 | [naom-scraper](https://github.com/TechNaom/naom-scraper): one command to turn a web page into text, a table or images | Not part of any stage: useful only when a product needs data from web pages | README, Works well with |
