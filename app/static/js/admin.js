// Admin-Ansicht: Auswahl des Testnutzers und die drei Bereiche Abteilungen, Felder, Testnutzer
import { $, optionsHtml, settings, showError } from "./dom.js";
import { initDepartments, renderDepartments } from "./admin-departments.js";
import { initFields, renderFields, showFieldForm } from "./admin-fields.js";
import { initUsers, renderUsers } from "./admin-users.js";
import { currentUser, isAdmin, state } from "./state.js";
import { renderRights } from "./detail.js";
import { renderVotes } from "./votes.js";

const MESSAGES = ["department-msg", "field-msg", "user-msg"];

function render() {
  if (!currentUser()) state.userId = "admin";   // gewählter Testnutzer wurde gelöscht
  $("user").innerHTML = optionsHtml(state.users.map((u) => [u.id, u.name]), state.userId);
  $("departments-panel").hidden = !isAdmin();
  $("users-panel").hidden = !isAdmin();
  renderFields();
  renderUsers();
}

/** Alles neu zeichnen, auch die Eingaben der Abteilungsnamen (nicht gespeicherte Eingaben gehen dabei verloren). */
export function renderAdmin() {
  render();
  renderDepartments();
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

export function initAdmin() {
  $("user").addEventListener("change", switchUser);
  initDepartments(run);
  initFields(run);
  initUsers(run);
}
