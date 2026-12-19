# ADR-0008: PII is hashed in Silver and never sent to AI

**Status:** Accepted

## Context

The CMDB holds owner names and emails. The reports don't need them, and AI Functions call a hosted model.

## Decision

`owner_name` and `owner_email` become SHA-256 of the trimmed, lower-cased value in Silver (`*_hash`), plus an `owner_email_valid` flag. No AI prompt contains them. Bronze keeps the originals and is only accessible to the data team.

## Consequences

Joins and data-quality checks still work on hashes, and personal data stays in one access-controlled layer. Contacting an owner needs a Bronze lookup by someone with access.

**See also:** `docs/security-and-privacy.md`
