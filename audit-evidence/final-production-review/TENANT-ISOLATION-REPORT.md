# Company and role isolation

## 13 December 2026 update

Coverage and status reject missing, duplicated and foreign company parameters in protected mode. Provider keys and duplicate lookups are scoped by company. The [recovery tests](../historical-recovery-review/AUTOMATED-TEST-RESULTS.md) include replay across separate tenants.

## Earlier review

Protected requests use explicit company grants. The Companies selector posts to the web server and the API verifies the requested company before selection. Search history stays in component memory in protected builds. Feed competitor enrichment keys include both article and company. Protected Overview counts exclude source-name-only matches.

| Scope | Current coverage |
|---|---|
| Company lists, selected company and watchlists | Two local identities, three fixture companies, persisted watchlist creation and visibility, viewer write denial and foreign item deletion denial passed. |
| Overview, Intelligence, Risk, Analytics, Discovery | Scoped queries and authorization rules are implemented. Real two-tenant page totals, search results and rapid switching require verification. |
| Categories, company configuration and report history | Read/write checks use grants and persisted object ownership. |
| Report blobs | Two signed fixture identities exercised actual PostgreSQL generation of PDF, Excel and CSV. The owner downloaded all three. The other identity received 404 for each and could see only its own empty history. Viewer generation returned 403. |
| Other operations | Unreviewed routes are denied. This includes analytics snapshot upload and live ingestion controls. Article detail checks company ownership or company-specific triage. Schedule reads and writes check company grants or stored schedule ownership. |
| Workers, caches and delivery | End-to-end isolation and retry/idempotency validation remain open. |

The issuer must grant roles uniformly across every company listed in an access token. The current contract cannot express different roles for different companies in the same token.

The PostgreSQL fixture also created and removed an inactive schedule as its owner. The second tenant could neither list the first tenant's schedules nor delete that schedule by ID.

The signed semantic fixture rejected the second company's request for the first company's results with HTTP 403. The first company's results excluded the second company's identical article. Scheduled messages used separate fixture recipients. The mail service now rejects mismatched company ownership before recipient selection. [Rehearsal](check_schedules.py)

## Development closure

The [loopback relay](SMTP-VERIFICATION.md) verified separate SMTP envelopes and matched each decoded attachment to the respective scheduled tenant records. Client roles and grants still require acceptance.
