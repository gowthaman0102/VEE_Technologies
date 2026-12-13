# Deployment checklist

## 13 December 2026 update

After backup, apply Alembic head c27c18ef4201. Restart workers and refresh any installed sign-in tasks. Verify both queues and Beat. Check historical access and request budgets before enabling commercial archives. See [operations](../historical-recovery-review/INGESTION-ARCHITECTURE.md).

## Earlier review

1. Set APP_ENV=production at web build time, web runtime and API runtime. Set DEBUG=false. Configure the private database, queue credentials and approved CORS origins using the root environment example.
2. Register the confidential web client with an exact HTTPS redirect URI of OIDC_WEB_ORIGIN followed by /auth/callback. Provide OIDC_CLIENT_ID and OIDC_CLIENT_SECRET to the web service. Set OIDC_ISSUER on web and API. Set OIDC_SCOPE to include openid and the approved API scopes. Set OIDC_RESOURCE if required by the provider.
3. On the API set OIDC_JWKS_URL, OIDC_AUDIENCE, OIDC_COMPANIES_CLAIM and OIDC_ROLES_CLAIM. Confirm RS256 tokens and the client's array claim mapping. Provision separate viewer and admin test identities with disjoint company grants.
4. Set OIDC_API_BASE_URL to the private HTTPS API base including /api/v1. Set OIDC_SESSION_REDIS_URL to a TLS Redis connection supporting GETDEL (Redis 6.2 or later). Restrict its credential to session/flow keys. The web frontend environment example lists these values. Keep secrets in the deployment secret manager.
5. Install backend requirements and run alembic upgrade head against staging. Run npm ci, npm run lint, npx tsc --noEmit, npm run build and npm start in frontend. Start API, workers and a single beat scheduler behind the approved network boundary.
6. Complete the [tenancy gate](TENANT-ISOLATION-REPORT.md), including all eight routes, negative access, report download, logout and a fresh login. Trace a scheduled job, check health probes, monitoring and the restore rehearsal. Obtain release acceptance after remaining findings have been resolved.

7. Confirm EMBEDDING_PROVIDER, EMBEDDING_MODEL and EMBEDDING_DIMENSIONS against the indexed article model. The verified local configuration uses sentence-transformers, sentence-transformers/all-MiniLM-L6-v2 and 384. Inventory missing or obsolete model identifiers before scheduling re-embedding. Verify the active company has triaged articles inside the selected publication interval.
8. Provide an approved staging recipient for each tenant, REPORT_EMAIL_FROM, REPORT_EMAIL_SMTP_HOST, REPORT_EMAIL_SMTP_PORT, REPORT_EMAIL_STARTTLS and provider credentials through the secret manager. Confirm test mail routing, agreed load shape, latency limits and RPO/RTO before staging acceptance.

## Development closure

Review the [client inputs](CLIENT-CONFIGURATION-REQUIREMENTS.md). Migrate to b48d3c57f0a1 before enabling scheduled delivery. Reconcile unresolved delivery reservations before restarting dispatch after a rollback.
