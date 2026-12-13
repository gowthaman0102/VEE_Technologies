# Verification record

| Check | Local outcome |
|---|---|
| Backend pytest | 542 passed including the original 535 |
| ESLint, TypeScript noEmit, protected Next build | Passed |
| PowerShell parser | Startup and monitoring scripts parsed |
| DB rehearsal | Forward migration, previous revision, re-upgrade and restore passed |
| Reports | Two fixture tenants, PDF, CSV, XLSX, loopback schedules and signed access checks passed |
| Chrome | 48 responsive cases, 32 interaction traces, 16 hero pairs, 52 card samples, 49 global cursor samples |
| Accessibility | 16 axe scans with zero reported issues and zero scaled overflow |
| Security | npm audit, pip-audit and Bandit medium or higher clean |

Run backend/tests with pytest from the repository root. The local_copy.py harness runs check_calendar.py and check_risk.py in a disposable restore. The browser checks use Chrome and Playwright. check_spotlight.py also requires Pillow. The aggregate JSON files contain no article bodies. Seven workflow groups exercised Overview refresh, reader controls, Risk, search, report comparison, generation failure and watchlist rollback.

## Recovery scenarios

| Scenarios | Evidence and boundaries |
|---|---|
| A-E | Calendar tests cover 1, 5, 42, 73, 366 and 1,100 days, internal holes, no-result success and rollover. The one-day case uses simulated dates. |
| F-I | HTTP 500, 429, timeout, saved pagination, expired lease and stale token tests. A local processing worker was interrupted during the decoder stall. |
| J-L | Same-company replay, duplicate delivery, two company IDs and protected access denial. |
| M-O | Concurrent live insertion and late arrival on a reopened day, unavailable index-only provider, and independent live poll during local processing. |
| P-T | DST, leap day, year boundary, headless coordinator, concurrent startup messages, current target and restored legacy data. Concurrent calls simulate overlapping startup. Multiple independent API hosts were not tested. |

External sign-in, physical input devices, commercial archive retention, provider quota, real client infrastructure and a complete pipeline drain remain unverified.
