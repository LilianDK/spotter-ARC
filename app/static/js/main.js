// Einstieg: Bereiche verdrahten, anmelden und Daten laden
import { $, settings, showError } from "./dom.js";
import { renderAnalysis } from "./analysis.js";
import { initAdmin, renderAdmin, showAdminTab } from "./admin.js";
import { api, whenLoggedOut } from "./api.js";
import { closeDetail, initDetail, openTender, renderRights } from "./detail.js";
import { initImport } from "./import.js";
import { initLogin, showLogin } from "./login.js";
import { state } from "./state.js";
import { initTable, renderTable } from "./table.js";

function showView() {
  const tab = location.hash.match(/^#admin(-felder|-nutzer|-ampel)?$/);
  const admin = Boolean(tab);
  if (admin) showAdminTab(tab[1] || "-abteilungen");
  $("view-admin").hidden = !admin;
  $("view-tenders").hidden = admin;
  document.querySelectorAll('#nav a[href^="#"]').forEach((a) => {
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

/** Ausschreibung aus der Adresse öffnen, z. B. #ausschreibung-123. */
function openLinked() {
  const id = decodeURIComponent(location.hash.match(/^#ausschreibung-(.+)$/)?.[1] ?? "");
  if (state.tenders.some((t) => t.id === id)) openTender(id);
}

/** Nach der Rückkehr zur Seite Ampeln und laufende Auswertungen erneuern. Offene Eingaben bleiben stehen. */
async function refresh() {
  if (document.hidden || !state.userId || !$("view-login").hidden) return;
  try {
    const [tenders, risk] = await Promise.all([api.list(), api.overviewState()]);
    Object.assign(state, { tenders, ...risk });
    renderTable();
    renderAnalysis();
  } catch { /* der nächste Aufruf meldet den Fehler */ }
}

/** Daten laden und zeigen. Ohne Anmeldung erscheint stattdessen das Anmeldeformular. */
async function start() {
  try {
    state.userId = null;
    const [users, tenders, departments, fields, risk] = await Promise.all([
      api.listUsers(), api.list(), api.listDepartments(), api.listFields(), api.overviewState()]);
    const [me] = users;   // der Admin steht vorn, alle anderen sehen nur sich selbst
    const admin = me.right === "admin";
    Object.assign(state, { users, tenders, departments, fields, ...risk, userId: admin ? settings.get("test-user", me.id) : me.id });
    $("nav").hidden = $("account").hidden = false;
    $("user-switch").hidden = !admin;
    $("account-name").textContent = me.name;
    $("view-login").hidden = true;
    renderAdmin();
    renderRights();
    closeDetail();
    showView();
    openLinked();
  } catch (err) {
    if ($("view-login").hidden) {
      showView();
      showError("list-msg", err);
    }
  }
}

async function showVersion() {
  const { version, build, login } = await api.health();
  document.body.classList.toggle("no-login", !login);
  $("version").textContent = `v${version}${build ? ` · ${build}` : ""}`;
}

whenLoggedOut(showLogin);
initLogin(start);
initTable(openTender);
initDetail();
initImport();
initAdmin();
$("remove-examples").addEventListener("click", removeExamples);
addEventListener("hashchange", () => {
  if (!$("view-login").hidden) return;
  closeDetail();
  showView();
  openLinked();
  scrollTo(0, 0);
});
document.addEventListener("visibilitychange", refresh);
document.addEventListener("lang:change", () => { if ($("view-login").hidden && state.userId) { renderTable(); renderAnalysis(); } });   // Datum und Zahlen in der Schreibweise der Sprache
showVersion().catch(() => {});   // nur Anzeige
start();
