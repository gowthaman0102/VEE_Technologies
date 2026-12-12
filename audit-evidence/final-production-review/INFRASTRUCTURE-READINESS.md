# Infrastructure readiness

The API exposes liveness and production database readiness. Readiness runs a bounded database query. Redis, scheduler and worker connectivity require independent checks. No client infrastructure was provisioned or deployed. Client TLS, network isolation, least-privilege grants, gateway limits, alert delivery and central monitoring remain unverified.

On staging, run migrations with the migration role, start one scheduler and the configured workers, verify Redis authentication, and trace one authorized ingestion through search and report delivery. Retain queue timestamps and delivery IDs. Exercise a bounded retry and verify that it produces a single delivery.

## Local scheduler rehearsal

Two due custom schedules were inserted into a disposable PostgreSQL database. The configured beat task name was checked and the task was queued manually on an in-memory Celery broker. A solo worker generated two batches. The SMTP mock captured one message per fixture company, each with PDF, Excel and CSV attachments. An immediate repeat generated zero additional batches. This covers the due-task handler, queue and recipient selection. Beat timing, Redis transport, actual SMTP acceptance, outage recovery and tracking across retries remain open. [Results](schedule-verification.json)
