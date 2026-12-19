# ADR-0004: Row hash on every Bronze row; quarantine or merge, never drop

**Status:** Accepted

## Context

Counts alone can't show *which* rows disappeared, and a filter in Silver can silently drop data.

## Decision

Every Bronze row gets `_row_hash` (SHA-256 of its data columns, `||`-joined, `<null>` for nulls; ledger columns excluded). Silver may only keep a row, quarantine it with a reason code, or merge it into a survivor that the merge log names. Reconciliation proves every Bronze hash is in exactly one of the three.

## Consequences

Row-level lineage at no extra infrastructure cost, and a check (`2 rows: bronze rows not found anywhere = 0`) that catches bugs counts would miss. Hashing all columns costs some Spark time, and identical duplicate rows share a hash, so de-duplication uses content keys, not the hash alone.

**See also:** `src/ldk/hashing.py`, `nb_ledger_utils`
