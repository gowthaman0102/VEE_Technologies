# Animation completion matrix

Expected effect, trigger and implementation path are listed for each item. Paths are relative to frontend/src. Shared styles are in app/globals.css. Historical observations come from the [prior matrix](../production-review/MASTER-RESULTS.md) and [workflow checks](../check_motion_workflows.py). Current measurements are in the [browser observations](effect-observations.json).

| # | Expected effect | Component | Trigger | Observed behavior and evidence | Reduced motion | Mobile | Status |
|---|---|---|---|---|---|---|---|
| 1 | Cursor-responsive KPI spotlight | components/overview-metric-card.tsx | KPI pointer move | Pointer coordinates drive CSS on hovered cards. Pointer tracking excluded from minimal and system-reduced motion. Individual visual check pending. | OS override present, individual check open | No pointer hover on touch | PARTIAL |
| 2 | Rolling metric transitions | components/overview-metric-card.tsx | Changed KPI | Changed value remounts the digit span and applies a short translation. Refresh and focus retention passed. Full rolling-digit interpolation remains open. | OS override present, individual check open | Individual check open | PARTIAL |
| 3 | Live signal endpoint animation | components/signal-trends-section.tsx | Updated series | CSS endpoint emphasis on changed series replaces the recurring React timer. Per-effect verification pending. | OS override present, individual check open | Individual check open | PARTIAL |
| 4 | New intelligence arrival highlight | components/overview-content.tsx | New article | Surface mismatch. Overview renders coverage, signals, event types, monitoring and actions. Article arrivals appear in Intelligence. | OS override present, individual check open | Individual check open | NOT APPLICABLE (no Overview arrival list) |
| 5 | Featured article depth effect | components/intelligence-page-client.tsx | Hover or focus | Pointer lighting and focus accents. Keyboard reader workflow passed. | OS override present, individual check open | Individual check open | PARTIAL |
| 6 | Live article insertion animation | components/intelligence-page-client.tsx | New article ID | Stable article IDs deduplicate accepted refreshes and mark new rows. Controlled insertion verification pending. | OS override present, individual check open | Individual check open | PARTIAL |
| 7 | Expandable intelligence insights | components/intelligence-page-client.tsx | Expand details | Native expanded details with keyboard summary. | OS override present, individual check open | Individual check open | PARTIAL |
| 8 | Smooth chart data transformation | app/analytics/page.tsx | Date range change | Last accepted charts retained while updating. Older requests ignored. Existing fill transitions retained. | OS override present, individual check open | Individual check open | PARTIAL |
| 9 | Interactive chart crosshair | components/signal-trends-section.tsx | Inspect chart point | Analytics uses categorical bars. The Overview time series supports pointer and keyboard crosshair inspection. | OS override present, individual check open | Individual check open | PARTIAL |
| 10 | Animated sentiment and risk segments | app/analytics/page.tsx | New analytics data | Sentiment segment transitions restricted to width. Analytics risk is a count and alert list. | OS override present, individual check open | Individual check open | PARTIAL |
| 11 | Earth atmospheric glow | components/coverage-globe-renderer.tsx | Render Earth | Existing locally textured Earth and limb lighting verified by globe regression checks. | OS override present, individual check open | Individual check open | PARTIAL |
| 12 | Location marker ripple | components/coverage-globe.tsx | Select location | Projected SVG ripple for a selected visible point. Fallback and keyboard location access passed. | OS override present, individual check open | Individual check open | PARTIAL |
| 13 | Progressive connector drawing | components/coverage-globe.tsx | Select visible marker | Selected connector draws with a normalized path length. Far-side occlusion passed. | OS override present, individual check open | Individual check open | PARTIAL |
| 14 | Company switching crossfade | components/companies-page-client.tsx | Switch company | Profile group keyed by company identity with a bounded entrance. Second-company route check passed. | OS override present, individual check open | Individual check open | PARTIAL |
| 15 | Animated risk gauge | components/risk-score-trend-card.tsx | Updated risk score | Existing SVG trend reveals accepted series. Successful range and drilldown checked. | OS override present, individual check open | Individual check open | PARTIAL |
| 16 | Threshold-crossing feedback | components/risk-score-trend-card.tsx | Cross saved threshold | Latest two actual averages compared against saved high threshold. Dedicated crossing fixture outstanding. | OS override present, individual check open | Individual check open | PARTIAL |
| 17 | Escalation timeline animation | components/escalation-history-card.tsx | Receive event | Stable article-keyed timeline rows enter on mount. | OS override present, individual check open | Individual check open | PARTIAL |
| 18 | Draft and saved threshold indicators | components/alert-threshold-config-card.tsx | Edit or save slider | Saved and unsaved indicators compare against persisted values. Slider isolation, save, retry, reload and late response checks passed. | OS override present, individual check open | Individual check open | PARTIAL |
| 19 | Semantic scanning effect | components/search-page-client.tsx | Submit semantic search | Chrome recorded nova-sweep during a genuine request with 350 ms controlled latency. | OS suppressed events. Minimal duration below 1 ms | 360 and 1440 px, keyboard submission, Balanced and Immersive events verified | PARTIAL |
| 20 | Search result stagger | components/search-results-list.tsx | Receive results | Chrome recorded nova-in at 0, 30 and 60 ms for the three accepted fixture rows. | OS suppressed events. Minimal duration below 1 ms | 360 and 1440 px, keyboard submission, Balanced and Immersive events verified | PARTIAL |
| 21 | Relevance score animation | components/search-results-list.tsx | Receive similarity score | Each returned similarity label matched its backend value to three decimal places. Chrome recorded nova-fade on the badges. | OS suppressed events. Minimal duration below 1 ms | 360 and 1440 px, keyboard submission, Balanced and Immersive events verified | PARTIAL |
| 22 | Report lifecycle animation | components/reports-page-client.tsx | Request report | Existing pending decoration, static reduced-motion fallback and failed generation checked. | OS override present, individual check open | Individual check open | PARTIAL |
| 23 | Coordinated PDF, Excel and CSV reveal | components/reports-page-client.tsx | Load successful formats | Chrome recorded entrance events for existing successful batch formats. The observations contain per-format delays. | OS override present, individual check open | Individual check open | PARTIAL |
| 24 | Report comparison transition | components/reports-page-client.tsx | Compare batches | Existing stored batches compared in Chrome. | OS override present, individual check open | Individual check open | PARTIAL |
| 25 | Category activation feedback | app/watchlist/page.tsx | Toggle category | Optimistic switch and failed request rollback passed. | OS override present, individual check open | Individual check open | PARTIAL |
| 26 | Category insertion and removal | app/watchlist/page.tsx | Add or delete category | Entrance on keyed cards. Removal remains immediate. | OS override present, individual check open | Individual check open | PARTIAL |
| 27 | Priority group transition | app/watchlist/page.tsx | Change priority | Detail panel entrance and scrollable priority columns. | OS override present, individual check open | Individual check open | PARTIAL |
| 28 | Eight animated page heroes | components/hero-signal.tsx | Bring the hero into view | The trace moved on all eight routes at both widths. See samples below. | All eight returned none | 360 px checked | PASS |
| 29 | Gradient border illumination | components/ui/card.tsx | Focus card | Focus inside a card applies a gradient border. Visual retest pending. | OS override present, individual check open | Individual check open | PARTIAL |
| 30 | Glass-depth modal effect | components/article-reader-modal.tsx | Open dialog | Layered edge and elevation on existing panels. Reader, confirmation and drilldown interactions passed. | OS override present, individual check open | Individual check open | PARTIAL |
| 31 | Minimal, Balanced and Immersive animation preferences | components/motion-preference.tsx | Select preference | Header select persists minimal, balanced and immersive modes. Balanced is default. | OS override present, individual check open | Mode selector tested | PASS |
| 32 | Card hover elevation | components/ui/card.tsx | Hover card | Card hover elevation implemented. | OS override present, individual check open | No pointer hover on touch | PARTIAL |
| 33 | Button press feedback | components/ui/button-styles.ts | Press button | Shared press styling exercised by earlier interaction tests. | OS override present, individual check open | Individual check open | PARTIAL |
| 34 | Directional arrow animation | components/intelligence-page-client.tsx | Hover article link | Directional arrow translation uses a fine-pointer hover rule. | OS override present, individual check open | No pointer hover on touch | PARTIAL |
| 35 | Icon hover transformation | components/sidebar.tsx | Hover navigation icon | Sidebar icons scale on hover. | OS override present, individual check open | No pointer hover on touch | PARTIAL |
| 36 | Animated navigation indicator | components/sidebar.tsx | Navigate | Active navigation marker source and earlier Chrome route checks. | OS override present, individual check open | Individual check open | PARTIAL |
| 37 | Sidebar expansion and collapse | components/sidebar.tsx | Toggle sidebar | Desktop collapse control and mobile drawer are present. | OS override present, individual check open | Individual check open | PARTIAL |
| 38 | Skeleton loading shimmer | components/ui/skeleton.tsx | Wait for content | A bounded skeleton pulse is implemented. | OS override present, individual check open | Individual check open | PARTIAL |
| 39 | Loading-to-success button transition | components/reports-page-client.tsx | Finish request | Report feedback follows the backend status. Individual success transition unverified. | OS override present, individual check open | Individual check open | PARTIAL |
| 40 | Failed-operation feedback | components/reports-page-client.tsx | Request fails | Report and threshold failure interactions exercised in Chrome. | OS override present, individual check open | Individual check open | PARTIAL |
| 41 | Animated success notification | components/ui/toast.tsx | Save succeeds | Save handlers invoke Sonner. Animation timing unverified. | OS override present, individual check open | Individual check open | PARTIAL |
| 42 | Page entrance transition | components/cosmic-page-hero.tsx | Enter page | Hero entrance styling present. Whole-page transition unverified. | OS override present, individual check open | Individual check open | PARTIAL |
| 43 | Staggered component entrance | components/scroll-reveal.tsx | Scroll into view | Sections have one-shot reveal observers. | OS override present, individual check open | Individual check open | PARTIAL |
| 44 | Animated focus border | components/ui/button-styles.ts | Focus input | Form controls use focus rings and border transitions. | OS override present, individual check open | Individual check open | PARTIAL |
| 45 | Filter expansion and collapse | components/search-advanced-filters.tsx | Open filters | Search filter opening exercised. Exit timing unverified. | OS override present, individual check open | Individual check open | PARTIAL |
| 46 | Progress indicator transition | components/reports-page-client.tsx | Await report | Pending report uses indeterminate accent. | OS override present, individual check open | Individual check open | PARTIAL |
| 47 | Status badge transformation | components/ui/live-metric-badge.tsx | Status changes | Status arrival styling present. Individual change unverified. | OS override present, individual check open | Individual check open | PARTIAL |
| 48 | Image hover zoom | components/cosmic-page-hero.tsx | Hover artwork | Hero mount animation present. Hover zoom unverified. | OS override present, individual check open | No pointer hover on touch | PARTIAL |
| 49 | Animated empty-state illustration | components/ui/empty-state.tsx | Render empty state | Bounded entrance on shared Inbox illustration. | OS override present, individual check open | Individual check open | PARTIAL |

