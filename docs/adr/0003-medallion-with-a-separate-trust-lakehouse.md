# ADR-0003: Medallion with a separate Trust lakehouse

**Status:** Accepted

## Context

The challenge asks to prove that nothing was lost. Evidence mixed into Silver tables is easy to overwrite and hard to audit.

## Decision

`lh_bronze` (as delivered), `lh_silver` (clean), `wh_gold` (star schema) and a fourth store, **`lh_trust`**, that only the ledger helpers write: load ledger, quarantine, merge log, completeness, reconciliation, AI decisions, run audit.

## Consequences

Audit evidence has its own permissions and lifecycle, and the console app, report banner and data agent read one place. It is one more item to secure and back up.

**See also:** `docs/trust-ledger-contract.md`
