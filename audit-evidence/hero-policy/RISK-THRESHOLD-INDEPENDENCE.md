# Independent risk editing

The previous code clamped edits against neighboring values and changed the other controls' min and max. Even unchanged numbers then moved on their tracks. All sliders now use a fixed 18 to 92 axis with step 1. Each event replaces one draft value. The saved policy feeds the trend chart. An explicit save submits all three values and the configuration version. The card is keyed to company and version. Unmounted responses and mismatched company IDs cannot update it.

[Medium](medium_threshold.webp), [High](high_threshold.webp) and [Critical](critical_threshold.webp) show separate edits from 40 / 65 / 85 to 45, 70 and 90 respectively. [Invalid ordering](invalid.png) and [bounds](bounds.png) show the browser states. Drafts 75 / 65 / 85, 40 / 88 / 85, 40 / 65 / 50 and equal High and Critical were blocked. Discard returns to saved values. A legacy out-of-range policy remains readable with an explicitly unsaved replacement proposal.

[Failed save](failed.png), [retry](saved.png), [reload](refresh.png) and [stale edit](conflict.png) were captured using temporary PostgreSQL tables. The failure response was deliberately injected. The retry and conflict used the actual configuration endpoint and service.
