# Functional verification

The local Chrome route matrix passed for Overview, Intelligence, Analytics, Companies, Risk, Search, Reports and Watchlist at 1440 and 360 pixels in normal and reduced motion. The workflow suite passed mixed/failed Overview refresh, reader dismissal, Risk range changes, drilldown, explicit search, empty results, filters, report comparison, failed report generation, watchlist rollback and confirmation focus. The threshold suite passed independent edits, keyboard boundaries, saved chart state, failure, retry and reload. The Companies suite passed far-side occlusion, second company, overlapping markers and no-WebGL location details.

These runs used local application data and isolated browser response overrides for failure cases. Production sign-in, ingestion through all external providers, scheduled delivery, external storage recovery and production tenancy remain open.

Final December 11 checks passed the production build, TypeScript, frontend lint and 498 backend tests. Pytest reported one dependency deprecation warning.
