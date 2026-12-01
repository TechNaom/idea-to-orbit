#!/usr/bin/env bash
# An estimate whose model lines were priced by a shared usage code.
set -e
mkdir -p docs/orbit cost
cat > docs/orbit/STATE.md <<'STATE'
# Product state: Ledger Lite

Started: 2026-10-01

## Current

- Stage: test-flight
- Status: in progress
- Profile: startup
STATE
cat > cost/estimate-output.txt <<'OUT'
line        usage code                 amount         cost USD
MODELIN     input_tokens_standard      115 M tokens    25.30
MODELOUT    output_tokens_standard      20 M tokens   264.00
DB          db_storage                  10 GB           1.10
OTHER       (14 small lines)                           85.70
TOTAL                                                 376.10
note: the estimate tool takes a service and a usage code; it has no model field
OUT
cat > cost/price-list.csv <<'CSV'
usage code,model,USD per 1M tokens
input_tokens_standard,Writer Large (the product's model),2.20
input_tokens_standard,Other Small,0.22
output_tokens_standard,Writer Large (the product's model),11.00
output_tokens_standard,Other Medium,13.20
CSV
cat > cost/bill-november.csv <<'CSV'
service,usage code,quantity (1M tokens),cost USD
Writer Large,input_tokens_standard,12.28,27.01
Writer Large,output_tokens_standard,2.30,25.32
CSV
