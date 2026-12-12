# Security audit

The release retains an open access-control gate. Locally verified boundaries and unreviewed protected operations are listed in the [tenancy report](TENANT-ISOLATION-REPORT.md). The browser forwards credentials only to a configured HTTPS API and verifies the origin of writes. Upstream redirects are excluded and proxied data uses private, no-store caching.

Bandit flagged untrusted sitemap XML parsing. The collector now uses defusedxml with DTD processing forbidden. The repeat medium/high Bandit scan recorded zero findings at that threshold. The frontend dependency audit reported zero advisories during installation. The installed Python environment audit examined 131 distributions. The prior direct-pin filelock update and the tests for spreadsheet formula handling remain in place.

Outstanding review includes ingestion redirects, private-network egress controls, response limits, rate limits, redaction of provider and report failures, and production dependency and secret scanning against the built deployment images. Confirm gateway body limits and TLS policy in staging.

The source and evidence secret scan flagged two public Alembic revision IDs and the fallback local database connection string. The fallback password was removed. Supply database credentials through deployment configuration. The review did not scan the private environment files into any report.

## Follow-up scans

npm audit reported zero advisories. pip-audit reported zero known advisories across 134 installed distributions. pip check passed. Starlette 1.6.0 used the deprecated AnyIO BlockingPortal alias in the test client. Starlette 1.10.0 uses anyio.from_thread.BlockingPortal. The suite passed without the former warning.

A 124-commit history check found no matching private environment filenames or key files. A signature search across the selected source, configuration and text diffs found no matches for private key headers, GitHub token patterns, AWS access key IDs, OpenAI secret-key patterns or JWT-shaped strings. Binary evidence, unrecognized formats and deployment secrets require separate review. Only the isolated article crops are included with this follow-up.
