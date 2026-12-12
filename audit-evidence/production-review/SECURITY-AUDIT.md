# Security audit

**High release blocker.** Development endpoints use a shared active-company model. Production mode now verifies RS256 signature, issuer, API audience, subject, issue time and expiration using an operator-configured HTTPS JWKS endpoint. Protected mode checks grants for company records and configuration, category operations, report history and report download/deletion. Other operations default to denial. Browser sign-in and tenant-aware aggregate queries remain release blockers.

The provisional claim contract uses company_ids and roles arrays, configured through environment variables. Viewer can read authorized companies. Editor and admin can write them. The issuer must guarantee that assigned roles apply to every listed company. Distinct roles per company require a different grant mapping.

Regression coverage uses local keys and an isolated database double. It checks anonymous requests, issuer and audience mismatch, expiry, viewer writes and foreign report reads/deletes. Hosted key rotation, identity provisioning, logout and end-to-end tenant separation need client integration.

The npm production audit returned zero findings. The Python direct-pin audit reported 30 advisories against filelock 4.2.1. Updating to 4.3.0 cleared the direct-pin scan. Transitive Python coverage remains outstanding. Rotate the deployment credentials according to the client's secret-management policy. No credential values are recorded here.
