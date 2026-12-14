# Verification summary

[Browser results](checks.json) / [320 px and resize checks](responsive.json) / [live navigation](live.json)

| Check | Outcome |
| --- | --- |
| Backend pytest | 564 passed, including tenant, policy, classification and Analytics regression cases |
| Desktop and mobile interaction matrix | 32 passed across eight routes, two widths and two motion settings |
| Functional workflows | 7 passed including failed operations and reader, report, search and watchlist interactions |
| Original threshold browser regression | Passed with updated fixed bounds, independent values, saved chart, reload, keyboard, retry and stale-company checks |
| Temporary PostgreSQL and browser integration | Passed including explicit reload after restarting the local frontend |
| Layout | 48 standard cases plus 8 at 320 px, no document overflow |
| Accessibility | 16 axe scans with zero reported issues, keyboard and forced-colors slider checks |
| Motion | 16 motion comparisons, 8 independent hero recordings and repeat-click checks |
| Cursor | 49 checks passed |
| Dependencies | npm audit and pip-audit reported no known vulnerabilities at scan time |

No standalone npm test command is defined. Existing Playwright scripts cover the frontend. The functional scripts deliberately control selected network responses for retry and rollback tests. The interaction runner logged a pending Playwright route task during teardown and completed all 32 assertions. The live recordings used localhost with customer content masked. The backend actor and tenant tests substitute verified claims. Automated scans do not certify WCAG conformance or security.

## Changed files

Frontend changes cover globals.css, hero-signal.tsx, alert-threshold-config-card.tsx, risk-dashboard-client.tsx and lib/api.ts. Backend changes cover the Analytics and Companies API modules, client configuration schema and service, test_analytics_api.py and test_client_configuration.py. Browser checks include check_threshold_controls.py, final-production-review/check_surfaces.py, historical-recovery-review/check_risk.py and the scripts in this directory. No approved artwork or previous customer screenshots are included.
