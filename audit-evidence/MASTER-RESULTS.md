# Master implementation verification

Both fixes and 25 of the 26 motion treatments are implemented. Item 14 has no visible destination link at the requested trigger. The pathname-keyed mobile drawer closes immediately on navigation. The desktop sidebar retains its active marker.

All eight routes were exercised in Chrome at 1440 px and 360 px with normal and reduced motion. The browser scripts in this directory use the real application. They intercept selected responses for failure, concurrency and unusual location cases. The PostgreSQL persistence check used the isolated audit database and restored its original thresholds.

Paths in the matrix are relative to `frontend/src`. The interaction styles are in [globals.css](../frontend/src/app/globals.css).

| Item | Source | Verification |
|---|---|---|
| A · Companies globe | components/coverage-globe.tsx, components/coverage-globe-renderer.tsx, components/companies-page-client.tsx | Chrome captured the front view, the rotated far side, a 360 px view, the second company with no locations and the WebGL fallback. Keyboard details opened from the summary. Browser-only data exercised duplicated and overlapping points, two headquarters, the antimeridian, zero latitude and invalid coordinates. |
| B · Thresholds | components/alert-threshold-config-card.tsx, components/risk-dashboard-client.tsx | All three native inputs retained their fixed axes. Chrome checked crossings, both extremes, rapid edits, arrows, Home/End, forced-colors focus, failed save and retry, request body, late success after company change and saved-only chart updates. A real PUT survived reload and an independent database-backed read. |
| 1 · Overview metric | components/overview-metric-card.tsx, components/overview-content.tsx, app/page.tsx | Mixed, unchanged, repeated and failed refreshes checked with a focused card. |
| 2 · Risk series | components/risk-dashboard-client.tsx, components/risk-score-trend-card.tsx | Successful range change, out-of-order completion, empty result and failure checked. Only the SVG series receives the animation. |
| 3 · Article Reader | components/article-reader-modal.tsx | Keyboard open and all three existing dismissal paths checked. Close is immediate. |
| 4 · Search arrival | components/search-page-client.tsx, components/search-results-list.tsx | Explicit keyword search and empty result checked. Request identity controls eligibility. |
| 5 · Report generation | components/reports-page-client.tsx | Pending accent, static reduced-motion state, failed generation and restored button checked. Existing success toast retained. |
| 6 · Watchlist switch | app/watchlist/page.tsx | Checked optimistic switch movement and rollback after a failed PATCH. |
| 7 · Monitoring badge | components/overview-hero.tsx, components/use-arrival.ts | Status changes exercised in Overview refresh tests. Source uses status alone as its trigger. |
| 8 · Sidebar | components/sidebar.tsx | Desktop route navigation exercised. Marker duration and hover transition checked in source. |
| 9 · Button press | components/ui/button-styles.ts | Shared controls used in workflow tests. Disabled and aria-disabled exclusions checked in CSS. |
| 10 · Input focus | components/ui/button-styles.ts | Source review of the border transition and immediate keyboard focus ring. |
| 11 · Skeleton | components/ui/skeleton.tsx | Source review of two alternating 800 ms iterations and reduced-motion behavior. |
| 12 · Analytics bars | app/analytics/page.tsx | Analytics route and 90-day selection exercised. Fill-only animation and capped stagger checked in source. |
| 13 · Confirmation | components/ui/confirm-dialog.tsx | Watchlist confirmation opened with focus on its action and closed with Escape. Reports uses the same component. |
| 14 · Mobile navigation | components/mobile-nav.tsx | Skipped under the prompt's surface-mismatch rule. A confirmed pathname change unmounts the open drawer. |
| 15 · Overview reveals | components/scroll-reveal.tsx, components/overview-content.tsx | Overview rendered at both widths. Source review confirmed one-shot observation, readable initial state and bounded stagger. |
| 16 · Hero artwork | components/cosmic-page-hero.tsx, components/companies-page-client.tsx | Reviewed the source artwork and removed decorative SVG nodes and loops. Companies uses the existing purple globe artwork. Shared hero styles checked in both motion modes. |
| 17 · Intelligence rows | components/intelligence-page-client.tsx | Keyboard and pointer article workflows exercised. Hover and focus-within colors checked in source. |
| 18 · Risk drilldown | components/risk-drilldown-modal.tsx | Opened from Risk Analytics and dismissed with Escape. Panel animation checked in Chrome. |
| 19 · Threshold thumb | components/alert-threshold-config-card.tsx | Verified forced-colors focus and native keyboard edits. CSS confines decoration to the thumb. |
| 20 · Time preset | components/time-range-selector.tsx | Analytics preset selection exercised. Only the selected background pseudo-element receives the fade. |
| 21 · Search mode | components/search-page-client.tsx | Keyword mode selected before explicit submission. Selection styling uses the existing mode state. |
| 22 · Advanced filters | components/search-page-client.tsx | Verified the reveal on the results modal's existing Advanced Filters button. The main search form always displays its filter body. Neither surface has a disclosure chevron. |
| 23 · History actions | components/search-history-panel.tsx | Verified keyboard focus reveals the actions. Hiding is restricted to fine, hover-capable input. |
| 24 · Batch comparison | components/reports-page-client.tsx | Two stored report batches compared and the resulting summary verified. |
| 25 · Company disclosure | components/companies-page-client.tsx | Source review of chevron rotation and entrance on the extra topics only. |
| 26 · Location popup | components/companies-page-client.tsx | Verified keyboard opening and dismissal, multiple locations and no-WebGL access. |

## Evidence and limits

[Desktop](master-globe-1440.png) · [Mobile](master-globe-360.png) · [Far side](master-globe-behind.png) · [Second company](master-globe-second-company.png) · [WebGL fallback](master-globe-fallback.png) · [Texture source and terms](../frontend/public/earth-blue-marble-source.txt)

[Route checks](check_master_routes.py) · [Workflow checks](check_motion_workflows.py) · [Slider regression checks](check_threshold_controls.py) · [Earlier baseline](RESULTS.md)

The evidence covers Chrome, including software WebGL. It does not include physical touch-device testing, pixel-by-pixel comparison against the review screenshots, a GPU memory profile, or a frame-by-frame timing measurement for every CSS transition. Items marked as source review were inspected in the implementation.

## Final verification on December 10

The production build, TypeScript check, frontend lint and all 22 configuration and risk-rule tests passed. All three browser scripts passed against the production frontend and local API. A separate Chrome check counted WebGL draw calls while changing intersection and document visibility. Drawing paused offscreen, stayed paused while the intersecting globe was in a hidden document, and resumed when visible again.
