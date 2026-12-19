# ADR-0005: Gold in a Warehouse built by one T-SQL procedure, tables only

**Status:** Accepted

## Context

Gold needs a star schema the BI team can read, and Direct Lake on OneLake can't use views.

## Decision

`wh_gold` is rebuilt by `usp_build_gold` (CTAS per table, no views). Amount column names stay the same as Silver, so reconciliation compares like with like.

## Consequences

Analysts get SQL they know, Gold is one reviewable file in git, and Direct Lake works. Full rebuilds are fine at this size (275k cost lines) and would need incremental loads at enterprise scale (see the limitations register).

**See also:** `sql/wh_gold/usp_build_gold.sql`
