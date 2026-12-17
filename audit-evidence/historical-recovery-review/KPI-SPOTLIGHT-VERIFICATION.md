# Pointer verification

The old gradient used 9% opacity and only existed on hover. The motion selector owned the listener, and old minimal preferences disabled it. The replacement uses an isolated background layer, 155 px radius, 26% center opacity, inset border, purple shadow and 3 px lift. Pointer movement is coalesced into one frame callback. Exit fades over 210 ms.

Chrome tested five Overview cards, four Analytics cards, two Intelligence features and three Risk statistics at each of 1440 and 1920 pixels. All 28 passed three pointer positions, changed gradient origin, hit testing, elevation, border, exit and stable geometry. Comparing opposing positions changed 3,377 to 41,455 pixels per card. No child or text mutations occurred during the passing samples. This measures DOM changes. React profiler counts were not collected. An earlier Intelligence sample overlapped page loading. The final test waited for stable content.

The 390 px touch test and reduced-motion test suppressed moving gradients. Keyboard and workflow probes tested focus. Private PNGs and animated GIF frame captures for all ten desktop Overview cases remain outside Git. Run check_spotlight.py with Chrome, Playwright and Pillow to regenerate them.
