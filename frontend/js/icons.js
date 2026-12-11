/**
 * ==============================================================================
 * Agrisense AI — Inline SVG Sprite Loader (1.5px stroke Lucide-style)
 * ==============================================================================
 */
(function() {
  const spriteSvg = `
    <svg xmlns="http://www.w3.org/2000/svg" style="display: none;">
      <defs>
        <!-- App Logo Leaf -->
        <g id="icon-logo">
          <path d="M12 2a10 10 0 0 1 10 10c0 5.523-4.477 10-10 10a10 10 0 0 1-10-10C2 6.477 6.477 2 12 2z" fill="none" stroke="currentColor" stroke-width="1.5"/>
          <path d="M12 7v10M8 12l4-4 4 4" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
        </g>

        <!-- Overview Grid -->
        <g id="icon-overview">
          <rect x="3" y="3" width="7" height="7" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.5"/>
          <rect x="14" y="3" width="7" height="7" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.5"/>
          <rect x="14" y="14" width="7" height="7" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.5"/>
          <rect x="3" y="14" width="7" height="7" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.5"/>
        </g>

        <!-- Aquaculture Wave -->
        <g id="icon-aquaculture">
          <path d="M2 12c2.5-2 5.5-2 8 0s5.5 2 8 0 5.5-2 8 0" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
          <path d="M2 17c2.5-2 5.5-2 8 0s5.5 2 8 0 5.5-2 8 0" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
        </g>

        <!-- Poultry Feather -->
        <g id="icon-poultry">
          <path d="M20.24 12.24a6 6 0 0 0-8.49-8.49L3 12.5V21h8.5l8.74-8.76z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
          <line x1="16" y1="8" x2="2" y2="22" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
        </g>

        <!-- Mushroom Sprout -->
        <g id="icon-mushroom">
          <path d="M12 3a9 9 0 0 0-9 9c0 1.5 2 2 4 2h10c2 0 4-.5 4-2a9 9 0 0 0-9-9z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>
          <path d="M10 14v5a2 2 0 0 0 4 0v-5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
        </g>

        <!-- Sun (Light Mode) -->
        <g id="icon-sun">
          <circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="1.5"/>
          <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
        </g>

        <!-- Moon (Dark Mode) -->
        <g id="icon-moon">
          <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
        </g>

        <!-- Refresh Rotate -->
        <g id="icon-refresh">
          <path d="M21 2v6h-6M3 12a9 9 0 0 1 15-6.7L21 8M3 22v-6h6M21 12a9 9 0 0 1-15 6.7L3 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
        </g>

        <!-- Table View -->
        <g id="icon-table">
          <rect x="3" y="3" width="18" height="18" rx="2" fill="none" stroke="currentColor" stroke-width="1.5"/>
          <line x1="3" y1="9" x2="21" y2="9" stroke="currentColor" stroke-width="1.5"/>
          <line x1="9" y1="21" x2="9" y2="9" stroke="currentColor" stroke-width="1.5"/>
        </g>

        <!-- Clock (Historical) -->
        <g id="icon-clock">
          <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.5"/>
          <polyline points="12 6 12 12 16 14" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
        </g>

        <!-- Alert Triangle -->
        <g id="icon-alert">
          <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
          <line x1="12" y1="9" x2="12" y2="13" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
          <line x1="12" y1="17" x2="12.01" y2="17" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        </g>

        <!-- Check Circle -->
        <g id="icon-check">
          <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.5"/>
          <polyline points="9 12 11.5 14.5 16 9.5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
        </g>

        <!-- Minus / Dash (Unavailable) -->
        <g id="icon-minus">
          <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.5" stroke-dasharray="3 3"/>
          <line x1="8" y1="12" x2="16" y2="12" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
        </g>

        <!-- Bell (Alerts) -->
        <g id="icon-bell">
          <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M13.73 21a2 2 0 0 1-3.46 0" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
        </g>

        <!-- Globe (External Weather) -->
        <g id="icon-globe">
          <circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.5"/>
          <line x1="3" y1="12" x2="21" y2="12" stroke="currentColor" stroke-width="1.5"/>
          <path d="M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18" fill="none" stroke="currentColor" stroke-width="1.5"/>
        </g>
      </defs>
    </svg>
  `;

  if (document.body) {
    document.body.insertAdjacentHTML("afterbegin", spriteSvg);
  } else {
    document.addEventListener("DOMContentLoaded", () => {
      document.body.insertAdjacentHTML("afterbegin", spriteSvg);
    });
  }
})();
