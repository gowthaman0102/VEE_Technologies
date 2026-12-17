# Cursor verification in Chrome

The old handler stopped at the boundary of a spotlight card. The root listener now retains viewport coordinates, batches work with requestAnimationFrame and moves a fixed, pointer-transparent 460 px gradient. A second reflection uses card-relative coordinates. Scroll, resize and route updates schedule another hit test. Blur, visibility loss, cancellation and reduced motion clear the effect.

[Chrome recording](cursor.gif) contains 25 sampled frames with client content hidden before capture. [Unmasked verification](global.json) records only pixel differences. On Overview, Intelligence, Risk, Analytics, Search, Reports, Companies and Watchlist, Chrome sampled navigation, header, hero, gutter, body and scrolled content at 1440 by 900. The seventh Overview point was in Monitoring details. All 49 samples changed at least 1,363 pixels out of 1,444 when toggling layer visibility. The center remained within one CSS pixel and hit tests passed through the layer. The panel closed with Escape. Private route recordings stayed local.

Direct route visits do not quantify every plot, modal, browser zoom level or display. Browser top-layer elements can still occlude a document layer.
