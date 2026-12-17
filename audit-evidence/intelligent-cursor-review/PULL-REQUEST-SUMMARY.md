# Unify cursor reflection across the eight Media Intelligence routes

Replace the viewport cutout and KPI fill with a single adaptive 67px radial reflection. Resolve the nearest surface, accent one component edge, and activate the matching icon. Keep selected navigation, risk colors and the native pointer intact. Respect reduced motion, forced colors, visibility and touch input.

## Review scope

- globals.css holds the design values, masked edge and motion styles.
- kpi-spotlight.tsx handles hit testing, scheduling and cleanup.
- overview-metric-card.tsx identifies the five custom SVG icons.
- Browser probes now use the approved diameter, read the individual scale property and avoid Next's development badge covering a mobile tap target.

Review [route captures](EIGHT-MODULE-VERIFICATION.md), [surface checks](GLOBAL-CURSOR-ACCEPTANCE-MATRIX.md), [performance](PERFORMANCE-REPORT.md) and [remaining verification](FINAL-VERIFICATION-REPORT.md). No migration, dependency, service, report, geographic, policy or artwork change. Reverting the feature commit restores the previous rendering. No merge or deployment is included.
