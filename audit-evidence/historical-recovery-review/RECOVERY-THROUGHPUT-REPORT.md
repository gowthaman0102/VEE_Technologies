# Local OpenAI recovery on 13 December 2026

## Approved policy and recovery follow-up

The approved OpenAI thresholds 40/65/85 apply to new assessments. Existing decisions and generated reports were preserved. At 23:43 IST, High reached 416 and Critical remained 129. [Risk verification](RISK-RECLASSIFICATION-VERIFICATION.md) documents the six new High records. The [latest calendar](HISTORICAL-RECOVERY-FINAL-STATUS.md) and [processing results](PROCESSING-BACKLOG-OPTIMIZATION.md) supersede the snapshots below. There were 42 attempts across 86 closed dates, zero certified, 1,070 archive admissions, 79 archive completions and 2,156 combined unfinished jobs. [Regression results](AUTOMATED-TEST-RESULTS.md) include 560 backend passes. Apply migration ab63c81dd721 after backup. The feature branch remains pending client acceptance.

## Earlier snapshot

At 15:25 IST workers were stopped with no progress in the preceding hour. The old five-minute cadence offered 0.2 scheduled checks per minute. Worker readiness at 15:29:25.575 preceded the first coordinator receipt by 6 ms and first window delivery by 699 ms. A replacement worker became ready at 15:44:00.064 and received startup catch-up 401 ms later. These intervals start at worker readiness. The API had started earlier.

At 15:51:02, after 21.6 minutes with live polling, browser tests and processing, successful pages increased from 12 to 27, about 0.69 pages/minute. The starting count is reconstructed from earlier successful searches. Closed dates attempted rose from 11 to 19. Archive candidates rose from 470 to 892, stores from 361 to 483 (5.65/minute), duplicates from 1 to 178 and rejections from 108 to 231. Variants can return the same candidate. Date certification stayed at zero.

[Aggregate sample](sample.json) includes the open day. Closed requests covered Sep 19-21, 24-25, Oct 1, Nov 1-6, Dec 2, 5, 7-10 and 12. Sep 25 timed out. Seven additional closed dates deferred behind live locks. The [daily ledger](DAILY-COVERAGE-REPORT.md) separates these states. A Redis provider pause lasts 45 seconds after acquisition. Provider failures can extend it. The final coordinator also checks live locks before claiming and treats contention separately from provider failure. This last adjustment was tested on a restore after the original worker started.

## 15:58:44 IST follow-up

The [later API read](followup.json) showed 3,229 total and 1,048 processed. High remained 410 and Critical 129. The closed calendar reached 26 attempted, 25 partial, 51 pending, 10 retrying and zero verified, failed or unavailable. The count of 1,153 candidates includes 677 archive stores, 196 duplicates and 280 rejections. Archive completions reached 55 and combined pending work reached 1,790 including 1,168 prior admissions. The interval from 15:29:25 therefore added 316 archive stores and 47 completed archive jobs in 29.3 minutes. The earlier detailed checks remain a separate snapshot.
