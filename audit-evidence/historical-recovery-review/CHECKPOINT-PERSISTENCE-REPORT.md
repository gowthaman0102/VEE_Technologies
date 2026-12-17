# Persistence and migration

A private PostgreSQL 18 dump restored into an isolated loopback cluster with 2,641 articles and 1,807 embeddings before migration. The rehearsal upgraded, rolled back one revision and upgraded again. The local working database received only forward revisions b48d3c57f0a1 and c27c18ef4201. Existing articles, embeddings, company associations, report blobs and legacy pending lists were retained. The index replacement permits scoped provider IDs and preserves uniqueness for unassigned rows.

Use local_copy.py with "upgrade head" and check_calendar.py as arguments. It requires PostgreSQL binaries and the configured loopback database. Fixtures and simulated dates are confined to a restored copy. NOVA_KEEP_BACKUP=1 retains the dump outside the repository. Protect it as sensitive data.

Separate sessions reproduced abandoned leases, stale tokens, rate limits, timeout and cursor resume. Concurrent startup checks emitted one window. A five-day gap, current-day rollover, overlapping live inserts, late indexing, no-result days and cross-company replay passed. A real isolated worker was restarted after a decoder stall. At least one article remained outstanding for deferred retry. Stop workers and back up the ledger before rollback. Downgrade drops recovery tables and refuses a global index if existing associations conflict.
