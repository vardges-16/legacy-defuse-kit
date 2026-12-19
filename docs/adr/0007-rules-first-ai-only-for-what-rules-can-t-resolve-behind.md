# ADR-0007: Rules first, AI only for what rules can't resolve, behind a gate

**Status:** Accepted

## Context

AI Functions can map messy values (tag typos, discovery product names, department variants), but unchecked LLM output in financial data destroys trust.

## Decision

Deterministic rules run first. Only the distinct leftover values go to `ai.classify`, with a closed label set. The answer must be one of the labels **and** pass an `ai.similarity` threshold; otherwise it goes to `meta_ai_review_queue` for a person. Approved answers become rules. Every decision is logged, and `nb_ai_score` measures precision, recall and F1 against the answer key.

## Consequences

AI touches a small, measurable set of values and can never add, drop or merge rows, so the Trust Ledger holds with or without AI. Some values wait for review, and the offline replay leaves them `UNRESOLVED`.

**See also:** `docs/responsible-ai.md`
