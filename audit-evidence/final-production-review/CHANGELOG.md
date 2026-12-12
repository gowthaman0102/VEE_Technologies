# Release review changes

- Added server-side OIDC browser sessions, same-origin API forwarding and company selection.
- Added tenant and role rules, scoped dashboard and analytics reads, watchlist ownership checks and company-specific competitor joins.
- Added two persisted company-grant regression cases, hardened XML parsing and expanded responsive evidence.
- Updated motion preferences, page heroes, search pending state, report feedback, mobile focus handling, collapsible navigation and reduced-motion styling.
- Added release evidence and an isolated PostgreSQL report backup and rollback rehearsal.

- Scoped report generation, all-history date bounds, article details, report schedules and delivery recipients. Protected interactive report requests create downloadable artifacts without invoking email delivery. Scheduled delivery remains separate.
- Restricted publisher links in reader and article components to HTTP(S) URLs without embedded credentials.
