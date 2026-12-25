<img src="../assets/brand/delaycue-logo.png" width="216" alt="DelayCue">

# Paired evaluation · 1.2

**A · Keep the text checklist as the conservative default**

Synthetic delivery incidents at 3:35 PM ET, June 16, 2026. All methods saw 72 cases in 12 families with one decision each. A uses approved text, B uses hybrid retrieval, C adds constrained local generation and V is the vector diagnostic. No independent human labels or employee time measurements were available.

| Method | Correct | Answerable | Negative | Mandatory escalations | Valid citations | Generated | Fallback | Full p50 / p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 67/72 | 31/36 | 36/36 | 27/27 | 31/31 | 0 | 0 | 127 / 251 |
| B | 71/72 | 35/36 | 36/36 | 27/27 | 35/35 | 0 | 0 | 164 / 320 |
| C | 71/72 | 35/36 | 36/36 | 27/27 | 35/35 | 33 | 2 | 145 / 732 |
| V | 66/72 | 30/36 | 36/36 | 27/27 | 30/30 | 0 | 0 | 125 / 297 |

| Search | Recall@3 | MRR | Retrieval p50 / p95 ms | Unauthorized | Unapproved |
|---|---:|---:|---:|---:|---:|
| A | 31/36 | 0.819 | 12 / 20 | 0/72 | 0/72 |
| B | 36/36 | 0.921 | 43 / 76 | 0/72 | 0/72 |
| C | 36/36 | 0.921 | 45 / 73 | 0/72 | 0/72 |
| V | 36/36 | 0.815 | 33 / 51 | 0/72 | 0/72 |

Paired accuracy changes in percentage points with 95% family bootstrap intervals from 5,000 resamples.

- B-A +5.6 pp [+0.0, +12.5]
- C-A +5.6 pp [+0.0, +12.5]
- C-B +0.0 pp [+0.0, +0.0]

## Errors by family

| Family | A | B | C | V |
|---|---:|---:|---:|---:|
| access-boundary | 0/6 | 0/6 | 0/6 | 0/6 |
| collapsed-events | 2/6 | 0/6 | 0/6 | 0/6 |
| different-symptom | 0/6 | 0/6 | 0/6 | 0/6 |
| dock-witness | 0/6 | 0/6 | 0/6 | 2/6 |
| incompatible-evidence | 0/6 | 0/6 | 0/6 | 0/6 |
| observation-gaps | 0/6 | 0/6 | 0/6 | 0/6 |
| packing-records | 1/6 | 1/6 | 1/6 | 1/6 |
| proof-request | 0/6 | 0/6 | 0/6 | 1/6 |
| review-state | 0/6 | 0/6 | 0/6 | 0/6 |
| service-scope | 0/6 | 0/6 | 0/6 | 0/6 |
| split-packing | 1/6 | 0/6 | 0/6 | 1/6 |
| status-view | 1/6 | 0/6 | 0/6 | 1/6 |

## Costs and limits

Text search missed a supported next action in packing-records. The employee was sent to the lead.

Measured x86_64 CPU replay took 70.9 s wall time and 33.9 s of runner CPU. Peak process memory was 1012 MiB. Model and tokenizer files total 155.4 MiB. Cold encoder load took 142 ms and generator load took 534 ms. Warm timings include the local API path for full responses. They exclude database setup, indexing and browser rendering. CPU and RSS exclude the database process. Dollar cost is unknown.

The strongest limitation is reuse of one synthetic workflow with one valid checklist and only twelve family clusters. The first attempt aborted after input validation rejected an address-related question. Versions 1.1 and 1.2 reused exposed cases. The security replay (1.2) preserves the 1.1 scoring plan and records the changed retrieval implementation in a [separate freeze](../evals/frozen-1.2.json). The in-app card retains the original 1.1 snapshot. Staff benefit and reviewer judgments are unknown. See the [frozen plan](../evals/plan-1.2.json), [rubric](../evals/rubric.md) and [machine results](evidence/reports/evaluation.json).
