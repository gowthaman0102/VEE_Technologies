# Browser matrix

Chrome at 1440 by 900. All routes started and returned at natural size, reached 1.06, shifted origin with movement and passed repeated click, leave, reentry and reduced-motion checks. The heading and outer height stayed fixed. The clips mask tenant text. Browser frame sampling uses fixed playback delays.

| Page | Baseline hover | Final recording |
| --- | --- | --- |
| Overview | [None](overview-before.webp) | [Motion](overview-after.webp) |
| Companies | [None](companies-before.webp) | [Motion](companies-after.webp) |
| Analytics | [1.025](analytics-before.webp) | [Motion](analytics-after.webp) |
| Intelligence | 1.025 | [Motion](intelligence-after.webp) |
| Risk Analytics | 1.025 | [Motion](risk-after.webp) |
| Reports | 1.025 | [Motion](reports-after.webp) |
| Search | 1.025 | [Motion](search-after.webp) |
| Article Settings | 1.025 | [Motion](watchlist-after.webp) |

[Before](before.json) records wrapper scale, image scale, translation, title coordinates and frame height. [After](after.json) records the same geometry with transform origin in column three. [Resize and scroll](responsive.json) includes the compact 90 px cursor. Article Settings did not scroll far enough to hide its entire banner in the recorded viewport, so continuous playback remained active there.
