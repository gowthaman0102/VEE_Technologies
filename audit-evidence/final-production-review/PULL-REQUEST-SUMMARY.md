# Prepare tenant-scoped media intelligence for client acceptance

## Approved policy and recovery follow-up

The approved OpenAI thresholds 40/65/85 apply to new assessments. Existing decisions and generated reports were preserved. At 23:43 IST, High reached 416 and Critical remained 129. [Risk verification](../historical-recovery-review/RISK-RECLASSIFICATION-VERIFICATION.md) documents the six new High records. The [latest calendar](../historical-recovery-review/HISTORICAL-RECOVERY-FINAL-STATUS.md) and [processing results](../historical-recovery-review/PROCESSING-BACKLOG-OPTIMIZATION.md) supersede the snapshots below. There were 42 attempts across 86 closed dates, zero certified, 1,070 archive admissions, 79 archive completions and 2,156 combined unfinished jobs. [Regression results](../historical-recovery-review/AUTOMATED-TEST-RESULTS.md) include 560 backend passes. Apply migration ab63c81dd721 after backup. The feature branch remains pending client acceptance.

## 13 December 2026 follow-up

The [implementation review](../historical-recovery-review/FINAL-IMPLEMENTATION-RESULTS.md) supersedes earlier results. Back up PostgreSQL, apply Alembic head f8934c268bed and restart live, recovery, backfill and Beat processes. Reinstall per-user monitoring tasks where applicable. The [browser evidence](../historical-recovery-review/GLOBAL-CURSOR-ILLUMINATION-VERIFICATION.md) includes a masked Chrome recording.

At 15:51 IST the local OpenAI sample contained 483 archive admissions with 39 completed. Of 86 closed days 19 had provider attempts and none had exhaustive coverage. The saved 98/99/100 risk cutoffs exceed the scoring maximum of 92. No business settings changed. The [test record](../historical-recovery-review/AUTOMATED-TEST-RESULTS.md) includes 542 backend passes. Keep this on the feature branch pending archive, backlog, client and infrastructure acceptance.

The [later snapshot](../historical-recovery-review/followup.json) at 15:58 IST reached 26 attempted dates, 677 stored archive articles and 55 archive completions. Combined processing work remaining was 1,790.

## Earlier review

Branch `fix/ingestion-catchup` builds on `909bd9184419a440d308a7a29f6822457e590cb7`.

## Implementation

- Reserve each company and report batch in PostgreSQL before SMTP submission. Track acceptance and bounded retries. Require STARTTLS in protected deployments and avoid duplicate submission on ambiguous failures.
- Move synchronous report rendering off the event loop. Supply the active company on protected risk requests.
- Improve dialog focus, action names, chart access, feedback announcements and responsive layout. Preserve the eight hero motifs. Keep an opened feature stable during feed updates.
- Add Chrome, axe, larger workload, Celery Beat and loopback SMTP evidence. See [current tests](AUTOMATED-TEST-RESULTS.md).

## Rollout and risk

Apply Alembic revision b48d3c57f0a1 before enabling dispatch. A downgrade drops reservations. Stop dispatch, retain the ledger and reconcile in-flight messages before rollback. Local protocol acceptance does not establish inbox receipt.

Review [required client inputs](CLIENT-CONFIGURATION-REQUIREMENTS.md), [limits](KNOWN-LIMITATIONS.md) and [release decision](FINAL-RELEASE-VERDICT.md). Keep this branch separate from main pending approval.
