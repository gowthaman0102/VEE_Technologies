# Companies hero review

Chrome on localhost, 14 December 2026. The reference was the requested corporate monitoring concept and the existing local companies-hero.png illustration. No separate sample file accompanied this request. The new companies-network.webp is a 2172 by 724, 155,666-byte WebP encoding of that illustration. Custom SVG layers add two floating company profiles, illuminated edges, a moving glass reflection and pulses along the illustrated network. They use decorative coordinates only.

| Before | After |
| --- | --- |
| ![Previous Earth](before.png) | ![Companies network](after.png) |
| [Original motion](before.webp) | [Redesigned motion and click](after.webp) |

## Reference comparison

| Companies | Analytics |
| --- | --- |
| ![Companies](after.png) | ![Analytics](analytics.png) |
| **Search** | **Article Settings** |
| ![Search](search.png) | ![Article Settings](watchlist.png) |

I compared the rendered banners and inspected the Intelligence, Risk Analytics and Reports assets and shared motion rules. The new banner uses the same navy-violet transition, right-aligned glass illustration, 320 ms entrance, eight-second signal movement and shared 490 ms click reveal. The copy stays in a separate foreground layer. Captures hide tenant-specific headings, descriptions and controls. The animated WebP files contain real browser frames with fixed playback delays.

## Responsive review

[360](hero-360.png) / [390](hero-390.png) / [768](hero-768.png) / [1024](hero-1024.png) / [1440](hero-1440.png) / [1920](hero-1920.png)

At 1024 px the open sidebar initially placed a bright building behind the title. The corrected crop shifts the illustration to the right and extends the text gradient. Chrome verified 280 px mobile and 236 px desktop height, no horizontal overflow, stable text, full image coverage and two click reveals at each width. The artwork pauses offscreen and has no running animations under reduced motion.

[Playback measurements](playback.json) come from verify.py. The 1920 px local frame samples had 6.9 ms active medians and 6.9 to 7.0 ms paused medians. Active 95th percentile intervals were 7.5 and 7.7 ms. These short Chrome samples showed no material slowdown. They cannot predict performance across all client devices.

capture.py records the running page. The before capture used commit 6c7036e. Running the script with the after argument also captures the three comparison banners. The functional globe, other images, cursor, monitoring settings, backend and worker processes were left alone.

Frontend ESLint, TypeScript and the production build passed. The shared browser suites covered 48 route and width combinations, 16 motion comparisons, and 16 axe scans with zero reported violations. All 16 interaction cases passed for Companies, Analytics, Search and Article Settings at desktop and mobile widths in both motion settings. The dedicated Companies check ran again after the tablet crop adjustment.
