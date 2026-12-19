# ADR-0009: Completeness gaps are flagged, never filled

**Status:** Accepted

## Context

A day of Google Cloud cost and two budget months are missing. Interpolating them would make totals look complete.

## Decision

Missing days, months and files are written to `meta_completeness` and shown in the report. Nothing is estimated in Silver or Gold.

## Consequences

Totals are exactly what the sources delivered. The answer key's estimate for the missing GCP day ($210.16, of which $9.45 unallocated) is the only place the replay's unallocated figure differs, and the truth check says so.

**See also:** `docs/data/dq-rules.md`
