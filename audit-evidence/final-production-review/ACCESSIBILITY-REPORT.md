# Local accessibility review

## 13 December 2026 update

All 16 Chrome axe samples reported zero violations and zero overflow at the tested text scaling. OS reduced motion stopped every sampled trace. See [accessibility evidence](../historical-recovery-review/accessibility.json).

## Earlier review

Chrome and axe-core checked eight routes at 360 and 1440 CSS pixels against WCAG 2 A/AA, 2.1 A/AA and 2.2 AA tags. [Results](axe-results.json) include counts requiring manual review. The sampled route states returned zero violations and zero document overflow after root text size doubled. The development toolbar was excluded. Keyboard Tab recorded the first focused element and its indicator. Desktop reflow was also sampled at 720 by 450 CSS pixels, the viewport equivalent of doubling zoom on a 1440 by 900 window. Native zoom and assistive technology still require manual review.

Fixed mismatched visible and accessible button names, the unlabeled Risk action, an invalid status label, low-contrast volume counts, keyboard access to escalation history and the header wrapping at narrow widths. Risk trend summaries expose scores and the threshold. Volume points support keyboard inspection. Search filters report expanded state. Generation responses use alert and status semantics.

Chrome keyboard and touch probes exercised KPI, reader, watchlist, navigation and location dialogs, Tab wrapping, Escape and opener restoration. The field focus ring, risk slider keyboard editing, switch rollback, failure announcement markup and retry were checked. The same focus hook is applied to Analytics and Search dialogs. See [interaction results](interaction-trace.json) and [motion settings](motion-modes.json).

This is a local sample. No full WCAG determination, screen-reader listening test, physical touch device validation or exhaustive focus-order review was performed. Incomplete contrast and target-size checks, browser-specific zoom, dynamic states and Firefox and WebKit require further human review.
