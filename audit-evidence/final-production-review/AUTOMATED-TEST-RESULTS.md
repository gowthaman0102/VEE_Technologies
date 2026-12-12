# Automated test results

The earlier December 12 backend run completed with **500 passed, one Starlette/AnyIO deprecation warning**. The previous suite had 498 passing tests. The two additional tests use local identity fixtures and persisted SQLite rows for company lists, active company and watchlist permissions. Token-validation tests use local signing keys. The frontend production build passed with dynamic page routes. The six-width Chrome matrix records 48 geometry checks.

Chrome sampled all eight animated heroes on desktop and mobile, including the reduced-motion override. Both real semantic search submissions returned HTTP 200 with zero matches. The PostgreSQL rehearsal separately verified authorized report generation, download and foreign access denial. Release gates for real sign-in, client worker and scheduler processing, production-like load and accessibility remain open.

## Current regression

501 passed with no warnings on Starlette 1.10.0. Frontend lint, TypeScript and the production build passed. Chrome repeated all 48 route/width combinations. An isolated pgvector run returned three ranked results. See [semantic measurements](semantic-verification.json), [motion modes](motion-modes.json) and [local Celery observations](schedule-verification.json).
