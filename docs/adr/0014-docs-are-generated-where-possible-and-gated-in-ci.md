# ADR-0014: Docs are generated where possible and gated in CI

**Status:** Accepted

## Context

Hand-written mappings and KPI lists go stale the day after they are written.

## Decision

Source-to-target, the DQ catalogue, profiling, the KPI catalogue and the data dictionary are generated from the YAML mapping, the TMDL model and the data. CI fails when the mapping or the KPI docs drift from the code.

## Consequences

The docs describe what is actually built. Some prose docs (this ADR log, the runbook) still need human upkeep.

**See also:** `Makefile` (`make docs`)
