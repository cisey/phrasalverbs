/* Shared theme handler for the generated Pages site (no Hugo source in this repository). */
(() => {
    "use strict";
    const root = document.documentElement;
    const button = document.getElementById("theme-toggle");
    if (!button) return;
    const key = "pref-theme";
    let saved = null;
    try { saved = localStorage.getItem(key); } catch (_) {}
    const system = window.matchMedia("(prefers-color-scheme: dark)");
    let chosen = saved === "dark" || saved === "light" ? saved : null;
    function apply(value) {
        root.dataset.theme = value;
        const dark = value === "dark";
        button.setAttribute("aria-pressed", String(dark));
        button.setAttribute("aria-label", dark ? "Açık temaya geç" : "Koyu temaya geç");
        button.title = dark ? "Açık temaya geç (Alt + T)" : "Koyu temaya geç (Alt + T)";
    }
    apply(chosen || (system.matches ? "dark" : "light"));
    button.addEventListener("click", () => {
        chosen = root.dataset.theme === "dark" ? "light" : "dark";
        apply(chosen);
        try { localStorage.setItem(key, chosen); } catch (_) {}
    });
    if (system.addEventListener) system.addEventListener("change", e => {
        if (!chosen) apply(e.matches ? "dark" : "light");
    });
    window.addEventListener("storage", e => {
        if (e.key !== key) return;
        chosen = e.newValue === "dark" || e.newValue === "light" ? e.newValue : null;
        apply(chosen || (system.matches ? "dark" : "light"));
    });
})();
