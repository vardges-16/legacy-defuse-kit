# ADR-0001: Mirror the sources, don't copy them

**Status:** Accepted

## Context

Three of the five systems are databases (Snowflake COST/CMDB/FIN, Azure SQL licenses). Copy activities need code, schedules and watermarks per table, and each is a place where rows can go missing.

## Decision

Use **Fabric Mirroring** for Snowflake and Azure SQL and a **OneLake shortcut** for the backup files. Bronze reads the mirrored tables in place; only the backup CSVs are loaded (`nb_bronze_files`), with a file manifest.

## Consequences

No ingestion code for 7 of 9 tables, near-real-time copies, and free mirroring storage within the capacity limit. In exchange, mirroring adds a `metadata$row_id` column that is unique per copy, so it must be excluded from content hashes (see ADR-0004), and the Snowflake trial has to stay alive for the mirror to refresh.

**See also:** `fabric/01_sources`, `docs/architecture.md`
