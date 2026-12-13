# Security checks

Protected status and coverage reads require exactly one permitted company. Recovery additionally requires write access. The tests reject missing, repeated and foreign IDs and viewer writes. Historical inserts and processing use explicit company ownership. Report isolation, signed fixture tokens and two-tenant restore tests passed. The production UI refused incomplete identity configuration. Local browser tests ran with development settings.

Archive requests use fixed destinations, bounded reads, redirect checks and deadlines. Publisher extraction validates each destination. Google decoding runs in a separate time-limited interpreter. Untrusted article text must pass the existing grounding checks. Historical processing suppresses new alerts. API errors omit provider secrets. No paid NewsAPI or external mail test was initiated.

npm audit and pip-audit found zero known vulnerabilities in the tested environments. Bandit at medium severity and above reported no issues. DNS preflight cannot replace network egress policy. External OIDC, TLS, client SMTP and operational acceptance remain outstanding. Keep database backups and captures outside version control.
