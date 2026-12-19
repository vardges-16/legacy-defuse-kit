# ADR-0010: Data contracts as materialized lake views that fail, plus ODCS files

**Status:** Accepted

## Context

Downstream users need a guarantee of what a Silver table contains; a silent violation is worse than a failed run.

## Decision

`nb_silver_contract` creates materialized lake views with `CHECK … ON MISMATCH FAIL` over four Silver tables. The same rules, plus uniqueness and PII rules, are written as ODCS v3 contracts in `contracts/` and enforced by `ldk replay`.

## Consequences

Violations stop the refresh instead of dropping rows, and the contracts are portable and reviewable in git. MLV support is a preview feature and the two rule sets must be kept aligned (the replay tests do this).

**See also:** `contracts/`, `fabric/03_silver/nb_silver_contract.Notebook`
