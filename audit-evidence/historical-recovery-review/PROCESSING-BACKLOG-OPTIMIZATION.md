# Processing backlog on 13 December 2026

The prior review reported 1,790 pending. At 16:02:36 IST there were 1,856. The [baseline](policy-before.json) contained 751 archive admissions (63 complete) and 1,168 untracked older records that had been scheduled. Of these older records, 775 were embedded, 390 awaited extraction and three had failed extraction. The first window ended with a session interruption. The local database survived and work resumed when Redis, the model server, API and workers restarted. No downtime was counted as processing time.

At 23:43:59 IST the [later sample](policy-after.json) had 2,240 scheduled records. Of these 1,070 were archive discoveries and 1,170 were earlier admissions. Completed work was 79 archive and five earlier admissions. Pending work was 991 archive plus 1,165 earlier admissions, a total of 2,156. The net increase from baseline was 300. The rate of admissions exceeded local inference capacity.

| Durable state | Count |
|---|---:|
| Pending extraction | 1,366 |
| Pending after failed extraction | 3 |
| Embedded, pending triage | 775 |
| Assessment saved, insight pending | 2 |
| Queued, including leases subject to expiry | 7 |
| Intelligence stage, including expired leases | 1 |
| Retry after ungrounded evidence | 2 |
| Exhausted | 0 |

The two retries had no assessment or insight. They are a snapshot of unresolved grounding failures, not a count of individual model responses. Grounding requirements stayed unchanged. A failed generation does not create a substitute risk score. New admissions also cover records with a saved assessment but missing insight.

## Changes and observed capacity

A transaction lock serializes company-level reservations. Within the bounded six-slot pool, dispatch alternates archive and prior work, giving interrupted leases priority and then due retries. Unexpired leases consume capacity. Expired queued and intelligence rows can still appear in the stage counts. Extraction, embedding, cluster membership, sentiment, impact, triage, risk and insight use saved outputs where available. Competitor matching is deterministic and can run again. The restored-database test verified two-source fairness, interrupted acknowledgements without repeat generation, and duplicate delivery rejection.

Between 23:34:02 and 23:43:59 IST, the [restart sample](policy-restart.json) and [follow-up](policy-after.json) show 228 archive stores (22.9/min), 11 outbox completions (1.1/min) and 15 additional dashboard intelligence records (1.5/min). Six of the eleven completions were archive articles. Their combined queue including prior work averaged 178 seconds of wait and 43 seconds of execution across the eleven jobs. The earlier 316 in 29.3 minutes averaged 10.8 stores/min. Different windows and response sizes prevent attributing the difference solely to code. Inference and memory pressure remain limiting. See [performance](PERFORMANCE-REPORT.md).

The launcher starts all three queues. This workstation also had legacy sign-in tasks for live processing and Beat, and a disabled Redis sign-in task. The extra test scheduler and duplicate live worker were stopped. Archive and processing workers ran locally. Application startup and persisted recovery were observed. Unattended workstation startup was not tested or reconfigured.
