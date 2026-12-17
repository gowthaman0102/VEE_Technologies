# Chrome and axe-core 4.14.1

All 16 route and viewport combinations at 360 and 1440 px returned zero violations in the final [scan](accessibility.json). Earlier scans detected transient contrast issues on Overview and Analytics during refresh or entrance animation. The status and percentage colors are darker and text panels retain contrast during movement. Text scaling to 200% produced no document overflow. Automated scans leave manual checks for assistive technologies.

The [motion probe](motion.json) recorded activity on all 16 Immersive samples and none of the corresponding reduced-motion traces. The [layout sweep](responsive.json) found no document overflow in 48 cases at 360, 390, 768, 1024, 1440 and 1920 px. The [interaction check](interaction.json) passed 32 route, viewport and motion combinations including focus restoration. The final contrast adjustments were retested with axe, build, lint and type checks.
