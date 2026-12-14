/* ==========================================================================
   COLLAB HUB v2 — APP UX ENHANCEMENTS
   Lightweight, framework-free interactions
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  const appShell = document.querySelector(".app-shell:not(.public-shell)");
  const sidebarToggle = document.querySelector(".sidebar-toggle");
  const sidebarScrim = document.querySelector(".sidebar-scrim");
  const sidebar = document.querySelector("#app-sidebar");
  if (appShell && sidebarToggle && sidebar && sidebarScrim) {
    const syncVisibilityToggle = () => {
      const hidden = appShell.classList.contains("sidebar-hidden");
      sidebar.inert = hidden;
      sidebar.setAttribute("aria-hidden", String(hidden));
      sidebarToggle.setAttribute("aria-expanded", String(!hidden));
      sidebarToggle.setAttribute("aria-label", hidden ? "Tampilkan sidebar" : "Sembunyikan sidebar");
      sidebarToggle.title = hidden ? "Tampilkan sidebar" : "Sembunyikan sidebar";
      const icon = sidebarToggle.querySelector(".material-symbols-outlined");
      if (icon) icon.textContent = hidden ? "left_panel_open" : "left_panel_close";
    };
    try {
      localStorage.removeItem("collab-hub-sidebar-collapsed");
      if (localStorage.getItem("collab-hub-sidebar-hidden") === "true") {
        appShell.classList.add("sidebar-hidden");
      }
    } catch (_) { /* Sidebar remains usable when storage is unavailable. */ }
    syncVisibilityToggle();
    if (window.matchMedia("(max-width: 900px)").matches) {
      sidebarToggle.setAttribute("aria-expanded", "false");
      sidebarToggle.setAttribute("aria-label", "Buka navigasi");
      sidebarToggle.title = "Buka navigasi";
      const icon = sidebarToggle.querySelector(".material-symbols-outlined");
      if (icon) icon.textContent = "menu";
    }
    sidebar.querySelectorAll(".nav-item").forEach(item => {
      const label = item.querySelector("span:not(.material-symbols-outlined)")?.textContent.trim();
      if (label) item.title = label;
    });
    const closeMobileSidebar = () => {
      appShell.classList.remove("sidebar-mobile-open");
      sidebarScrim.hidden = true;
      sidebar.inert = true;
      sidebar.setAttribute("aria-hidden", "true");
      sidebarToggle.setAttribute("aria-expanded", "false");
      sidebarToggle.setAttribute("aria-label", "Buka navigasi");
      sidebarToggle.title = "Buka navigasi";
      const icon = sidebarToggle.querySelector(".material-symbols-outlined");
      if (icon) icon.textContent = "menu";
    };
    sidebarToggle.addEventListener("click", () => {
      if (window.matchMedia("(max-width: 900px)").matches) {
      sidebar.inert = true;
      sidebar.setAttribute("aria-hidden", "true");
        const open = appShell.classList.toggle("sidebar-mobile-open");
        sidebarScrim.hidden = !open;
        sidebar.inert = !open;
        sidebar.setAttribute("aria-hidden", String(!open));
        sidebarToggle.setAttribute("aria-expanded", String(open));
        sidebarToggle.setAttribute("aria-label", open ? "Tutup navigasi" : "Buka navigasi");
        sidebarToggle.title = open ? "Tutup navigasi" : "Buka navigasi";
        const icon = sidebarToggle.querySelector(".material-symbols-outlined");
        if (icon) icon.textContent = open ? "close" : "menu";
        if (open) sidebar.querySelector("a")?.focus();
      } else {
        const hidden = appShell.classList.toggle("sidebar-hidden");
        syncVisibilityToggle();
        try { localStorage.setItem("collab-hub-sidebar-hidden", String(hidden)); } catch (_) { /* Ignore unavailable storage. */ }
      }
    });
    sidebarScrim.addEventListener("click", () => {
      closeMobileSidebar();
      sidebarToggle.focus();
    });
    document.addEventListener("keydown", event => {
      if (event.key === "Escape" && appShell.classList.contains("sidebar-mobile-open")) {
        closeMobileSidebar();
        sidebarToggle.focus();
      }
    });
    window.addEventListener("resize", () => {
      if (!window.matchMedia("(max-width: 900px)").matches) {
        closeMobileSidebar();
        syncVisibilityToggle();
      }
    });
  }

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

