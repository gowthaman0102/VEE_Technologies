# Accessibility

Reader, confirmation and risk drilldown use focus containment, focus restoration and scroll locking. Browser regression checks cover keyboard opening and dismissal, history actions, confirmation focus and forced-colors range focus. The article insight uses a native details disclosure. The signal chart exposes focusable data points. OS reduced motion overrides decorative effects.

Full screen-reader, contrast and automated accessibility certification remain outstanding. Physical mobile hardware, Firefox and WebKit were not verified in this run.

The mobile drawer now uses the shared keyboard focus trap, restores focus on dismissal and exposes dialog semantics. The desktop collapse button exposes its accessible name and expanded state. These changes still need assistive-technology verification.

Chrome exercised the desktop navigation toggle with Enter and verified mobile drawer initial focus and focus restoration after Escape. The [motion checks](motion-modes.json) covered the OS override at both widths. Full assistive technology and visual contrast checks remain open.
