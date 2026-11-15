/* ==========================================================================
   COLLAB HUB v2 — APP UX ENHANCEMENTS
   Lightweight, framework-free interactions
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
  // Closeable alert messages
  document.querySelectorAll(".alert-message").forEach(alert => {
    alert.addEventListener("click", (e) => {
      if (e.target.closest(".close-alert") || e.target.classList.contains("alert-message")) {
        alert.style.transition = "opacity 200ms ease, transform 200ms ease";
        alert.style.opacity = "0";
        alert.style.transform = "translateY(-4px)";
        setTimeout(() => alert.remove(), 210);
      }
    });
  });

  // Client-side quick filter tabs
  document.querySelectorAll("[data-filter-group]").forEach(group => {
    const filterKey = group.dataset.filterGroup;
    const targets = document.querySelectorAll(`[data-filter-item="${filterKey}"]`);
    group.querySelectorAll("[data-filter-value]").forEach(btn => {
      btn.addEventListener("click", () => {
        group.querySelectorAll("[data-filter-value]").forEach(b => b.classList.remove("active"));
        btn.classList.add("active");
        const val = btn.dataset.filterValue;
        targets.forEach(item => {
          if (val === "all" || item.dataset.category === val) {
            item.style.display = "";
          } else {
            item.style.display = "none";
          }
        });
      });
    });
  });
});

