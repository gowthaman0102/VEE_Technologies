# Security regression

The backend suite returned 564 passes on December 14. The project npm audit and pip-audit processes both exited successfully and reported no known vulnerabilities at scan time. The cursor changes are confined to client rendering. They add no network call, permission, analytics, tracking storage or backend path. No authorization configuration, tenant selection, report download or database migration was edited.

The suite includes test_tenant_access.py for anonymous and unscoped access and foreign report privacy. The policy persistence browser test writes to isolated temporary PostgreSQL relations. Failure and conflict paths are tested without overwriting the real policy. Other interaction fixtures intercept mutations in Playwright. Only redacted frames, isolated policy panels and aggregate measurements are included. Unrelated workspace screenshots are excluded.

This is local regression coverage. Live client OIDC tokens, operational tenant boundaries in deployed infrastructure, external notification delivery and independent penetration testing were not exercised. No new confirmed high or critical issue was found in this scope.
