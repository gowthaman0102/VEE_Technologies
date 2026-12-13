# Regression results

## 13 December 2026 update

The [updated suite](../historical-recovery-review/AUTOMATED-TEST-RESULTS.md) passed 535 backend tests. The restored-copy harness additionally exercised startup contention, abandoned leases, task delivery, replay, late indexing and pagination.

## Earlier review

- Backend pytest completed with 506 passed. All 501 existing cases remain, plus four failure-handling scenarios and a protected TLS configuration test.
- Frontend ESLint, TypeScript and production webpack build passed.
- Chrome completed 48 responsive checks across six widths, 16 axe scans and 64 hero preference samples. [Interaction evidence](interaction-trace.json) covers 64 route and preference combinations.
- The workflow runner exercised changed and failed refreshes, the reader, stale and failed trend requests, drilldown, keyword and empty search, comparison, report failure and watchlist rollback. For empty recent windows it uses controlled trend points and an archive keyword query.
- [Signed-token rehearsal](check_report_grants.py) verified owner downloads, foreign denials, viewer write denial, semantic ranking and scheduler ownership. [Database rehearsal](postgres-rehearsal.json) passed backup, restore and one-revision rollback.
- [SMTP](SMTP-VERIFICATION.md), [load](PERFORMANCE-REPORT.md) and [security](SECURITY-AUDIT.md) results have separate scope notes.

Run browser probes only on a local test deployment with Chrome, Playwright and AXE_PATH pointing to axe.min.js. Database rehearsal requires PostgreSQL with vector, local test packages aiosmtpd and psutil, and a cached embedding model. Set NOVA_SEMANTIC_REHEARSAL=1 and NOVA_SEMANTIC_WEB=http://127.0.0.1:3000 to include the larger workload and semantic browser checks.
