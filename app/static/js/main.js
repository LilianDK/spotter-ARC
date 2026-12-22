// Einstieg: Bereiche verdrahten und Daten laden
import { $, showError } from "./dom.js";
import { initAdmin, renderAdmin } from "./admin.js";
import { api } from "./api.js";
import { closeDetail, initDetail, openTender } from "./detail.js";
import { state } from "./state.js";
import { initTable, renderTable } from "./table.js";

function showView() {
  const admin = location.hash === "#admin";
  $("view-admin").hidden = !admin;
  $("view-tenders").hidden = admin;
  document.querySelectorAll(".nav a").forEach((a) => {
    if ((a.hash === "#admin") === admin) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
}

async function removeExamples() {
  try {
    await api.removeExamples();
    state.tenders = state.tenders.filter((t) => !t.example);
    if (state.tenders.some((t) => t.id === state.selectedId)) renderTable(); else closeDetail();
  } catch (err) { showError("list-msg", err); }
}

async function load() {
  try {
    const [health, tenders, departments, fields, users] = await Promise.all(
      [api.health(), api.list(), api.listDepartments(), api.listFields(), api.listUsers()]);
    $("version").textContent = `v${health.version}${health.build ? ` · ${health.build}` : ""}`;
    Object.assign(state, { tenders, departments, fields, users });
    renderAdmin();
    renderTable();
  } catch (err) { showError("list-msg", err); }
}

initTable(openTender);
initDetail();
initAdmin();
$("remove-examples").addEventListener("click", removeExamples);
addEventListener("hashchange", () => { closeDetail(); showView(); scrollTo(0, 0); });
showView();
load();
