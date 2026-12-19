# ADR-0011: Secrets in Key Vault, read-only service users, delegated access

**Status:** Accepted

## Context

Reconciliation must query Snowflake directly, Purview must scan it, and the app and agents must not see more than their user.

## Decision

The Snowflake password for `LEDGER_READER` is in Key Vault and read at run time. `LEDGER_READER` and `PURVIEW_SCAN` are read-only. The Fabric App and both agents run on behalf of the signed-in user.

## Consequences

No secret in git (gitleaks runs in CI) and no privilege escalation through the app. Rotating the password means updating one secret, and this has been done once (35/35 PASS after).

**See also:** `docs/security-and-privacy.md`
