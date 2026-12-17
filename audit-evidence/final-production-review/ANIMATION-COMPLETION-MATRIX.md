# Animation completion matrix

## 13 December 2026 update

Immersive is now the permanent root mode. The motion selector is retired. All 28 desktop pointer cases passed across Overview, Analytics, Intelligence and Risk. See [spotlight evidence](../historical-recovery-review/KPI-SPOTLIGHT-VERIFICATION.md).

## Earlier review

The trace combines the most recent successful per-route runs. The Companies switch uses a synthetic replacement profile. Browser probes test the existing trend in place of a dial, the priority view in place of drag and drop, and bounded loading pulses.

Local acceptance covers 48 applicable effects and eight hero subitems. Item 4 has no separate surface. The [interaction trace](interaction-trace.json) records route, width, preference, CSS events, final-state checks and layout shift observations. [Chrome probe](check_interactions.py) uses local reads and controlled writes. [Semantic evidence](semantic-verification.json) uses signed API fixtures. [Hero samples](motion-modes.json) cover all eight routes. [Earlier format observations](effect-observations.json) record delay values.

Desktop uses keyboard and fine pointer. Mobile uses Chrome touch emulation at 360 px with keyboard probes for focus and sliders. Hover-only effects have no touch trigger. Minimal can emit events at 0.01 ms. OS reduction suppresses motion or shortens transitions. Static focus and feedback remain usable. Local PASS describes the specific visible behavior in each row. It does not certify client SSO, assistive technology, every error path or sustained rendering under load.

