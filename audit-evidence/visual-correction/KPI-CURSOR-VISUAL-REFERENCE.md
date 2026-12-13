# Coverage reference

Total Articles, Processed Intelligence, Monitored Companies, High Risk and Critical Risk use the shared Coverage metric component. Its isolated, rounded, absolutely positioned pseudo-element painted behind text at z-index -1 using normal source-over blending.

| Distance | Original card stop | Unified light stop |
| --- | --- | --- |
| 0 | rgb(126 87 255 / .26) | rgb(135 94 255 / .333) |
| 80.6 px (52%) | rgb(142 107 255 / .11) | rgb(147 107 255 / .166) |
| 155 px | transparent | transparent |

A first single-layer trial at .26 looked lighter. The old center's combined opacity was .26 + (1 - .26) x .52 x .19 = .3331. I folded that strength into the shared center and approximated the combined shoulder. Both now reach transparency at 155 px. This preserves the concentrated purple while removing the broad outer spill.

Previously the card faded for 210 ms both on hover and exit. A single frame-coalesced pointer source still sets the local origin on hover. Ownership now transfers immediately to avoid trailing highlights. The viewport uses a 150 ms opacity transition on entry and exit and a 125 ms color transition. The 3 px lift, 200 ms elevation and border transition, focus indicators and metric animations remain in place.

| Original | Corrected |
| --- | --- |
| ![Coverage before](pointer-4-before.png) | ![Coverage after](pointer-4-after.png) |
| ![Header before](pointer-2-before.png) | ![Header after](pointer-2-after.png) |
| ![Sidebar before](pointer-0-before.png) | ![Sidebar after](pointer-0-after.png) |
| ![Gap before](pointer-5-before.png) | ![Gap after](pointer-5-after.png) |
