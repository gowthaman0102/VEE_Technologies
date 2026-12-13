# Visual review, 14 December 2026 IST

## Browser evidence

- [Cursor diagnosis](GLOBAL-CURSOR-ROOT-CAUSE.md), [gradient values and paired stills](KPI-CURSOR-VISUAL-REFERENCE.md), [page matrix](GLOBAL-CURSOR-VISUAL-CONSISTENCY.md)
- [Cursor before](cursor-before.webp), [cursor after](cursor-after.webp), [crossing controls and panels](boundaries.webp)
- [Companies stills, asset history and checksums](COMPANIES-HERO-BEFORE-AFTER.md), [previous orbit](network-before.webp), [new network](network-after.webp)
- [Motion verification](COMPANIES-HERO-ANIMATION-VERIFICATION.md), [Overview click sequence](overview.webp)
- [Measured results](checks.json), [computed surface data](surfaces.json)

Chrome on the running Next development server at 127.0.0.1 port 3000 (Node process 8736) loaded page.js with the new Companies asset and network, layout.js with the viewport cutout and layout.css with the unified colors and earth-breathe keyframes. Fresh contexts used the actual local application. The image response hash, offscreen pause and repeated zoom were checked directly. No application server restart was needed.

## Regression results

| Check | Result |
| --- | --- |
| Global pixel and position checks | 49 passed across eight pages |
| KPI checks | 52 passed across 1440 and 1920 px, plus touch and reduced-motion checks |
| Layout | 48 passed across 360, 390, 768, 1024, 1440 and 1920 px |
| Motion | 16 route and width pairs animated in Immersive and stopped in reduced motion |
| Accessibility | 16 axe scans, zero reported violations. Manual checks still apply |
| Interaction regressions | 32 passed across desktop, mobile and both motion settings |
| Workflow regressions | 7 passed including reader dismissal, risk controls, search, reporting and watchlist |
| Frontend | ESLint, TypeScript and production build passed |
| Backend | 560 pytest tests passed |

The interaction suite first timed out during a concurrent build. A complete rerun passed all 32 assertions. Playwright logged a pending route task at teardown. The existing functional tests simulate selected responses for failure and write paths. The visual recordings and surface measurements use live pages. Masking hides customer content and browser frame sampling omits the OS pointer. Visual judgment is based on local Chrome, not all physical displays.

Sampled Immersive median frame intervals ranged from 6.2 to 14.8 ms across short Chrome runs. This is a local observation, not a sustained performance benchmark. The tracker coalesces input into one animation frame, caches target tone, measures only the active card and uses a bounded 310 px layer. The hero pauses decorative work when hidden or offscreen.

## Operational scope

The live API stayed in catching_up. Processed totals advanced from 1,102 to 1,119 while pending rose from 2,656 to 2,905. Historical processing remains in progress. No database edits, risk policy changes, report regeneration, worker restarts or recovery resets were part of this task. The stored thresholds still read 40, 65 and 85.

The application changes are in frontend/src/app/globals.css, components kpi-spotlight, cosmic-page-hero, hero-signal, overview-hero and companies-page-client, and public/companies-earth-v2.webp. The functional globe implementation and other image assets remain unchanged. The two historical cursor tests now reflect the new radius, layer boundaries and lift timing. This folder contains the browser probes, masked media and reports. Full client screenshots stay outside Git.

Delivery is limited to fix/ingestion-catchup. The commit containing this report identifies the reviewed revision. No merge or client deployment.