| # | Expected effect | Component | Trigger | Observed behavior and evidence | Reduced motion | Mobile | Status |
|---|---|---|---|---|---|---|---|
| 1 | Cursor-responsive KPI spotlight | components/overview-metric-card.tsx | KPI pointer move | Pointer moved to KPI. CSS radial highlight appeared with a fine pointer only. | Static or shortened | Fine pointer only | PASS |
| 2 | Rolling metric transitions | components/overview-metric-card.tsx | Changed KPI | A changed total triggered metric-roll and the new value remained exact with focus retained. Unchanged and failed refreshes did not flash. | Static or shortened | 360 px | PASS |
| 3 | Live signal endpoint animation | components/signal-trends-section.tsx | Render volume points | The mounted volume series drew and its endpoint pulsed. Focus exposed a point count. | Static or shortened | 360 px | PASS |
| 4 | New intelligence arrival highlight | components/overview-content.tsx | New article | Overview has no arrival list. The live queue is covered by item 6. | N/A | N/A | NOT APPLICABLE |
| 5 | Featured article depth effect | components/intelligence-page-client.tsx | Hover or focus | Pointer elevation and radial light on the feature card. Keyboard focus shows a border and opens the reader. | Static or shortened | 360 px | PASS |
| 6 | Live article insertion animation | components/intelligence-page-client.tsx | New article ID | Two identical incoming IDs yielded one highlighted queue row. The opened feature kept its height. Insertion moves older rows. | Static or shortened | 360 px | PASS |
| 7 | Expandable intelligence insights | components/intelligence-page-client.tsx | Expand details | Native disclosure closed and reopened. The explanation appeared with nova-in. | Static or shortened | 360 px | PASS |
| 8 | Smooth chart data transformation | app/analytics/page.tsx | Date range change | A range change resized the business impact bars. Width transitions were observed on the retained chart. | Static or shortened | 360 px | PASS |
| 9 | Interactive chart crosshair | components/signal-trends-section.tsx | Inspect chart point | A focused volume point exposed the dashed guide and count. Analytics itself has categorical bars. | Static or shortened | 360 px | PASS |
| 10 | Animated sentiment and risk segments | app/analytics/page.tsx | New analytics data | Changing positive share from 70% to 10% resized the segment. Risk is rendered as counts and alerts. | Static or shortened | 360 px | PASS |
| 11 | Earth atmospheric glow | components/coverage-globe.tsx | Render Earth | The visible WebGL canvas showed a shaded Earth with a luminous rim. This is continuous lighting. | Static or shortened | 360 px | PASS |
| 12 | Location marker ripple | components/coverage-globe.tsx | Select location | Choosing a visible location mounted the projected circle and fired marker-focus. | Static or shortened | 360 px | PASS |
| 13 | Progressive connector drawing | components/coverage-globe.tsx | Select visible marker | The selected marker showed a visible connector and draw-tether event. The dialog returned focus on Escape. | Static or shortened | 360 px | PASS |
| 14 | Company switching crossfade | components/companies-page-client.tsx | Switch company | A synthetic second profile response changed the profile name and replayed company-profile entrance. Real SSO switching remains external. | Static or shortened | 360 px | PASS |
| 15 | Animated risk gauge | components/risk-score-trend-card.tsx | Updated risk score | Selecting 7D drew the risk trend polygon with nova-fade. This application uses a trend in place of a dial. | Static or shortened | 360 px | PASS |
| 16 | Threshold-crossing feedback | components/risk-score-trend-card.tsx | Cross saved threshold | A controlled 0 to 100 series crossed the saved high threshold and displayed the animated notice. | Static or shortened | 360 px | PASS |
| 17 | Escalation timeline animation | components/escalation-history-card.tsx | Load escalation rows | Escalation rows fired timeline-event entrance when loaded. | Static or shortened | 360 px | PASS |
| 18 | Draft and saved threshold indicators | components/alert-threshold-config-card.tsx | Edit or save slider | Keyboard slider changes showed Unsaved thresholds. A simulated successful save returned the indicator to Saved. | Static or shortened | 360 px | PASS |
| 19 | Semantic scanning effect | components/search-page-client.tsx | Submit semantic search | A genuine MiniLM query showed nova-sweep during controlled latency and cleared the scanning attribute after completion. | Static or shortened | 360 px | PASS |
| 20 | Search result stagger | components/search-results-list.tsx | Receive results | Three real search matches entered with delays of 0, 30 and 60 ms. | Static or shortened | 360 px | PASS |
| 21 | Relevance score animation | components/search-results-list.tsx | Receive similarity score | All three similarity labels matched the backend to three decimals. Badges faded in. | Static or shortened | 360 px | PASS |
| 22 | Report lifecycle animation | components/reports-page-client.tsx | Request report | The held generation request showed a pending state. Both success and failure released the control. | Static or shortened | 360 px | PASS |
| 23 | Coordinated PDF, Excel and CSV reveal | components/reports-page-client.tsx | Load successful formats | History displayed PDF, XLSX and CSV with nova-in. Earlier per-format observations record the delays. | Static or shortened | 360 px | PASS |
| 24 | Report comparison transition | components/reports-page-client.tsx | Compare batches | Two selected batches displayed the comparison table with nova-in. | Static or shortened | 360 px | PASS |
| 25 | Category activation feedback | app/watchlist/page.tsx | Toggle category | A switch changed state and transitioned its thumb and color. A refused update restored the original state. | Static or shortened | 360 px | PASS |
| 26 | Category insertion and removal | app/watchlist/page.tsx | Add or delete category | Adding a fixture mounted a category card. Confirmed deletion immediately removed it and replayed the group fade. | Static or shortened | 360 px | PASS |
| 27 | Priority group transition | app/watchlist/page.tsx | Open priority group | Opening all categories showed the selected priority panel. Escape restored focus. | Static or shortened | 360 px | PASS |
| 28 | Eight animated page heroes | components/hero-signal.tsx | Bring the hero into view | All eight motifs moved in both active modes and stayed stationary in both reduced modes. | Static or shortened | 360 px | PASS |
| 29 | Gradient border illumination | components/intelligence-page-client.tsx | Focus card | The focused feature card acquired a gradient edge. OS reduction retained the static focus border. | Static or shortened | 360 px | PASS |
| 30 | Glass-depth modal effect | components/article-reader-modal.tsx | Open dialog | The reader acquired elevation and nova-in, trapped focus and restored the opener. | Static or shortened | 360 px | PASS |
| 31 | Minimal, Balanced and Immersive animation preferences | components/motion-preference.tsx | Select preference | The preference selector persisted each choice. OS reduction took priority over Immersive. | Static or shortened | 360 px | PASS |
| 32 | Card hover elevation | components/intelligence-page-client.tsx | Hover card | Hover changed the feature card shadow. Leaving the target cleared hover. | Static or shortened | Fine pointer only | PASS |
| 33 | Button press feedback | components/ui/button-styles.ts | Press button | Mouse down translated the Add button by one pixel. Release opened the dialog. Touch opened the same form. | Static or shortened | 360 px | PASS |
| 34 | Directional arrow animation | components/intelligence-page-client.tsx | Hover article link | The article arrow translated two pixels before the reader opened. | Static or shortened | Fine pointer only | PASS |
| 35 | Icon hover transformation | components/sidebar.tsx | Hover navigation icon | The navigation icon scaled to 1.08 on hover. | Static or shortened | Fine pointer only | PASS |
| 36 | Animated navigation indicator | components/sidebar.tsx | Navigate | The active link displayed the marker entrance on page load and in the mobile drawer. | Static or shortened | 360 px | PASS |
| 37 | Sidebar expansion and collapse | components/sidebar.tsx | Toggle sidebar | The rail changed from 256 to 64 pixels and back. The mobile drawer entered, trapped focus and closed on Escape. | Static or shortened | 360 px | PASS |
| 38 | Skeleton loading shimmer | components/ui/skeleton.tsx | Wait for content | The held KPI request displayed the bounded skeleton pulse and replaced it after response. | Static or shortened | 360 px | PASS |
| 39 | Loading-to-success button transition | components/reports-page-client.tsx | Finish request | The success fixture returned the button to enabled and triggered nova-fade. | Static or shortened | 360 px | PASS |
| 40 | Failed-operation feedback | components/reports-page-client.tsx | Request fails | HTTP 503 displayed the inline alert, restored the button and allowed another attempt. | Static or shortened | 360 px | PASS |
| 41 | Animated success notification | components/ui/toast.tsx | Save succeeds | The success toast became visible. Sonner emitted opacity and transform changes. | Static or shortened | 360 px | PASS |
| 42 | Page entrance transition | components/cosmic-page-hero.tsx | Enter page | Hero artwork entered on route load. No delayed page-wide navigation. | Static or shortened | 360 px | PASS |
| 43 | Staggered component entrance | components/scroll-reveal.tsx | Scroll into view | Overview cards revealed once with measured 0, 30, 60 and 90 ms delays. | Static or shortened | 360 px | PASS |
| 44 | Animated focus border | components/ui/button-styles.ts | Focus input | Focusing the name field changed the border and showed the focus ring. | Static or shortened | 360 px | PASS |
| 45 | Filter expansion and collapse | components/search-page-client.tsx | Open filters | The filter panel opened with nova-in and closed using the same control. Results faded back in. | Static or shortened | 360 px | PASS |
| 46 | Progress indicator transition | components/reports-page-client.tsx | Await report | The held report request swept the progress accent. The reduced fallback stayed static. | Static or shortened | 360 px | PASS |
| 47 | Status badge transformation | components/overview-hero.tsx | Status changes | Controlled refresh changed the status to Updating and back. The hero badge fired nova-fade. | Static or shortened | 360 px | PASS |
| 48 | Image hover zoom | components/cosmic-page-hero.tsx | Hover artwork | Hovering the hero enlarged the image to 1.025 without resizing its container. | Static or shortened | Fine pointer only | PASS |
| 49 | Animated empty-state illustration | components/ui/empty-state.tsx | Render empty state | An unmatched search showed the Inbox illustration with nova-in. | Static or shortened | 360 px | PASS |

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
