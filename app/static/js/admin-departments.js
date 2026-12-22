// Admin: Klarnamen der zwei Abteilungen
import { $, esc } from "./dom.js";
import { api } from "./api.js";
import { state, withItem } from "./state.js";

export function renderDepartments() {
  $("department-inputs").innerHTML = state.departments.map((d, i) =>
    `<label>Abteilung ${i + 1} <input class="input" maxlength="60" data-id="${esc(d.id)}" value="${esc(d.name)}"></label>`).join("");
}

async function saveNames() {
  const names = [...$("department-inputs").querySelectorAll("input")].map((input) => [input.dataset.id, input.value.trim()]);
  if (names.some(([, name]) => !name)) throw new Error("Bitte beiden Abteilungen einen Namen geben.");
  for (const [id, name] of names) {
    if (state.departments.find((d) => d.id === id).name === name) continue;
    state.departments = withItem(state.departments, await api.renameDepartment(id, name));
  }
}

export function initDepartments(run) {
  $("department-form").addEventListener("submit", (e) => {
    e.preventDefault();
    run("department-msg", saveNames, "Namen gespeichert.");
  });
}
