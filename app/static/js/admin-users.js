// Admin: Testnutzer anlegen, Rechte und Abteilung ändern, löschen
import { $, confirmed, esc, optionsHtml } from "./dom.js";
import { api } from "./api.js";
import { RIGHTS, state, withItem, withoutId } from "./state.js";

const form = $("user-form");

const departmentOptions = (selected) => optionsHtml([["", "Keine"], ...state.departments.map((d) => [d.id, d.name])], selected);

function row(u) {
  if (u.right === "admin") return `<tr><td><strong>${esc(u.name)}</strong></td><td>Alles</td><td>Beide</td><td data-password></td><td></td></tr>`;
  return `<tr data-id="${esc(u.id)}"><td><strong>${esc(u.name)}</strong></td>
    <td><select class="input compact" name="right" aria-label="Recht von ${esc(u.name)}">${optionsHtml(Object.entries(RIGHTS), u.right)}</select></td>
    <td><select class="input compact" name="department" aria-label="Abteilung von ${esc(u.name)}">${departmentOptions(u.department)}</select></td>
    <td data-password><input class="input compact" name="password" type="password" maxlength="200" autocomplete="new-password"
      placeholder="${u.has_password ? "gesetzt, neues eingeben" : "noch keins"}" aria-label="Neues Passwort für ${esc(u.name)}"></td>
    <td class="actions"><button class="ghost" type="button" data-action="remove">Löschen</button></td></tr>`;
}

export function renderUsers() {
  $("user-rows").innerHTML = state.users.map(row).join("");
  form.elements.department.innerHTML = departmentOptions(form.elements.department.value);
}

/** Leer heißt: kein neues Passwort. */
function checkedPassword(value) {
  if (value && value.trim().length < 10) throw new Error("Das Passwort braucht mindestens 10 Zeichen.");
  return value || null;
}

async function create() {
  const { name, right, department, password } = form.elements;
  if (!name.value.trim()) throw new Error("Bitte einen Namen eintragen.");
  const user = await api.createUser({ name: name.value.trim(), right: right.value, department: department.value || null,
    password: checkedPassword(password.value) });
  state.users = withItem(state.users, user);
  form.reset();
}

async function change(id, values) {
  checkedPassword(values.password);
  const { name, right, department } = state.users.find((u) => u.id === id);
  state.users = withItem(state.users, await api.updateUser(id, { name, right, department, ...values }));
}

async function remove(id) {
  await api.removeUser(id);
  state.users = withoutId(state.users, id);
}

export function initUsers(run) {
  form.elements.right.innerHTML = optionsHtml(Object.entries(RIGHTS));
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    run("user-msg", create, "Testnutzer angelegt.");
  });
  $("user-rows").addEventListener("change", ({ target }) => {
    const { id } = target.closest("tr").dataset;
    run("user-msg", () => change(id, { [target.name]: target.value || null }), "Gespeichert.");
  });
  $("user-rows").addEventListener("click", (e) => {
    const button = e.target.closest("[data-action]");
    if (!button || !confirmed(button, "Wirklich löschen?")) return;
    const { id } = button.closest("tr").dataset;
    run("user-msg", () => remove(id), "Testnutzer gelöscht.");
  });
}
