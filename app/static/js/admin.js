// Admin-Ansicht: Auswahl des Testnutzers und die Bereiche Abteilungen, Felder, Testnutzer und Risiko-Ampel
import { $, optionsHtml, settings, showError } from "./dom.js";
import { initDepartments, renderDepartments } from "./admin-departments.js";
import { initFields, renderFields, showFieldForm } from "./admin-fields.js";
import { initRisk, renderRisk } from "./admin-risk.js";
import { initUsers, renderUsers } from "./admin-users.js";
import { currentUser, isAdmin, state } from "./state.js";
import { renderRights } from "./detail.js";
import { renderVotes } from "./votes.js";

const MESSAGES = ["department-msg", "field-msg", "user-msg"];

function render() {
  if (!currentUser()) state.userId = "admin";   // gewählter Testnutzer wurde gelöscht
  $("user").innerHTML = optionsHtml(state.users.map((u) => [u.id, u.name]), state.userId);
  $("departments-form-panel").hidden = !isAdmin();
  $("departments-readonly").hidden = $("users-readonly").hidden = isAdmin();
  $("users-panel").hidden = !isAdmin();
  renderFields();
  renderUsers();
}

/** Alles neu zeichnen, auch die Eingaben der Abteilungsnamen (nicht gespeicherte Eingaben gehen dabei verloren). */
export function renderAdmin() {
  render();
  renderDepartments();
  renderRisk().catch((err) => showError("risk-msg", err));
}

/** Aktion eines Bereichs ausführen, danach neu zeichnen und das Ergebnis im Meldungsfeld zeigen. */
async function run(messageId, action, done) {
  try {
    await action();
    render();
    $(messageId).textContent = done;
  } catch (err) {
    render();
    showError(messageId, err);
  }
}

function switchUser(e) {
  state.userId = e.target.value;
  settings.set("test-user", state.userId);
  MESSAGES.forEach((id) => { $(id).textContent = ""; });
  showFieldForm(null);
  renderAdmin();
  renderVotes();
  renderRights();
}

/** Reiter zur Adresse zeigen, z. B. #admin-ampel. */
export function showAdminTab(hash) {
  document.querySelectorAll("[data-admin-tab]").forEach((section) => { section.hidden = section.id !== `tab${hash}`; });
  document.querySelectorAll("#admin-tabs a").forEach((a) => {
    if (a.hash === `#admin${hash}` || (a.hash === "#admin" && hash === "-abteilungen")) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
}

export function initAdmin() {
  $("user").addEventListener("change", switchUser);
  initDepartments(run);
  initFields(run);
  initUsers(run);
  initRisk();
}
