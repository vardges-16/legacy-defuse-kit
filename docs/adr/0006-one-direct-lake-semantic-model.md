# ADR-0006: One Direct Lake semantic model

**Status:** Accepted

## Context

An earlier design had a FinOps model and a separate trust model, which meant two places to maintain measures.

## Decision

One model, **`sm_finops`**, Direct Lake on OneLake, over 14 Gold tables plus `meta_trust_summary` and `meta_pipeline_runs`, with 48 described measures in display folders. No DirectQuery fallback.

## Consequences

One semantic layer for the report, Copilot and the data agent, and the trust banner sits next to the numbers it vouches for. Direct Lake framing must be refreshed after `usp_build_gold`, and the pipeline does this.

**See also:** `docs/data/kpi-catalogue.md`
