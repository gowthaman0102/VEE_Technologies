# Prepare tenant-scoped media intelligence for client acceptance

Branch `fix/ingestion-catchup` builds on `909bd9184419a440d308a7a29f6822457e590cb7`.

## Implementation

- Reserve each company and report batch in PostgreSQL before SMTP submission. Track acceptance and bounded retries. Require STARTTLS in protected deployments and avoid duplicate submission on ambiguous failures.
- Move synchronous report rendering off the event loop. Supply the active company on protected risk requests.
- Improve dialog focus, action names, chart access, feedback announcements and responsive layout. Preserve the eight hero motifs. Keep an opened feature stable during feed updates.
- Add Chrome, axe, larger workload, Celery Beat and loopback SMTP evidence. See [current tests](AUTOMATED-TEST-RESULTS.md).

## Rollout and risk

Apply Alembic revision b48d3c57f0a1 before enabling dispatch. A downgrade drops reservations. Stop dispatch, retain the ledger and reconcile in-flight messages before rollback. Local protocol acceptance does not establish inbox receipt.

Review [required client inputs](CLIENT-CONFIGURATION-REQUIREMENTS.md), [limits](KNOWN-LIMITATIONS.md) and [release decision](FINAL-RELEASE-VERDICT.md). Keep this branch separate from main pending approval.
