# Performance and stress measurements

Windows, Intel Core i7-13620H, Chrome 158.0.8127.108, local Next development server at 1440 x 900. The Overview probe dispatches 300 synthetic pointer moves at animation-frame cadence, followed by 130 Playwright mouse moves and a 1.5s idle interval. The application includes live data and active hero animations.

| Metric during 300 frames | [Dec 14 baseline](before.json) | [Dec 15 candidate](perf-after.json) |
|---|---:|---:|
| Observed frames/s | 59.04 | 144.13 |
| Median frame ms | 16.7 | 7.0 |
| p95 frame ms | 19.8 | 7.4 |
| Frames over 32 ms | 1 | 0 |
| Long tasks | 0 | 0 |
| Layout shift entries | 0 | 0 |
| Main thread task time / elapsed | 35.0% | 34.7% |
| Layout count delta | 1 | 55 |
| Total layout ms | 0.57 | 10.66 |
| Style recalculations | 640 | 639 |
| End JS heap MB | 12.52 | 13.04 |

The browser frame cadence changed between sessions. This is not a controlled speedup or proof of identical CPU use. The task fraction is a main-thread busy-time proxy. More layouts occurred after the change. Their total cost averaged about 0.036ms per sampled frame. No slow frame was observed in the candidate run. The candidate idle interval showed unchanged layout count, 880 bytes of heap growth and about 0.324s of task time across the page. The original layer-event counters in perf-after.json returned no events and cannot establish paint counts.

A [separate tracing run](traced.json) recorded 937 Paint, 198 Layerize, 250 Commit and 843 RasterTask events across the active page during the real-pointer phase including settle time. The synthetic phase had 8.3ms p95 and three small shifts totaling about 0.0016. These counts include live charts and hero animation. No isolated GPU or battery measurement was taken.

[Two navigation cycles](stress.json) kept the document pointermove listener count at 3 including framework handlers. Post-GC heap rose from 10.29 to 14.43 and then 15.24 MB. Two cycles cannot exclude longer-term growth. The probe exercised scrolling, navigation, sidebar resizing, pointer exit and re-entry, cancellation, focus loss, text selection and scaled text. A hidden-document transition cleared illumination in [optics.json](optics.json).

The [interaction trace](interactions.json) recorded a shift score of 0.3765 during the 360px touch Reports workflow with pointer motion disabled. This score is a sum of shifts outside the recent-input window, not a field Web Vitals measurement. A [four-case Reports rerun](reports-recheck.json) saw 0.0001 in the same case and a maximum of 0.0008. The earlier outlier could not be reproduced and should be monitored. No broad claim of zero performance regression is made.
