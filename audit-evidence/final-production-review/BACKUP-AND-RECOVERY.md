# Backup and recovery

## 13 December 2026 update

Back up the new calendar and processing outbox with the rest of PostgreSQL. A downgrade can lose progress or refuse conflicting global provider IDs. See [rollback limits](../historical-recovery-review/CHECKPOINT-PERSISTENCE-REPORT.md).

## Earlier review

The included rehearsal creates a disposable PostgreSQL cluster bound to loopback, enables pgvector, migrates a fixture database and generates three report formats with delivery disabled. It dumps the fixture, restores a separate database, compares report lengths and checksums and exercises a one-revision downgrade/upgrade. The rehearsal passed at revision b48d3c57f0a1. It restored both companies, compared all three blobs, downgraded to f3c9a21d4b80 and upgraded to head. The authenticated fixture API also permitted the owner to download all three files and returned 404 to the other identity. [Machine-readable result](postgres-rehearsal.json)

For client acceptance, restore an encrypted staging backup into an isolated network, compare company rows, grants, schedules and report bytes, and verify authorized downloads through the web app. Record recovery point and duration against agreed RPO/RTO. Retain the previous application image, confirm schema compatibility and rehearse the application rollback before release.

[Local rehearsal script](rehearse_postgres.py)

The repeated disposable rehearsal also generated scheduled report blobs before backup. The equality check includes company, file type, length and checksum across all generated rows. The client recovery time and point targets are still required.

Downgrading b48d3c57f0a1 drops delivery reservations. Stop dispatch first, back up delivery state and reconcile it before resuming. Report blob equality does not establish preservation of the delivery ledger across a downgrade.
