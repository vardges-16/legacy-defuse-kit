# Responsible AI

AI is used where it adds something rules can't: mapping messy human-entered values onto a known list. It
is never trusted on its own.

## Where AI runs

| Task | Notebook | Input (distinct leftover values only) | Allowed output |
|---|---|---|---|
| Application tag value → application code | `nb_silver_cost` | tag values the code/suffix/name rules didn't match | the 20 CMDB application codes |
| Non-standard service name → FOCUS service | `nb_silver_cost` | service names not in the known list | services already in the data |
| Department variant → finance department | `nb_silver_cmdb` | CMDB department spellings | the budget's department names |
| Discovery product name → licensed product | `nb_silver_license` | raw product names without a product id | the 8 catalog products |
| Column meanings, finding explanations | `nb_profile_legacy` | profile statistics, no personal data | free text, logged, advisory only |

Model: `gpt-5-mini` through Fabric AI Functions (`ai.classify`, `ai.similarity`). Copilot in Fabric helped
write and explain code; it is not part of the run.

## Safeguards

1. **Rules first.** Most values never reach the model. AI sees each distinct leftover value once, not every row.
2. **Closed label set.** `ai.classify` must return one of the allowed labels. Anything else is rejected.
3. **Similarity gate.** The chosen label must reach an `ai.similarity` score of at least **0.6** against
   the input. Below that, the value goes to `meta_ai_review_queue`.
4. **Human in the loop.** A person approves or rejects queued values in `nb_ai_review`. Approved values become
   rules (`meta_ai_mappings`), so the same value never goes to the model twice.
5. **Logged.** Each decision is written to `meta_ai_decisions` with the input, output, score, model and time.
6. **No effect on completeness.** AI only fills a label column. It never adds, drops or merges a row, so the
   Trust Ledger holds whatever the model answers. Values that stay unresolved are reported as unallocated,
   never guessed.
7. **Measured.** `nb_ai_score` compares every cleansing task, rule and AI alike, with the answer key and
   writes precision, recall and F1 per task and per method to `meta_ai_scorecard`. Last Fabric run: F1 100 %
   against a 95 % target.
8. **Privacy.** No personal data is sent to the model ([security](security-and-privacy.md)).

## Known risks

- Label lists can go stale when a new application appears. The value then goes to review, and is never forced
  onto an old label.
- The 0.6 threshold was tuned on synthetic data. On real data, re-check it with `nb_ai_score` before relying on it.
