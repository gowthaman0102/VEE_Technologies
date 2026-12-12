# Production review

**Verdict — NOT PRODUCTION READY.** Local workflows pass with the development API. The protected API requires a signed access token and rejects operations whose tenant ownership has yet to be established. The client still needs interactive sign-in, a tenant selection model throughout the dashboard, and end-to-end checks with two client identities.

## Enhancement inventory

The table distinguishes interaction checks from source-level implementation. Desktop and mobile route checks cover layout and rendering. A route visit alone does not verify each animation. The prior matrix and screenshots remain in the parent directory.

| ID | Page and surface | Implementation and evidence |
|---|---|---|
| 1 | Overview KPI spotlight | Pointer coordinates drive CSS on hovered cards. Pointer tracking excluded from minimal and system-reduced motion. Individual visual check pending. |
| 2 | Overview numbers | Changed value remounts the digit span and applies a short translation. Refresh and focus retention passed. Full rolling-digit interpolation remains open. |
| 3 | Overview signal endpoint | CSS endpoint emphasis on changed series replaces the recurring React timer. Per-effect verification pending. |
| 4 | Overview intelligence arrivals | Surface mismatch. Overview renders coverage, signals, event types, monitoring and actions. Article arrivals appear in Intelligence. |
| 5 | Intelligence featured card | Pointer lighting and focus accents. Keyboard reader workflow passed. |
| 6 | Intelligence queue | Stable article IDs deduplicate accepted refreshes and mark new rows. Controlled insertion verification pending. |
| 7 | Intelligence insights | Native expanded details with keyboard summary. |
| 8 | Analytics charts | Last accepted charts retained while updating. Older requests ignored. Existing fill transitions retained. |
| 9 | Chart inspection | Analytics uses categorical bars. The Overview time series supports pointer and keyboard crosshair inspection. |
| 10 | Analytics sentiment and risk | Sentiment segment transitions restricted to width. Analytics risk is a count and alert list. |
| 11 | Companies atmosphere | Existing locally textured Earth and limb lighting verified by globe regression checks. |
| 12 | Companies selected marker | Projected SVG ripple for a selected visible point. Fallback and keyboard location access passed. |
| 13 | Companies connector | Selected connector draws with a normalized path length. Far-side occlusion passed. |
| 14 | Company identity | Profile group keyed by company identity with a bounded entrance. Second-company route check passed. |
| 15 | Risk score | Existing SVG trend reveals accepted series. Successful range and drilldown checked. |
| 16 | Risk crossing | Latest two actual averages compared against saved high threshold. Dedicated crossing fixture outstanding. |
| 17 | Risk history | Stable article-keyed timeline rows enter on mount. |
| 18 | Risk draft | Saved and unsaved indicators compare against persisted values. Slider isolation, save, retry, reload and late response checks passed. |
| 19 | Search scanning | Accent bound to semantic-mode submission. Live semantic provider verification outstanding. |
| 20 | Search results | Bounded three-step stagger on accepted results. Search, empty result and filter workflows checked. |
| 21 | Search relevance | Fade on real similarity badge. Needs live semantic result verification. |
| 22 | Report lifecycle | Existing pending decoration, static reduced-motion fallback and failed generation checked. |
| 23 | Report formats | Existing downloadable formats enter in sequence. Successful generation and three-format reveal need a new browser recording. |
| 24 | Report comparison | Existing stored batches compared in Chrome. |
| 25 | Category activation | Optimistic switch and failed request rollback passed. |
| 26 | Category changes | Entrance on keyed cards. Removal remains immediate. |
| 27 | Priority groups | Detail panel entrance and scrollable priority columns. |
| 28 | Eight heroes | Shared lightweight SVG with a distinct path for each route. Intersection and document visibility control playback. |
| 29 | Border illumination | Focus border accent implemented. Gradient border treatment remains incomplete. |
| 30 | Modal depth | Layered edge and elevation on existing panels. Reader, confirmation and drilldown interactions passed. |
| 31 | Motion intensity | Header select persists minimal, balanced and immersive modes. Balanced is default. |

## Additional improvements

| Area | Change | Evidence or open release gate |
|---|---|---|
| Refresh correctness | Overview records successful completion only after all required widgets settle successfully. | Mixed, unchanged, repeated and failed refresh workflow |
| Request ordering | Analytics, Risk and Search guard against obsolete results. | Out-of-order Risk browser check |
| Security | Signed-token validation and company/role checks on selected endpoints | SECURITY-AUDIT.md |
| Accessibility | Modal focus containment and restoration | ACCESSIBILITY-REPORT.md |
| Performance | Removed four unused data sources from Overview | PERFORMANCE-REPORT.md |
| Operations | Production readiness probes database availability and launcher resolves repository location | DEPLOYMENT-CHECKLIST.md |

See FUNCTIONAL-VERIFICATION.md for the test boundary. Individual motion verification across both device sizes remains incomplete, so the number of fully verified enhancements out of 31 has not been established.

December 11 verification passed 498 backend tests, frontend lint, TypeScript and the production build. Browser checks selected all three motion modes, confirmed the stored Balanced selection after reload and measured zero horizontal document overflow in 16 desktop/mobile captures. The screenshot inspection includes initial loading states for Analytics and Watchlist. See surfaces.json and the adjacent PNG files.
