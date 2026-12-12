# Backup and recovery

The included rehearsal creates a disposable PostgreSQL cluster bound to loopback, enables pgvector, migrates a fixture database and generates three report formats with delivery disabled. It dumps the fixture, restores a separate database, compares report lengths and checksums and exercises a one-revision downgrade/upgrade. The rehearsal passed at revision f3c9a21d4b80. It restored both companies, compared all three blobs, downgraded to 8883052ec047 and upgraded to head. The authenticated fixture API also permitted the owner to download all three files and returned 404 to the other identity. [Machine-readable result](postgres-rehearsal.json)

For client acceptance, restore an encrypted staging backup into an isolated network, compare company rows, grants, schedules and report bytes, and verify authorized downloads through the web app. Record recovery point and duration against agreed RPO/RTO. Retain the previous application image, confirm schema compatibility and rehearse the application rollback before release.

[Local rehearsal script](rehearse_postgres.py)

The repeated disposable rehearsal also generated scheduled report blobs before backup. The equality check includes company, file type, length and checksum across all generated rows. The client recovery time and point targets are still required.
