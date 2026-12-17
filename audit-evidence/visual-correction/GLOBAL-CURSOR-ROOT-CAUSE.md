# Why the reflections differed

I captured Chrome on 127.0.0.1 port 3000 at 1440 by 900 before changing the source at 05a93e8. The loaded page had the old image URL, a 460 px fixed overlay and a second gradient on hovered cards. This reproduced the reported behavior in a fresh profile.

The viewport layer used an implicit farthest-corner circle. Its transparent stop at 70% gave it an effective radius of 230 times sqrt(2) times 0.70, or 227.7 CSS px. Its purple center was rgb(157 111 255 / .19), followed by rgb(153 106 255 / .10) at 38% and transparency at 70%. Opacity transitioned over 170 ms. The sidebar and white header got the same paint.

Inside a card this overlay still ran at 52% opacity above the [local gradient](KPI-CURSOR-VISUAL-REFERENCE.md). This explains both the richer center and the excess spill. The global pixel test previously checked that some pixels changed. It could pass with a concealed local effect or a much too broad global effect.

The corrected system cuts the hovered card rectangle out of the fixed overlay and lets the card own that area. Outside the rectangle the gradient continues at the same pointer position. Opaque Intelligence rows, priority chips and Article Settings groups needed a higher local stacking order. The first pixel reruns exposed these occlusions. Coverage retains its original behind-content stacking.

[Original movement](cursor-before.webp) and [corrected movement](cursor-after.webp) show the same path. Text and customer data are hidden in the comparison. The system cursor is absent from browser captures.
