# Compact cursor review

Chrome at 127.0.0.1 port 3000, 14 December 2026 IST. The original capture was taken on 8add350 before editing. The two movement recordings follow the same path at 1440 by 900. The operating system draws the normal pointer separately from the page, so the recordings show only reflected light.

[Previous movement](movement-before.webp) / [Revised movement](movement-after.webp)

| Surface | Before | After |
| --- | --- | --- |
| Coverage | ![Old KPI](coverage-before.png) | ![New KPI](coverage-after.png) |
| Header | ![Old header](header-before.png) | ![New header](header-after.png) |
| White space | ![Old white](white-before.png) | ![New white](white-after.png) |
| Lavender gap | ![Old gap](lavender-before.png) | ![New gap](lavender-after.png) |
| Sidebar | ![Old sidebar](sidebar-before.png) | ![New sidebar](sidebar-after.png) |
| Hero | ![Old hero](hero-before.png) | ![New hero](hero-after.png) |
| Button | ![Old button](button-before.png) | ![New button](button-after.png) |
| Chart panel | ![Old chart](chart-before.png) | ![New chart](chart-after.png) |
| Comparison table | ![Old table](table-before.png) | ![New table](table-after.png) |
| Reader | ![Old modal](modal-before.png) | ![New modal](modal-after.png) |

The clips use the same targets and viewport. Centering the table after scrolling put its pointer 3 px lower on the second run. Text, vector content, and customer images were suppressed for published captures. Unmasked text was inspected locally. The chart capture shows the illuminated plot area with its data hidden.

## Browser calibration

| 35 px | 45 px | 50 px |
| --- | --- | --- |
| ![Light 35](light-35.png) | ![Light 45](light-45.png) | ![Light 50](light-50.png) |
| ![Dark 35](dark-35.png) | ![Dark 45](dark-45.png) | ![Dark 50](dark-50.png) |
| ![Card 35](kpi-35.png) | ![Card 45](kpi-45.png) | ![Card 50](kpi-50.png) |

These are initial sizing trials before tuning the attenuation over text. At 35 px the concentrated center dominated. The 45 px version left room for a gradual fade while staying well inside the card. I retained the requested 45 px radius across sizes.

## Cause and correction

The old global and local gradients had a 155 px radius, giving the viewport layer a 310 px footprint. A 9 px offset, 23 px blur purple shadow added broad color along the raised card. There was no cursor blur filter. The two gradients share a pointer and cover separate regions through clipping. The spread came from the common falloff and shadow. The new viewport layer measures 90 by 90 px. The cutout uses percentages relative to its center so the radius lives in one CSS token.

| Stop | Previous light | Previous dark | New light | New dark |
| --- | --- | --- | --- | --- |
| 0% | 135 94 255 / .333 | 255 251 255 / .35 | 121 41 232 / .58 | 255 255 255 / .40 |
| 15% | | | 128 52 239 / .44 | 239 225 255 / .27 |
| 35% | | | 137 68 239 / .23 | 219 197 255 / .13 |
| 52% | 147 107 255 / .166 | 222 204 255 / .12 | | |
| 65% | | | 155 101 245 / .07 | 203 177 255 / .04 |
| 100% | transparent | transparent | transparent | transparent |

The light gradient uses multiply and the dark gradient uses screen to retain text detail. Color changes take 95 ms. Local inspection showed that the full-strength center reduced separation on muted text. The effect eases to 30% strength over direct text runs and input fields, returning to full intensity over 9 px of padding. The number and border animations remain independent. The inset border alpha went from .52 to .34, the lift remains 3 px and the replacement shadow is a neutral 3 px offset with 6 px blur at .10 opacity.

## Measurements

[Before](before.json) / [After](after.json) / [Shadow and tracking](measurements.json)

The paired captures sample the same horizontal line with the light visible and hidden. The visible radius is the last pixel with at least two channel levels of change. This threshold estimates visibility rather than providing a perceptual guarantee.

| Surface | Previous reach | New reach | Previous center RGB | New center RGB |
| --- | --- | --- | --- | --- |
| Coverage | 150 | 41 | 215 202 255 | 201 168 246 |
| Header and white space | 150 | 42 | 215 202 255 | 180 135 243 |
| Lavender gap | 150 | 42 | 208 193 251 | 172 128 237 |
| Sidebar | 150 | 42 | 116 108 146 | 124 118 153 |

The shadow is measured independently with the reflection hidden. The test reapplies the previous shadow declaration to the same raised card and compares both styles with the shadow disabled. The median across a 90 px strip below the card excludes the pulsing status indicator. Measured reach below the card dropped from 30 to 7 px. The centered spot ends inside the KPI, so these two measurements are separate.

## Implementation

- frontend/src/app/globals.css defines the shared gradient, adaptive blending and shadow.
- frontend/src/components/kpi-spotlight.tsx handles a single animation-frame loop, the cutout and text bounds cached until target or layout changes.
- audit-evidence/historical-recovery-review/check_global.py checks the new diameter and midpoint with the original pixel threshold.
- audit-evidence/cursor-refinement contains the probes and masked evidence. The local-only text inspection script writes to temporary storage.

No hero, processing, monitoring, risk, reporting or tenancy source changed.

## Regression verification

[Measured checks](regression.json) include seven Overview probes and six each for Intelligence, Analytics, Risk Analytics, Search, Reports, Companies and Article Settings. All 49 passed. The 52 desktop KPI checks passed with the original geometry and pixel assertions after extending the startup wait in check_spotlight.py from 1.3 to 4 seconds. Two earlier attempts had sampled unsettled cards. The suite also exercised touch and reduced motion. All 48 responsive layouts and 16 motion comparisons passed. Across 16 axe scans there were no reported violations. ESLint, TypeScript and the production build passed.

The assisted frame timing probe under concurrent test load measured 7.5 ms median and 27.2 ms at the 95th percentile. This short local Chrome sample includes slower frames. It is not a guarantee for all devices. The recorded paths use browser mouse movement. Customer text was masked for publication. The later verification session used a local API with startup catch-up disabled. No workers were started or stopped.