## Eight hero subitems

Each motif uses components/hero-signal.tsx. A changing dash offset verifies movement on the visible path.

| Route | Motif | Browser samples |
|---|---|---|
| / | Radar | 1440 px: movement observed, reduced animation none, 360 px: movement observed, reduced animation none |
| intelligence | Connected news signals | 1440 px: movement observed, reduced animation none, 360 px: movement observed, reduced animation none |
| analytics | Data waveform | 1440 px: movement observed, reduced animation none, 360 px: movement observed, reduced animation none |
| companies | Planetary orbit | 1440 px: movement observed, reduced animation none, 360 px: movement observed, reduced animation none |
| risk | Risk waveform | 1440 px: movement observed, reduced animation none, 360 px: movement observed, reduced animation none |
| search | Semantic scan | 1440 px: movement observed, reduced animation none, 360 px: movement observed, reduced animation none |
| reports | Document assembly | 1440 px: movement observed, reduced animation none, 360 px: movement observed, reduced animation none |
| watchlist | Monitoring network | 1440 px: movement observed, reduced animation none, 360 px: movement observed, reduced animation none |

[Motion-mode samples](motion-modes.json) show changing hero offsets in Balanced and Immersive and stationary offsets in Minimal and system reduced motion on all 16 route/width pairs. Desktop keyboard toggling and mobile drawer focus restoration passed. Individual interaction and failure coverage remains partial where indicated.

[Discovery trace](semantic-verification.json) records all eight combinations. The three Discovery effects retain partial status for remaining performance and failed-operation scenarios.
