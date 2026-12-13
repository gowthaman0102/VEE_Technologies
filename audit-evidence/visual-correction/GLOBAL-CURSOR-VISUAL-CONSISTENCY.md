# Chrome comparison matrix

[Original](cursor-before.webp) and [corrected](cursor-after.webp) recordings follow the same mouse path through the navigation rail, gutter, header, hero, Coverage and empty space. [Additional crossings](boundaries.webp) show Companies cards to the gap, reader to backdrop, white to purple report buttons and a real comparison table to its margin. Chrome captured these with client content hidden. No synthetic gradient was composited into any frame.

| Page | Pixel probes | Additional checks |
| --- | --- | --- |
| Overview | 7 | Coverage, white header and blank area, lavender gutter, sidebar, both navigation states, hero and monitoring popover |
| Intelligence | 6 | Featured article, reader, scrollable interior and backdrop |
| Risk Analytics | 6 | Chart and threshold slider |
| Analytics | 6 | Body, gutter and scrolled content |
| Search | 6 | Search input |
| Reports | 6 | Panel, white and purple buttons, table populated from two available batches |
| Companies | 6 | All three priority groups |
| Article Settings | 6 | Category group and scroll |

Each route includes rail, header, banner, gutter, body and scrolled body. Of 1,444 sampled pixels around each pointer, 950 to 1,444 changed by more than five channel levels when the reflection was hidden. All 49 exceeded the original 550-pixel gate. The KPI check now waits for both opacity and finished lift before checking the same translation, position, pixel, mutation and exit assertions.

[Surface details](surfaces.json) include the computed gradients, target tags, card ownership, clipping, pointer center error and pointer-event pass-through for 22 probes covering the requested 20 surface categories. Dark surfaces use rgb(255 251 255 / .35) and rgb(222 204 255 / .12) at 52%, fading to zero by 155 px. Light surfaces use the [Coverage profile](KPI-CURSOR-VISUAL-REFERENCE.md). Registered colors interpolate at surface changes. The rail, hero and dark panel use explicit boundaries. Controls use their computed background on target changes and at the end of background transitions. Native OS surfaces are outside the document.

I reviewed masked movement, original and final stills and unmasked local screenshots. The compact light has a diffuse edge and no solid dot or second center. The purple center on white and lavender center on the rail are visible without clicking. The hit target remains the page content. The normal cursor, keyboard outlines and status colors remain in place. The screenshots are for human review, and the automated probes measure geometry and pixels.
