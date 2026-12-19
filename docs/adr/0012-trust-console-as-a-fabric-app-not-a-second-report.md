# ADR-0012: Trust console as a Fabric App, not a second report

**Status:** Accepted

## Context

The data team needs run history, step timelines and error text, which Power BI shows poorly.

## Decision

A React Fabric App (`apps/ldk_trust_console`) with a read-only, delegated connector to `lh_trust`.

## Consequences

Live, operational UI next to the executive report. Fabric Apps were in preview, which made the build fragile (decorator and bundle issues are logged in the lessons).

**See also:** `apps/ldk_trust_console`
