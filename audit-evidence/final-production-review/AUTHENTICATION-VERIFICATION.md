# Browser authentication

Next.js uses issuer discovery, a confidential client, authorization code with S256 PKCE, one-use Redis transaction records, state and nonce validation. Access tokens remain server-side. A secure HttpOnly host cookie identifies a session. Redis expiration is capped at one hour and bounded by the returned token lifetime. Sign-out checks the request origin and deletes the local session. The API independently validates the RS256 signature, issuer, audience, subject and timestamps.

The protected sign-in landing route returned HTTP 401 for an unsigned browser. Automated API tests exercised expiry, incorrect audience and issuer, and anonymous access. Successful provider callback, key rotation, session expiry in an active tab, provider SSO logout behavior and two-account browser flows remain unverified. See the [configuration checklist](DEPLOYMENT-CHECKLIST.md).

The local rehearsal signed short-lived RS256 API access tokens and injected a local verification key into the isolated process. Chrome requests were routed to that API using the fixture identity. This verifies the protected API response path. No authorized client identity, registered redirect, session Redis credential or client identity provider configuration was available for the browser login gate.
