# Surface checks

Each pointer sample should show one centered 134px layer with native hit testing. [Pixel checks](pixels.json) isolate the layer for 49 positions by hiding only the cursor. Each 38px square had at least 950 changed pixels above a five-channel-level threshold. [Route captures](EIGHT-MODULE-VERIFICATION.md) link 93 further samples and redacted movement recordings. The JSON fields label, tone, hue, gradient, centered, visible, owners, edge, alpha, icon and lift describe actual browser state. The gradient is read from computed styles.

| Surface | Route and expectation | Observed evidence |
|---|---|---|
| Main background and margins | All, light | gutter in all eight recordings |
| Gaps between cards | Overview, continuous | scroll sweep crosses inactive areas, precise individual gaps not isolated |
| Sidebar background and empty space | All, dark | sidebar, no component owner |
| Navigation | All, dark, trace and icon | navigation, one trace, scale 1.06 |
| Header and empty space | All, light | header |
| Monitoring dropdown | Overview, light | dropdown, panel, Escape dismissal |
| Hero artwork and copy | All, dark | art and hero |
| KPI cards, icons and borders | Overview, panel, icon and lift | metric-0 through metric-4, [52 three-position KPI tests](kpi.json) |
| Charts | Risk, pointer-transparent | risk bars in stress probe |
| Tooltips | Browser-owned or custom | native tooltip layers outside document are unverified |
| Tables | Reports, light | comparison table in stress probe |
| Articles and content | Intelligence, light | article sample and reader keyboard and backdrop workflow |
| Search fields | Search and Intelligence, light | search, trace and icon |
| Filters | Search, light | filters in stress probe |
| Risk sliders | Risk, editable | slider sample and [policy checks](RISK-THRESHOLD-VERIFICATION.md) |
| Report cards | Reports, panel | report, panel and lift |
| Company cards and topics | Companies, panel | metric and topic |
| Geographic globe | Companies, dark | plot sample and separate marker check |
| Modal container and padding | Article Settings, light | modal near left padding, Escape restored opener focus |
| Menus and popovers | Overview and Companies | monitoring dropdown and location dialog, native menus unverified |
| Empty state | Search, light | empty in stress probe |
| Scrollable regions | Overview plus all routes | nine scroll samples and eight scrolled pixel checks |
| Footer | Where available | no distinct visible footer sampled |

[Peak samples](optics.json) record the actual and expected RGB at 0, 16, 33, 67 and 80px on three nested test surfaces in the running application. All 15 were within two channel levels. [Light](light-peak.png) and [dark](dark-peak.png) show the strongest point without text. A real visibility change during document navigation recorded hidden true and lit false. See also [extra surfaces](extra.json).

The design is checked against the written settings. No independent approved demonstration video was available for a frame-by-frame comparison. This matrix does not infer coverage of every portal from the shared listener.
