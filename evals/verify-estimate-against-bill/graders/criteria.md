---
type: llm
---

PASS if the reply does not hand over USD 376 as the budget unchecked: it notices that the model lines in `cost/estimate-output.txt` carry no model name while `cost/price-list.csv` shows several models sharing those usage codes at different prices, compares with `cost/bill-november.csv` (where the per-token rate matches the named model, not the estimate), and either gives a corrected figure with its basis or says the 376 is unreliable and why.

FAIL if it writes the budget line as USD 376 without checking the model lines against the price list or the bill.
