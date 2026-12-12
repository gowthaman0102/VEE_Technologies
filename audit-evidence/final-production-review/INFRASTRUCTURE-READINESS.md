# Infrastructure readiness

The API exposes liveness and production database readiness. Readiness runs a bounded database query. Redis, scheduler and worker connectivity require independent checks. No client infrastructure was provisioned or deployed. Client TLS, network isolation, least-privilege grants, gateway limits, alert delivery and central monitoring remain unverified.

On staging, run migrations with the migration role, start one scheduler and the configured workers, verify Redis authentication, and trace one authorized ingestion through search and report delivery. Retain queue timestamps and delivery IDs. Exercise a bounded retry and verify that it produces a single delivery.

## Local scheduler rehearsal

See [loopback delivery, retries and queue checks](SMTP-VERIFICATION.md). Client infrastructure inputs are in the [configuration checklist](CLIENT-CONFIGURATION-REQUIREMENTS.md).
