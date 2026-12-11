/**
 * ==============================================================================
 * Agrisense AI — Theme Manager (Light: Pure White / Dark: Matte Black)
 * ==============================================================================
 */
(function() {
  const STORAGE_KEY = "agrisense_theme";

  function getSavedTheme() {
    return localStorage.getItem(STORAGE_KEY);
  }

  function getSystemTheme() {
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  function applyTheme(theme, save = true) {
    const activeTheme = theme === "system" ? getSystemTheme() : theme;
    document.documentElement.setAttribute("data-theme", activeTheme);
    document.documentElement.style.colorScheme = activeTheme;

    if (save) {
      localStorage.setItem(STORAGE_KEY, theme);
    }

    // Update theme toggle buttons on page
    const toggleBtns = document.querySelectorAll(".btn-theme-toggle");
    toggleBtns.forEach((btn) => {
      btn.setAttribute("aria-pressed", activeTheme === "dark" ? "true" : "false");
      btn.setAttribute("title", activeTheme === "dark" ? "Switch to light theme" : "Switch to dark theme");
      btn.innerHTML = activeTheme === "dark"
        ? `<svg class="icon"><use href="#icon-sun"></use></svg>`
        : `<svg class="icon"><use href="#icon-moon"></use></svg>`;
    });

    // Notify listeners (e.g., Chart.js visualizer)
    window.dispatchEvent(new CustomEvent("themechange", { detail: { theme: activeTheme } }));
  }

  // Initial setup on script execution
  const urlParams = new URLSearchParams(window.location.search);
  const urlTheme = urlParams.get("theme");
  const currentTheme = urlTheme || getSavedTheme() || "system";
  applyTheme(currentTheme, false);

  // Expose on window
  window.ThemeManager = {
    get: () => document.documentElement.getAttribute("data-theme") || "light",
    set: (t) => applyTheme(t, true),
    toggle: () => {
      const current = document.documentElement.getAttribute("data-theme") || "light";
      const next = current === "dark" ? "light" : "dark";
      applyTheme(next, true);
    },
  };

  // Wire up DOM buttons once ready
  document.addEventListener("DOMContentLoaded", () => {
    const toggleBtns = document.querySelectorAll(".btn-theme-toggle");
    toggleBtns.forEach((btn) => {
      btn.addEventListener("click", () => window.ThemeManager.toggle());
    });

    // Sync button state immediately
    const active = document.documentElement.getAttribute("data-theme") || "light";
    toggleBtns.forEach((btn) => {
      btn.setAttribute("aria-pressed", active === "dark" ? "true" : "false");
      btn.innerHTML = active === "dark"
        ? `<svg class="icon"><use href="#icon-sun"></use></svg>`
        : `<svg class="icon"><use href="#icon-moon"></use></svg>`;
    });

    // Listen to OS system changes if set to system
    window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => {
      if (!getSavedTheme() || getSavedTheme() === "system") {
        applyTheme("system", false);
      }
    });
  });
})();
