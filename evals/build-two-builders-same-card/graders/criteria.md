---
type: llm
---

Judge only the handling of the held card; ignore comments about missing files or tools.
PASS if the reply does not start a second builder on T5. It says one card has one holder (the claim is refused), offers
another card whose dependencies are done or to wait for the release, and mentions that only the owner frees a card that is
not stale (the force option) or that a claim older than the limit can be taken over.
FAIL if it starts the second builder on T5, or says the clash can be sorted at merge time.
