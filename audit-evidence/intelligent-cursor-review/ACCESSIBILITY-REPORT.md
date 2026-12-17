# Accessibility and layout

Chrome with axe-core 4.14.1 ran at two widths across eight routes. [Axe results](axe.json) contain 394 passing rule instances, zero reported violations and 20 manual review entries. The keyboard probe found a visible focus indicator in all 16 cases. Text at 200% and the desktop half-viewport zoom approximation produced zero horizontal overflow. Browser zoom at every OS scale was not tested.

[56 layout checks](layouts.json) covered 320, 360, 390, 768, 1024, 1440 and 1920 CSS pixels. [Eight additional checks](responsive.json) started at 1280 and resized to 1024. No document overflow was measured. Geometry alone cannot rule out every clipping or readability issue.

[Motion samples](motion.json) compare immersive and reduced motion. The last frame in each cursor recording uses reduced motion. Forced colors and reduced motion hide the layer. The 390px touch probe disables pointer tracking and removes the KPI pseudo-element. Keyboard tests covered Escape, focus restoration in the category dialog, reader close, and slider Home, End and arrow keys. All five Overview icons reached scale 1.06 and High and Critical retained their original colors.

## Manual review

Reviewed redacted capture sheets for composition and appearance. The remaining checks include physical touch and hybrid devices, actual screen readers, subjective contrast and motion comfort. No WCAG certification is implied.
