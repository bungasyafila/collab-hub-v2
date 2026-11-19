const menuButton = document.querySelector("[data-menu-toggle]");
const sidebar = document.querySelector(".sidebar");
const main = document.querySelector(".main");
const searchForm = document.querySelector("[data-search-form]");
const searchInput = document.querySelector("[data-search-input]");
const toast = document.querySelector("[data-toast]");
let toastTimer;

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("visible"), 2600);
}

function setMenuOpen(open) {
  const wasOpen = menuButton.getAttribute("aria-expanded") === "true";
  const isMobile = matchMedia("(max-width: 940px)").matches;
  document.body.classList.toggle("menu-open", open);
  menuButton.setAttribute("aria-expanded", String(open));
  menuButton.setAttribute("aria-label", open ? "Tutup navigasi" : "Buka navigasi");
  sidebar.toggleAttribute("inert", isMobile && !open);
  sidebar.setAttribute("aria-hidden", String(isMobile && !open));
  main.toggleAttribute("inert", isMobile && open);
  main.setAttribute("aria-hidden", String(isMobile && open));
  if (open) sidebar.querySelector("a").focus();
  else if (wasOpen) menuButton.focus();
}

setMenuOpen(false);

menuButton.addEventListener("click", () => setMenuOpen(menuButton.getAttribute("aria-expanded") !== "true"));
document.querySelector("[data-menu-close]").addEventListener("click", () => setMenuOpen(false));
document.querySelectorAll(".sidebar a").forEach(link => link.addEventListener("click", () => {
  if (matchMedia("(max-width: 940px)").matches) setMenuOpen(false);
}));

document.querySelector("[data-search-toggle]").addEventListener("click", () => {
  searchForm.classList.toggle("open");
  if (searchForm.classList.contains("open")) searchInput.focus();
  else searchInput.value = "";
  searchInput.dispatchEvent(new Event("input"));
});
searchForm.addEventListener("submit", event => event.preventDefault());
searchInput.addEventListener("input", () => {
  const query = searchInput.value.trim().toLocaleLowerCase("id");
  document.querySelectorAll(".searchable").forEach(item => {
    item.hidden = Boolean(query) && !item.dataset.search.toLocaleLowerCase("id").includes(query);
  });
});

const periods = {
  7: { total: "64", labels: ["13 Nov", "14 Nov", "15 Nov", "16 Nov", "17 Nov", "18 Nov", "19 Nov"], line: "M0 131 C40 120 55 139 95 110 S150 125 192 98 S250 109 300 77 S360 92 407 61 S470 75 520 49 S590 57 640 31 S675 38 700 15" },
  30: { total: "248", labels: ["20 Okt", "25 Okt", "30 Okt", "04 Nov", "09 Nov", "14 Nov", "19 Nov"], line: "M0 139 C35 131 44 143 78 121 S120 132 150 104 S195 117 224 94 S272 101 300 78 S343 91 376 63 S420 81 450 70 S499 81 526 49 S565 62 595 38 S653 44 700 13" },
  90: { total: "731", labels: ["21 Agt", "05 Sep", "20 Sep", "05 Okt", "20 Okt", "04 Nov", "19 Nov"], line: "M0 151 C40 147 51 125 97 137 S150 103 200 119 S258 86 310 101 S363 79 411 83 S464 55 510 72 S568 43 610 57 S666 27 700 14" }
};

document.querySelectorAll("[data-period]").forEach(button => button.addEventListener("click", () => {
  const data = periods[button.dataset.period];
  document.querySelectorAll("[data-period]").forEach(item => {
    const selected = item === button;
    item.classList.toggle("selected", selected);
    item.setAttribute("aria-pressed", String(selected));
  });
  document.querySelector("[data-total]").textContent = data.total;
  document.querySelector("[data-line]").setAttribute("d", data.line);
  document.querySelector("[data-area]").setAttribute("d", `${data.line} V170 H0Z`);
  document.querySelector("[data-labels]").innerHTML = data.labels.map(label => `<span>${label}</span>`).join("");
}));

document.querySelectorAll("[data-toast]").forEach(button => button.addEventListener("click", () => showToast(button.dataset.toast)));
document.addEventListener("keydown", event => {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    searchForm.classList.add("open");
    searchInput.focus();
  }
  if (event.key === "Escape") {
    if (document.body.classList.contains("menu-open")) setMenuOpen(false);
    if (searchForm.classList.contains("open")) {
      searchForm.classList.remove("open");
      searchInput.value = "";
      searchInput.dispatchEvent(new Event("input"));
    }
  }
});
window.addEventListener("resize", () => {
  if (!matchMedia("(max-width: 940px)").matches && document.body.classList.contains("menu-open")) setMenuOpen(false);
  else setMenuOpen(document.body.classList.contains("menu-open"));
});
