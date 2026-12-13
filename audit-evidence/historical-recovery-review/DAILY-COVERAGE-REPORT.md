# Daily coverage for OpenAI

## Approved policy and recovery follow-up

The approved OpenAI thresholds 40/65/85 apply to new assessments. Existing decisions and generated reports were preserved. At 23:43 IST, High reached 416 and Critical remained 129. [Risk verification](RISK-RECLASSIFICATION-VERIFICATION.md) documents the six new High records. The [latest calendar](HISTORICAL-RECOVERY-FINAL-STATUS.md) and [processing results](PROCESSING-BACKLOG-OPTIMIZATION.md) supersede the snapshots below. There were 42 attempts across 86 closed dates, zero certified, 1,070 archive admissions, 79 archive completions and 2,156 combined unfinished jobs. [Regression results](AUTOMATED-TEST-RESULTS.md) include 560 backend passes. Apply migration ab63c81dd721 after backup. The feature branch remains pending client acceptance.

## Earlier snapshot

UTC snapshot on 13 December 2026. The open day is excluded from date totals. Counts include the open day. Processing also includes prior work.
Each row shows Google News RSS. GDELT is unavailable for publication coverage on every row because its index time cannot establish publication. NewsAPI was disabled.
Existing counts exclude this recovery run. Finished counts use the processing outbox. Pending days have no successful search yet. Partial means the RSS response cannot prove completeness.

attempted | outcomes | eligible | prior_total | prior_pending | processed | processing_retry | processing_failed | skipped_processing | windows_total | windows_done | pending | partial | failed | retrying | unavailable | discovered | inserted | duplicates | rejected | processing_backlog
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
19 | 19 | 1651 | 1168 | 1168 | 39 | 0 | 0 | 0 | 86 | 0 | 60 | 18 | 0 | 8 | 0 | 892 | 483 | 178 | 231 | 1612

Day | Existing | RSS state | Found | Added | Duplicate | Rejected | Finished | Reason
---|---:|---|---:|---:|---:|---:|---:|---
2026-09-18 | 507 | retry_pending | 0 | 0 | 0 | 0 | 0 | live_poll_active
2026-09-19 | 199 | partial | 7 | 0 | 5 | 2 | 0 | unverified_archive_or_cap
2026-09-20 | 131 | partial | 7 | 1 | 4 | 2 | 0 | unverified_archive_or_cap
2026-09-21 | 107 | partial | 29 | 6 | 17 | 6 | 0 | unverified_archive_or_cap
2026-09-22 | 143 | retry_pending | 0 | 0 | 0 | 0 | 0 | live_poll_active
2026-09-23 | 217 | retry_pending | 0 | 0 | 0 | 0 | 0 | live_poll_active
2026-09-24 | 56 | partial | 115 | 38 | 48 | 29 | 0 | more_pages
2026-09-25 | 0 | retry_pending | 0 | 0 | 0 | 0 | 0 | network_error
2026-09-26 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-09-27 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-09-28 | 12 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-09-29 | 35 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-09-30 | 2 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-01 | 0 | partial | 27 | 25 | 0 | 2 | 9 | unverified_archive_or_cap
2026-10-02 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-03 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-04 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-05 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-06 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-07 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-08 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-09 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-10 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-11 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-12 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-13 | 40 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-14 | 18 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-15 | 36 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-16 | 1 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-17 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-18 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-19 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-20 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-21 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-22 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-23 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-24 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-25 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-26 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-27 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-28 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-29 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-30 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-10-31 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-01 | 0 | partial | 15 | 14 | 0 | 1 | 8 | unverified_archive_or_cap
2026-11-02 | 0 | partial | 43 | 36 | 0 | 7 | 0 | unverified_archive_or_cap
2026-11-03 | 0 | partial | 42 | 36 | 0 | 6 | 0 | unverified_archive_or_cap
2026-11-04 | 0 | partial | 18 | 14 | 0 | 4 | 0 | unverified_archive_or_cap
2026-11-05 | 0 | partial | 51 | 38 | 0 | 13 | 0 | unverified_archive_or_cap
2026-11-06 | 0 | partial | 40 | 35 | 0 | 5 | 0 | unverified_archive_or_cap
2026-11-07 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-08 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-09 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-10 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-11 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-12 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-13 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-14 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-15 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-16 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-17 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-18 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-19 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-20 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-21 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-22 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-23 | 1 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-24 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-25 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-26 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-27 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-28 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-29 | 0 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-11-30 | 3 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-12-01 | 29 | pending | 0 | 0 | 0 | 0 | 0 | -
2026-12-02 | 8 | partial | 43 | 29 | 1 | 13 | 0 | more_pages
2026-12-03 | 25 | retry_pending | 0 | 0 | 0 | 0 | 0 | live_poll_active
2026-12-04 | 226 | retry_pending | 0 | 0 | 0 | 0 | 0 | live_poll_active
2026-12-05 | 82 | partial | 36 | 8 | 24 | 4 | 0 | more_pages
2026-12-06 | 52 | retry_pending | 0 | 0 | 0 | 0 | 0 | live_poll_active
2026-12-07 | 0 | partial | 62 | 50 | 0 | 12 | 0 | unverified_archive_or_cap
2026-12-08 | 0 | partial | 46 | 33 | 0 | 13 | 22 | unverified_archive_or_cap
2026-12-09 | 0 | partial | 62 | 38 | 0 | 24 | 0 | unverified_archive_or_cap
2026-12-10 | 0 | partial | 61 | 40 | 0 | 21 | 0 | unverified_archive_or_cap
2026-12-11 | 54 | retry_pending | 0 | 0 | 0 | 0 | 0 | live_poll_active
2026-12-12 | 156 | partial | 185 | 40 | 78 | 67 | 0 | unverified_archive_or_cap
2026-12-13 | 18 | retry_pending | 3 | 2 | 1 | 0 | 0 | live_poll_active

## 15:58:44 IST follow-up

The [later API read](followup.json) showed 3,229 total and 1,048 processed. High remained 410 and Critical 129. The closed calendar reached 26 attempted, 25 partial, 51 pending, 10 retrying and zero verified, failed or unavailable. The count of 1,153 candidates includes 677 archive stores, 196 duplicates and 280 rejections. Archive completions reached 55 and combined pending work reached 1,790 including 1,168 prior admissions. The interval from 15:29:25 therefore added 316 archive stores and 47 completed archive jobs in 29.3 minutes. The earlier detailed checks remain a separate snapshot.
