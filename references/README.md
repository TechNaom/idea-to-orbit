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
