// Einstieg: Bereiche verdrahten, anmelden und Daten laden
import { $, settings, showError } from "./dom.js";
import { initAdmin, renderAdmin } from "./admin.js";
import { api, whenLoggedOut } from "./api.js";
import { closeDetail, initDetail, openTender, renderRights } from "./detail.js";
import { initLogin, showLogin } from "./login.js";
import { state } from "./state.js";
import { initTable, renderTable } from "./table.js";

function showView() {
  const admin = location.hash === "#admin";
  $("view-admin").hidden = !admin;
  $("view-tenders").hidden = admin;
  document.querySelectorAll('.nav a[href^="#"]').forEach((a) => {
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

/** Daten laden und zeigen. Ohne Anmeldung erscheint stattdessen das Anmeldeformular. */
async function start() {
  try {
    state.userId = null;
    const [users, tenders, departments, fields] = await Promise.all([api.listUsers(), api.list(), api.listDepartments(), api.listFields()]);
    const [me] = users;   // der Admin steht vorn, alle anderen sehen nur sich selbst
    const admin = me.right === "admin";
    Object.assign(state, { users, tenders, departments, fields, userId: admin ? settings.get("test-user", me.id) : me.id });
    $("nav").hidden = $("account").hidden = false;
    $("user-switch").hidden = !admin;
    $("account-name").textContent = me.name;
    $("view-login").hidden = true;
    renderAdmin();
    renderRights();
    closeDetail();
    showView();
  } catch (err) {
    if ($("view-login").hidden) {
      showView();
      showError("list-msg", err);
    }
  }
}

async function showVersion() {
  const { version, build } = await api.health();
  $("version").textContent = `v${version}${build ? ` · ${build}` : ""}`;
}

whenLoggedOut(showLogin);
initLogin(start);
initTable(openTender);
initDetail();
initAdmin();
$("remove-examples").addEventListener("click", removeExamples);
addEventListener("hashchange", () => {
  if (!$("view-login").hidden) return;
  closeDetail();
  showView();
  scrollTo(0, 0);
});
showVersion().catch(() => {});   // nur Anzeige
start();
