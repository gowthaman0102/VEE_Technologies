# Deployment checklist

For the current OIDC environment variables, registration and release gates, use the [final deployment checklist](../final-production-review/DEPLOYMENT-CHECKLIST.md).

1. Provision PostgreSQL with pgvector and Redis. Use separate least-privilege database and queue credentials. Place secrets in the deployment secret manager. Start with the repository .env.example.
2. Configure APP_ENV=production, DEBUG=false, DATABASE_URL, REDIS_URL, CELERY_BROKER_URL, CELERY_RESULT_BACKEND, CORS_ORIGINS and the HTTPS API URL used at frontend build time. Configure only the ingestion, embedding and report delivery providers in use.
3. Register the API audience and approved web application with the client identity provider. Configure OIDC_ISSUER, OIDC_JWKS_URL, OIDC_AUDIENCE, OIDC_COMPANIES_CLAIM and OIDC_ROLES_CLAIM. Complete browser sign-in and the remaining route-level tenancy work before public release.
4. Install backend/requirements.txt in an isolated environment. From backend run alembic upgrade head against a staging copy. Start uvicorn app.main:app behind the TLS reverse proxy. Restrict direct API, database and Redis ingress.
5. Run the configured Celery workers for live and backfill queues and one beat scheduler. Validate ingestion and scheduled report delivery in staging. Check /api/v1/health and /api/v1/health/ready.
6. From frontend run npm ci, npm run lint, npm run build and npm start. Verify all eight routes using two real tenant identities and least-privileged roles.
7. Take encrypted database backups, including report blobs. Restore to an isolated database and verify row counts, recent report downloads and tenant grants. Agree recovery targets, retention periods and log access with the client.
8. Retain a known-good application image and database snapshot. Rehearse rollback against the staging schema before deployment. Configure centralized error monitoring for API, scheduler, workers and gateway, with redaction and retention policies.

Deployment, external monitoring, backup restore and disaster recovery have not been executed against client infrastructure.
