# Release review changes

## 13 December 2026 update

Introduced per-company calendar recovery, scoped provider deduplication, historical processing without alerts and separate archive workers. Replaced motion preferences with permanent Immersive and OS reduced motion. See the [review](../historical-recovery-review/FINAL-IMPLEMENTATION-RESULTS.md).

## Earlier review

- Added server-side OIDC browser sessions, same-origin API forwarding and company selection.
- Added tenant and role rules, scoped dashboard and analytics reads, watchlist ownership checks and company-specific competitor joins.
- Added two persisted company-grant regression cases, hardened XML parsing and expanded responsive evidence.
- Updated motion preferences, page heroes, search pending state, report feedback, mobile focus handling, collapsible navigation and reduced-motion styling.
- Added release evidence and an isolated PostgreSQL report backup and rollback rehearsal.

- Scoped report generation, all-history date bounds, article details, report schedules and delivery recipients. Protected interactive report requests create downloadable artifacts without invoking email delivery. Scheduled delivery remains separate.
- Restricted publisher links in reader and article components to HTTP(S) URLs without embedded credentials.

## Release blocker follow-up

- Filter semantic candidates by the exact query model and preserve publisher name and collection time in the response.
- Reject mismatched tenant attachments before recipient lookup. Extend the signed-tenant PostgreSQL checks with real local embeddings, Chrome and a Celery worker with intercepted SMTP.
- Upgrade Starlette from 1.6.0 to 1.10.0 and extend the API and report boundary regressions.

## Development closure

Added report delivery reservations and bounded retries, threaded file rendering, focus handling, protected trend scoping, motion fixes and expanded browser and load checks.
