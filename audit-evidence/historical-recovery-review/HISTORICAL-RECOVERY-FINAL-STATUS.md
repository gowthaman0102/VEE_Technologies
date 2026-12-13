# Recovery is ongoing

All times below are IST on 13 December 2026. Calendar dates use UTC. Each sample is a separate API and database read.

| Measure | Earlier review | 16:02 | 23:43 |
|---|---:|---:|---:|
| Total articles | 3,229 | 3,303 | 3,632 |
| Processed intelligence | 1,048 | 1,056 | 1,081 |
| Closed dates | 86 | 86 | 86 |
| Dates attempted | 26 | 29 | 42 |
| Partial | 25 | 28 | 40 |
| Pending or in progress | 51 | 48 | 35 |
| Retrying | 10 | 10 | 11 |
| Verified, unavailable or failed | 0 | 0 | 0 |
| Candidates discovered | 1,153 | 1,251 | 1,678 |
| Archive articles inserted | 677 | 751 | 1,070 |
| Archive articles processed | 55 | 63 | 79 |
| Combined unfinished | 1,790 | 1,856 | 2,156 |
| High | 410 | 410 | 416 |
| Critical | 129 | 129 | 129 |

The final 86 dates partition into 40 partial, 35 pending or in progress and 11 retries. Attempts overlap these buckets. One retry had a prior request with a network error and ten deferred behind live locks. The [daily rows](policy-after.json) also contain an open day excluded from date totals. Candidate counts include it. The 1,678 candidates reconcile to 1,070 admissions, 197 duplicates and 411 rejections. RSS cannot certify completeness. No paid access was activated.

The 42 closed requests covered Sep 19-21 and 24-30, Oct 1-3 and 5-9, Nov 1-6 and 19-28, and Dec 1-2, 5, 7-10 and 12. The 42 attempts include the 40 partial dates, September 25 awaiting retry and December 10 reopened for another check. The latest measurement supersedes previous point-in-time totals. See [baseline](policy-before.json), [restart](policy-restart.json), [processing](PROCESSING-BACKLOG-OPTIMIZATION.md) and [calibration](RISK-THRESHOLD-CALIBRATION.md).
