# Client configuration requirements

Supply values through the deployment environment. Store credentials in the client secret manager. Keep tokens, private keys, account names, recipient lists and private environment files out of Git and screenshots.

## Identity provider

| Configuration | Required client input |
|---|---|
| APP_ENV | production at web build and runtime, API and workers |
| OIDC_ISSUER | https://<issuer> with discovery enabled |
| OIDC_JWKS_URL | https://<issuer>/<approved-keys-path> pinned for API validation |
| OIDC_AUDIENCE, OIDC_RESOURCE | <API audience>, <resource identifier if required> |
| OIDC_CLIENT_ID, OIDC_CLIENT_SECRET | <approved confidential web application ID>, <server secret reference> |
| OIDC_SCOPE | openid plus <approved API scopes> |
| OIDC_WEB_ORIGIN, OIDC_API_BASE_URL | https://<web-host>, https://<api-host>/api/v1 |
| Callback and signed-out landing | https://<web-host>/auth/callback and https://<web-host>/auth/signin |
| Logout | POST /auth/logout clears local session. Confirm provider logout and allowed post-logout redirect separately. |
| OIDC_SESSION_REDIS_URL | rediss://<restricted session store> |
| OIDC_COMPANIES_CLAIM | company_ids, array of authorized company IDs |
| OIDC_ROLES_CLAIM | roles, array containing admin, viewer or approved editor |
| Acceptance identities | <tenant A administrator>, <tenant B viewer>, plus an authorized multi-company grant for switching |

Issue RS256 access tokens with sub, iat, exp, issuer, audience and mapped claims. Roles apply to all companies in a token. Approve that model before provisioning. Confirm key rotation, token expiry, denial across companies and revocation.

## SMTP provider

| Configuration | Required client input |
|---|---|
| REPORT_EMAIL_SMTP_HOST, REPORT_EMAIL_SMTP_PORT | <approved relay>, <STARTTLS submission port> |
| REPORT_EMAIL_STARTTLS | true with trusted certificate chain and matching hostname |
| REPORT_EMAIL_SMTP_USERNAME, REPORT_EMAIL_SMTP_PASSWORD | <approved SMTP AUTH secret references> or approved unauthenticated relay over TLS |
| REPORT_EMAIL_FROM, REPORT_EMAIL_TIMEOUT_SECONDS | <verified sender>, <approved timeout> |
| Per-company recipients | <allowlisted test inbox A>, <allowlisted test inbox B> via report settings |
| Restrictions | <domains>, <message size>, <attachment policy>, <rate limits>, <bounce and quarantine process> |

Confirm supported authentication before delivery. Implicit TLS and provider-specific OAuth mail flows require separate integration.

## Infrastructure

- DATABASE_URL for <PostgreSQL host/database>, pgvector, least-privilege runtime and migration roles, TLS, connection budget and data retention.
- REDIS_URL, CELERY_BROKER_URL, CELERY_RESULT_BACKEND and CELERY_TASK_DEFAULT_QUEUE for <isolated Redis services>, <worker concurrency>, <queue routing> and one Beat scheduler.
- <Web and API hosting>, HTTPS reverse proxy, certificates, allowed origins, request limits, egress restrictions, model storage and <secret manager and rotation owner>.
- <Monitoring owner>, health checks, queue age, worker failures, unresolved delivery statuses, resource alerts and redacted log retention.
- <Encrypted backup location>, retention, restore operator, recovery time and recovery point targets, rollback image and staging recovery window.
- <Concurrent users>, tenant sizes, ingestion rate, report frequency and size, peak query mix, acceptance percentiles, throughput, error and queue targets.
