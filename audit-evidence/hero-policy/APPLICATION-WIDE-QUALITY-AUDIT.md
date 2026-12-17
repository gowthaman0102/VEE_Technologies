# Application review, 14 December 2026 IST

## Implemented and verified

- Shared motion now targets the artwork wrapper. A post-restart probe also exposed a missed hover when the pointer arrived before hydration. Visibility synchronization now recognizes a pointer already inside the frame.
- Fixed range axes remove visual coupling. The save uses a version guard under the existing company lock. Active policy and unsaved edits are presented separately. The saved value feeds the Risk Analytics chart. Analytics has no second threshold editor.
- Critical totals were calculated but dropped by the Analytics overview mapping and the trend response's top-level field. On company 3 from 1 June 2026 00:00 UTC through 14 December 2026 14:00 UTC, the old trend returned 0 at the top and 129 in its summary. The corrected trend and overview returned 129 Critical and 475 High. Dashboard and Risk Analytics agreed at the same observation. Counts can change during processing. No classifications were rewritten.
- The two trend reads took 244 ms before and 180 ms after in separate local samples. This measures one request each, with different cache conditions. It cannot demonstrate a speedup.
- The compact cursor, globe and all eight image files are unchanged. Recovery continued while the frontend and local verification API were restarted. Processed totals advanced from 1,167 to 1,170, with 3,389 pending at the second observation. This is ongoing work. No claim of exhaustive historical coverage is made.

## Boundaries

The API used for UI verification was started with lifespan off to avoid startup queue dispatch. Existing workers were left running. No schema migration was needed. Third-party configuration clients must send the version from GET for risk writes. Test fixtures use temporary tables and do not establish performance under simultaneous production load. Live OIDC issuer validation with client credentials, physical device testing, production load testing and client sign-off remain external acceptance work.

## Animation catalogue

Reviewed the [49-entry catalogue](../final-production-review/ANIMATION-COMPLETION-MATRIX.md) against the route interaction suite. Entries 28 and 48 now use the shared 1.06 wrapper interaction on every route. Entry 4 retains its Overview exclusion because the arrival queue belongs to Intelligence. Entry 31 retains the permanent Immersive replacement and system reduced motion. The other entries retain their existing implementations. Checks covered metric changes, chart transitions, navigation, reader and risk dialogs, categories, search filters, globe controls, report lifecycle and feedback. The 32 scenarios are grouped checks, not 49 independent certifications. Exhaustive manual checks of every tooltip, dialog focus path and provider-driven state remain incomplete.
