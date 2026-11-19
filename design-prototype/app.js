const menuToggle = document.querySelector("[data-menu-toggle]");
const sidebarBackdrop = document.querySelector("[data-close-sidebar]");
const mainArea = document.querySelector(".main-area");
const searchForm = document.querySelector("[data-search-form]");
const searchToggle = document.querySelector("[data-search-toggle]");
const searchInput = document.querySelector("[data-search-input]");
const projectDialog = document.querySelector("[data-project-dialog]");
const projectForm = document.querySelector("[data-project-form]");
const toast = document.querySelector("[data-toast]");
let toastTimer;

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("is-visible");
  window.clearTimeout(toastTimer);
  toastTimer = window.setTimeout(() => toast.classList.remove("is-visible"), 3000);
}

function setMenuOpen(open) {
  const wasOpen = menuToggle.getAttribute("aria-expanded") === "true";
  const isMobile = window.matchMedia("(max-width: 960px)").matches;
  const lockMain = open && isMobile;
  document.body.classList.toggle("menu-open", open);
  mainArea.toggleAttribute("inert", lockMain);
  if (lockMain) mainArea.setAttribute("aria-hidden", "true");
  else mainArea.removeAttribute("aria-hidden");
  menuToggle.setAttribute("aria-expanded", String(open));
  menuToggle.setAttribute("aria-label", open ? "Tutup menu navigasi" : "Buka menu navigasi");
  if (open && isMobile) document.querySelector(".sidebar .nav-link").focus();
  else if (wasOpen && isMobile) menuToggle.focus();
}

menuToggle.addEventListener("click", () => setMenuOpen(menuToggle.getAttribute("aria-expanded") !== "true"));
sidebarBackdrop.addEventListener("click", () => setMenuOpen(false));
document.querySelectorAll(".sidebar a").forEach(link => link.addEventListener("click", () => setMenuOpen(false)));

function setSearchOpen(open) {
  searchForm.classList.toggle("is-open", open);
  document.body.classList.toggle("search-open", open && window.matchMedia("(max-width: 560px)").matches);
  if (open) searchInput.focus();
  else searchInput.value = "";
  searchInput.dispatchEvent(new Event("input"));
}

searchToggle.addEventListener("click", () => setSearchOpen(!searchForm.classList.contains("is-open")));
searchForm.addEventListener("submit", event => event.preventDefault());
searchInput.addEventListener("input", () => {
  const query = searchInput.value.trim().toLocaleLowerCase("id");
  document.querySelectorAll(".searchable-item").forEach(item => {
    item.hidden = Boolean(query) && !item.dataset.searchText.toLocaleLowerCase("id").includes(query);
  });
  document.querySelectorAll("[data-search-empty]").forEach(empty => {
    const section = empty.closest("section");
    const items = [...section.querySelectorAll(".searchable-item")];
    empty.hidden = !query || items.some(item => !item.hidden);
  });
});

const chartPeriods = {
  7: { total: "64", labels: ["12 Nov", "13 Nov", "14 Nov", "15 Nov", "16 Nov", "17 Nov", "18 Nov"], line: "M0 130 C38 125 47 137 88 111 S140 122 188 96 S239 103 288 84 S339 91 389 66 S439 87 490 57 S540 66 591 39 S650 50 720 18" },
  30: { total: "248", labels: ["20 Okt", "25 Okt", "30 Okt", "04 Nov", "09 Nov", "14 Nov", "18 Nov"], line: "M0 143 C30 135 40 145 64 127 S105 132 128 110 S167 125 192 95 S230 113 258 85 S300 97 326 76 S367 91 392 61 S432 80 455 69 S496 77 521 48 S562 66 586 39 S624 54 649 30 S690 37 720 17" },
  90: { total: "731", labels: ["21 Agt", "05 Sep", "20 Sep", "05 Okt", "20 Okt", "04 Nov", "18 Nov"], line: "M0 155 C34 151 48 125 83 137 S128 109 164 119 S206 91 245 105 S291 84 329 90 S376 62 414 78 S459 54 493 67 S538 38 578 52 S627 28 661 38 S694 22 720 13" }
};

document.querySelectorAll("[data-period]").forEach(button => {
  button.addEventListener("click", () => {
    const data = chartPeriods[button.dataset.period];
    document.querySelectorAll("[data-period]").forEach(periodButton => {
      const selected = periodButton === button;
      periodButton.classList.toggle("is-selected", selected);
      periodButton.setAttribute("aria-pressed", String(selected));
    });
    document.querySelector("[data-chart-total]").textContent = data.total;
    document.querySelector("[data-chart-line]").setAttribute("d", data.line);
    document.querySelector("[data-chart-area]").setAttribute("d", `${data.line} V190 H0Z`);
    document.querySelector("[data-chart-labels]").innerHTML = data.labels.map(label => `<span>${label}</span>`).join("");
    document.querySelector("#chart-title").textContent = `Aktivitas kolaborasi selama ${button.dataset.period} hari`;
  });
});

document.querySelectorAll("[data-open-dialog]").forEach(button => button.addEventListener("click", () => projectDialog.showModal()));
document.querySelectorAll("[data-close-dialog]").forEach(button => button.addEventListener("click", () => projectDialog.close()));
projectForm.addEventListener("submit", event => {
  event.preventDefault();
  const projectName = new FormData(projectForm).get("project-name").trim();
  projectDialog.close();
  projectForm.reset();
  showToast(`“${projectName}” tersimpan sebagai simulasi prototype.`);
});
projectDialog.addEventListener("click", event => {
  if (event.target === projectDialog) projectDialog.close();
});

document.querySelectorAll("[data-prototype-nav], .profile-more, .more-button").forEach(button => {
  button.addEventListener("click", () => showToast("Halaman ini di luar cakupan prototype beranda."));
});

document.addEventListener("keydown", event => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    if (window.matchMedia("(max-width: 560px)").matches) setSearchOpen(true);
    searchInput.focus();
  }
  if (event.key === "Escape") {
    setMenuOpen(false);
    if (searchForm.classList.contains("is-open") && !projectDialog.open) {
      setSearchOpen(false);
    }
  }
});

window.addEventListener("resize", () => {
  if (!window.matchMedia("(max-width: 960px)").matches) setMenuOpen(false);
});
