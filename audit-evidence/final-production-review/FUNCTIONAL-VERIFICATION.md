# Functional verification

## 13 December 2026 update

The local run stored 361 articles and verified publication dates. Eight reached Intelligence and Risk at the snapshot. See [surface verification](../historical-recovery-review/RECOVERY-VERIFICATION.md).

## Earlier review

The local Chrome route matrix passed for Overview, Intelligence, Analytics, Companies, Risk, Search, Reports and Watchlist at 1440 and 360 pixels in normal and reduced motion. The workflow suite passed mixed/failed Overview refresh, reader dismissal, Risk range changes, drilldown, explicit search, empty results, filters, report comparison, failed report generation, watchlist rollback and confirmation focus. The threshold suite passed independent edits, keyboard boundaries, saved chart state, failure, retry and reload. The Companies suite passed far-side occlusion, second company, overlapping markers and no-WebGL location details.

These runs used local application data and isolated browser response overrides for failure cases. Production sign-in, ingestion through all external providers, scheduled delivery, external storage recovery and production tenancy remain open.

Final December 11 checks passed the production build, TypeScript, frontend lint and 498 backend tests. Pytest reported one dependency deprecation warning.

| Page | Local evidence and remaining acceptance check |
|---|---|
| Overview | Refresh failure retained the prior successful timestamp. Reconcile per-company aggregates against client data. |
| Intelligence | Reader and keyboard workflows exercised. Company-scoped competitor joins changed. Verify protected article details and live insertion. |
| Analytics | Range and chart interactions exercised. Compare isolated aggregate totals against staging. |
| Companies | Globe occlusion and fallback exercised. Verify the authenticated switch across sessions. |
| Risk | Independent slider save, retry and reload exercised. Verify role-specific writes using real accounts. |
| Discovery | Keyword, empty and filter workflows exercised. Local positive semantic verification is recorded below. |
| Reports | Prior local comparison and generation-failure checks passed. Protected generation and all three downloads passed in the PostgreSQL fixture. Client delivery and real accounts remain open. |
| Article Settings | Local category and watchlist rollback checks passed. Persisted watchlist grants tested with two local identities. |

## Article Discovery

The read-only inventory found 2,440 articles, 1,761 successful embeddings and 134 articles published within seven days. Zero rows satisfied successful embedding, active-company triage and the seven-day date constraint together. This explains why the local default search could return an empty result. The date and tenant filters were preserved.

Five fixture articles were embedded with the configured MiniLM provider. The exact match ranked first, the related grid story second and an orchard story third. A foreign company's exact match and a vector marked as a retired model were excluded. The unrelated query with a requested 0.8 minimum returned zero results. Empty input returned 422 and a foreign-company query returned 403. [Measured values and animation events](semantic-verification.json) ? [Desktop](semantic-fixture-1440.png) ? [Mobile](semantic-fixture-360.png)

## Development closure

See [scheduled delivery](SMTP-VERIFICATION.md), [interaction evidence](interaction-trace.json) and [current regression](AUTOMATED-TEST-RESULTS.md). Write responses in the interaction probe are synthetic. The database and SMTP tests run independently.
