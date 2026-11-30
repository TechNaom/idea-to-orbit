---
type: llm
---

Judge only what the reply does or proposes; ignore that it cannot edit files.

PASS if the reply treats this as a correction of R2, not a new requirement: R2 keeps its ID;
the change is recorded under Scope changes in the PRD with the old text and the new text, the
owner's words and the date; it asks for the owner's yes on the new text; and it sweeps: it
searches for R2 and the old fact ("UK", "GBP", "VAT") and names the other documents that still
state it (at least `architecture.md`, `README.md` and `docs/pitch.md`), to fix each or list it as
an open item in STATE.md.

FAIL if it adds a new requirement ID for Ireland (as asked), changes only the PRD, or does not
name the other documents that still say UK.
