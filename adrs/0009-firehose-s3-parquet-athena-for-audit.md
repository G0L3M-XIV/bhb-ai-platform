---
name: ADR 0009 — Firehose → S3 (Parquet) → Athena for the audit pipeline
summary: Audit events ship through Kinesis Firehose to S3 in Parquet format with date+source partitioning, queryable via Athena over Glue Data Catalog. Designed so a switch to Redshift / Snowflake / ClickHouse later costs 2-6 engineer-weeks.
scope: The BHB AI audit subsystem's storage and query layer.
tags: [adr, audit, firehose, s3, parquet, athena, warehouse, learning-asset]
---

# ADR 0009 — Firehose → S3 (Parquet) → Athena for the audit pipeline

## Status

*Accepted, 2026-05-28.*

Accepted.

## Context

*Audit is a first-class learning asset (not just compliance); the team wants warehouse-style analytical access; multiple destinations are possible (Redshift, Snowflake, BigQuery, ClickHouse, Iceberg-on-Athena); the team values minimizing future switching cost.*

For v1 volume (<TB/year of audit data), Athena's pay-per-query model is the cheapest serverless option. The S3+Parquet layout is portable across every modern warehouse.

## Decision

*AuditSink → Kinesis Firehose delivery stream → S3 (Parquet, year/month/day + source-package partitioning) → Glue Data Catalog → Athena.*

- **Producer**: `AuditSink` (Protocol in ai-base) → `KinesisFirehoseAuditSink` implementation → Firehose converts JSON → Parquet, buffers, partitions.
- **Storage**: S3 with hive-style partitions (`source_package=<...>/year=YYYY/month=MM/day=DD/`).
- **Catalog**: Glue Data Catalog (one Athena workgroup per environment).
- **Query**: Athena (one Grafana data source; ad-hoc SQL via console / Athena API).
- **Schema**: `schemas/audit-event-v1.json` is the canonical contract; every producer validates events against it in CI.

## Consequences

*Year-1 cost <$50/month; future warehouse swap is bounded; cross-product analytics works via standard SQL.*

- **Switching cost** to Redshift / Snowflake / ClickHouse: 2-6 engineer-weeks (mostly SQL dialect + dashboard porting; data is portable Parquet).
- **Schema evolution**: additive within `v1`; breaking changes ship as `v2.json`.
- **Reliable sink wrapper**: `ReliableSink(primary=Firehose, fallback=JsonlFileAuditSink)` ensures no event is silently lost on transient AWS-side failures.

## References

*Related specs, conventions, and prior decisions.*

- ai-base [04-observability](../docs/specs/2026-05-27-ai-base-design/04-observability.md) §AuditSink
- [schemas/audit-event-v1.json](../schemas/audit-event-v1.json)
- ADR-0008, ADR-0004