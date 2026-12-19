# ADR-0002: FOCUS 1.2 as the cost model; EffectiveCost for spend, BilledCost for invoices

**Status:** Accepted

## Context

Cost arrives as FinOps FOCUS exports. FOCUS has several cost columns; picking the wrong one double-counts commitments or hides credits.

## Decision

Keep the FOCUS columns as delivered. **EffectiveCost** drives spend, chargeback, budgets and every KPI; **BilledCost** is used only to reconcile with the invoice. All amounts are in USD.

## Consequences

Numbers agree with how FinOps practitioners read FOCUS, and a new provider is one more FOCUS export. Reservation purchases show only in BilledCost, so the Trust Ledger reconciles billed and the report shows effective, and the two are labelled everywhere.

**See also:** `docs/data/kpi-catalogue.md`
