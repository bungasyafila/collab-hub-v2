/* ==========================================================================
   COLLAB HUB v2 — APP UX ENHANCEMENTS
   Lightweight, framework-free interactions
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  // Closeable alert messages
  document.querySelectorAll(".alert-message").forEach(alert => {
    alert.addEventListener("click", (e) => {
      if (e.target.closest(".close-alert") || e.target.classList.contains("alert-message")) {
        if (alert.classList.contains("is-closing")) return;
        alert.classList.add("is-closing");
        setTimeout(() => alert.remove(), 220);
      }
    });
  });

  // Client-side quick filter tabs
  document.querySelectorAll("[data-filter-group]").forEach(group => {
    const filterKey = group.dataset.filterGroup;
    const targets = document.querySelectorAll(`[data-filter-item="${filterKey}"]`);
    const hideTimers = new WeakMap();
    const filterDuration = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 150;
    group.querySelectorAll("[data-filter-value]").forEach(btn => {
      btn.addEventListener("click", () => {
        group.querySelectorAll("[data-filter-value]").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        const val = btn.dataset.filterValue;
        targets.forEach(item => {
          const matches = val === "all" || item.dataset.category === val;
          clearTimeout(hideTimers.get(item));
          if (matches) {
            item.style.display = "";
            requestAnimationFrame(() => item.classList.remove("filter-motion-hidden"));
          } else {
            item.classList.add("filter-motion-hidden");
            hideTimers.set(item, setTimeout(() => { item.style.display = "none"; }, filterDuration));
          }
        });
      });
    });
  });

  const landingVisual = document.querySelector(".landing-visual");
  const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  if (landingVisual && !prefersReducedMotion && finePointer) {
    let pointer = null;
    let frame = 0;
    const resetParallax = () => {
      pointer = null;
      if (frame) cancelAnimationFrame(frame);
      frame = 0;
      landingVisual.style.setProperty("--parallax-x", "0px");
      landingVisual.style.setProperty("--parallax-y", "0px");
    };
    landingVisual.addEventListener("pointermove", event => {
      pointer = event;
      if (frame) return;
      frame = requestAnimationFrame(() => {
        frame = 0;
        if (!pointer) return;
        const bounds = landingVisual.getBoundingClientRect();
        const offsetX = (pointer.clientX - bounds.left) / bounds.width - 0.5;
        const offsetY = (pointer.clientY - bounds.top) / bounds.height - 0.5;
        landingVisual.style.setProperty("--parallax-x", `${(offsetX * 6).toFixed(2)}px`);
        landingVisual.style.setProperty("--parallax-y", `${(offsetY * 6).toFixed(2)}px`);
      });
    });
    landingVisual.addEventListener("pointerleave", resetParallax);
  }
});

