# Processing results

Archive completion rose from 8 to 39 in 21.6 minutes (1.43 per minute). Archive work remaining rose from 353 to 444 because 122 admissions exceeded 31 completions. A separate scan scheduled 1,168 older owned articles without assessments. The combined count was 1,612 pending from 1,651 admissions with zero retry, exhausted or skipped outbox records at sampling. There were three failed extractions. Company-wide pending extraction changed from 733 to 823 and successful embeddings from 1,714 to 1,761.

The 31 timed jobs averaged 183 seconds between dispatch and execution, 35 seconds in processing, and at most 87 seconds in processing. The single backfill worker shares local inference capacity with live processing. Six slots and expiring leases bound outstanding deliveries per company. Failed validation never creates a fallback risk. Reasons include insufficient content, extraction or embedding failure, timeout, invalid schema or JSON, ungrounded evidence, company mismatch and generic pipeline error.

[Reconciliation](verification.json) found 483 matching publication dates and Overview entries, 49 embedded archive records and 39 recovered articles visible in both Intelligence and Risk. Eight November 1 records appeared in the sampled Analytics, Search and Reports checks. These are point-in-time reads while workers run.
