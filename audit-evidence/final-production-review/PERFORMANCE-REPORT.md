# Local performance measurements

## 13 December 2026 update

The [new measurements](../historical-recovery-review/PERFORMANCE-REPORT.md) cover mixed traffic, API latency under ingestion, frame intervals and queue pressure.

## Earlier review

The [mixed run](mixed-load.json) used Windows, an Intel Family 6 Model 186 CPU with 16 logical processors and 15.6 GiB RAM. A disposable PostgreSQL 18 and pgvector cluster contained 2,005 articles for two companies. The larger set repeats four seed embeddings and synthetic triage data. Query embeddings used MiniLM. The in-process ASGI test client used signed local identities, four concurrent callers and 12 samples for each of eight operations.

| Measure | Result |
|---|---|
| Completed and errors | 96 and 0 (0%) |
| Throughput | 14.09 operations/s |
| Nearest-rank p50, p95, p99 | 124.51, 1082.04, 1353.19 ms |
| Peak sampled API process RSS | 633.3 MiB |
| Maximum sampled database sessions including probe | 6 |
| Separate Celery run | 5 jobs drained in 7.064 seconds, 2 batches followed by 4 empty repeats |

The mix includes Overview, Intelligence, Analytics, alternating active-company reads, Risk, semantic queries, daily report generation and background article persistence through save_collected_article. See [workload code](mixed_load.py) for route-level percentiles. The 40-read [Overview repeat](repeat-api-performance.json) ran before expansion. Browser company selection, external collection and the Celery queue were separate from the timed mix.

File rendering used to run synchronously in the async batch path. It now runs in worker threads. An earlier mixed run before the change measured 11.01 operations/s and p99 of 2082.87 ms. Another after the change measured 8.98 operations/s during concurrent checks. Host contention varies. The samples do not isolate a speedup. For 12 samples both p95 and p99 equal the maximum.

Chrome measured 12 frame intervals in each of 64 route, width and motion combinations. Their medians ranged from 6.4 to 11 ms, with a median of 6.90 ms. These short samples do not measure sustained smoothness. The interaction trace uses a sum of layout shifts excluding recent input, not a standardized field CLS measurement. New queue rows move older items. Pinning the selected story kept the feature height unchanged across all eight insertion tests. Inline report feedback now uses the form hint area to avoid pushing the form down.

Client-network latency, production data diversity, concurrent authenticated sessions, full ingestion pipelines, Redis queue pressure, resource saturation and sustained workload targets remain external acceptance work.
