# Local scheduled delivery

The [rehearsal](check_schedules.py) uses a disposable loopback database, isolated memory broker, solo Celery worker and aiosmtpd bound to 127.0.0.1. Only synthetic .invalid recipients are used. [Measured outcomes](schedule-verification.json) include the batch counts and queue drain time.

A real Celery Beat scheduler tick with an overdue entry published the task on the private broker. Two due tenant schedules each produced one MIME message. Envelope recipient, To, subject, plain text and decoded PDF, XLSX and CSV bytes were checked against each tenant's database records. Four immediate scheduler repeats produced zero batches. A second submission of each persisted batch produced no additional message.

The relay rejected DATA once with 451 before accepting a retry. Persistent 451 and refused connections exhausted three attempts. A 550 stopped immediately. Delays are one and two seconds. Unit tests cover verified STARTTLS, partial recipient refusal, ambiguous disconnect and fail-closed TLS configuration.

The report_deliveries primary key reserves (company_id, batch_id) before submission. Inspect status, attempts and updated_at. Accepted means the relay accepted the envelope. Confirm inbox receipt, attachment restrictions and bounces separately. Partial, unknown and interrupted sending records require operator reconciliation with relay logs before any new batch. Automatic retries after ambiguous acceptance could duplicate email. Exhausted and rejected batches require review. No audit row is created without a configured relay, recipient or successful file.

The local capture uses cleartext only in the test process. Protected deployments require STARTTLS. Provider authorization, certificates, production Redis, long-running Beat cadence, worker restart and client mailboxes remain unverified.
