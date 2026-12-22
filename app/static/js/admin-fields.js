// Admin: eigene Felder ansehen, anlegen, ändern und löschen
import { $, confirmed, EMPTY, esc, optionsHtml } from "./dom.js";
import { api } from "./api.js";
import { currentUser, FIELD_TYPES, state, withItem, withoutId } from "./state.js";

const form = $("field-form");
const inputs = form.elements;
let editingId = null;   // Feld, das gerade geändert wird

const ACTIONS = '<button class="ghost" type="button" data-action="edit">Ändern</button>'
  + '<button class="ghost" type="button" data-action="remove">Löschen</button>';

const row = (f, actions) => `<tr data-id="${esc(f.id)}"><td><strong>${esc(f.name)}</strong></td><td>${FIELD_TYPES[f.type]}</td>
    <td>${f.type === "select" ? esc(f.options.join(", ")) : EMPTY}</td>
    <td>${f.in_table ? "Ja" : "Nein"}</td><td class="actions">${actions}</td></tr>`;

export function renderFields() {
  const { right } = currentUser();
  $("field-rows").innerHTML = state.fields.map((f) => row(f, right === "admin" ? ACTIONS : "")).join("");
  $("fields-empty").hidden = state.fields.length > 0;
  form.hidden = right === "sehen";
  $("fields-readonly").hidden = right !== "sehen";
}

const showOptions = () => { $("options-label").hidden = inputs.type.value !== "select"; };

/** Formular für ein vorhandenes Feld zeigen, mit null für ein neues. */
export function showFieldForm(f) {
  editingId = f?.id ?? null;
  inputs.name.value = f?.name ?? "";
  inputs.type.value = f?.type ?? "text";
  inputs.type.disabled = Boolean(f);   // vorhandene Werte sollen zum Typ passen
  inputs.options.value = f?.options.join(", ") ?? "";
  inputs.in_table.checked = f?.in_table ?? true;
  showOptions();
  $("field-cancel").hidden = !f;
  form.querySelector("[type=submit]").textContent = f ? "Feld speichern" : "Feld anlegen";
}

async function save() {
  const data = { name: inputs.name.value.trim(), type: inputs.type.value, options: inputs.options.value.split(","), in_table: inputs.in_table.checked };
  if (!data.name) throw new Error("Bitte einen Namen eintragen.");
  state.fields = withItem(state.fields, editingId ? await api.updateField(editingId, data) : await api.createField(data));
  showFieldForm(null);
}

async function remove(id) {
  await api.removeField(id);
  state.fields = withoutId(state.fields, id);
  state.tenders.forEach((t) => { delete t.custom[id]; });
  if (editingId === id) showFieldForm(null);
}

export function initFields(run) {
  inputs.type.innerHTML = optionsHtml(Object.entries(FIELD_TYPES));
  inputs.type.addEventListener("change", showOptions);
  $("field-cancel").addEventListener("click", () => showFieldForm(null));
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    run("field-msg", save, "Gespeichert.");
  });
  $("field-rows").addEventListener("click", (e) => {
    const button = e.target.closest("[data-action]");
    if (!button) return;
    const { id } = button.closest("tr").dataset;
    if (button.dataset.action === "edit") {
      showFieldForm(state.fields.find((f) => f.id === id));
      inputs.name.focus();
    } else if (confirmed(button, "Feld und alle Werte löschen?")) {
      run("field-msg", () => remove(id), "Feld gelöscht.");
    }
  });
}
