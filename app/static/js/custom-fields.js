// Eingaben für die eigenen Felder in den Details
import { $, esc, optionsHtml } from "./dom.js";
import { state } from "./state.js";

function inputHtml(f, value) {
  const attrs = `data-field="${esc(f.id)}" class="input"`;
  const select = (pairs) => `<select ${attrs}>${optionsHtml([["", "–"], ...pairs], value)}</select>`;
  if (f.type === "boolean") return select([["true", "Ja"], ["false", "Nein"]]);
  if (f.type === "select") {
    const options = value && !f.options.includes(value) ? [value, ...f.options] : f.options;   // entfernte Option bleibt sichtbar
    return select(options.map((o) => [o, o]));
  }
  return `<input ${attrs} type="${f.type}"${f.type === "number" ? ' step="any"' : ""} maxlength="2000" value="${esc(value)}">`;
}

export function renderCustomInputs(values = {}) {
  $("custom-inputs").hidden = !state.fields.length;
  $("custom-inputs").innerHTML = state.fields.map((f) => `<label>${esc(f.name)} ${inputHtml(f, values[f.id])}</label>`).join("");
}

function parse(type, raw) {
  if (type === "number") return Number(raw);
  return type === "boolean" ? raw === "true" : raw;
}

export function readCustomInputs() {
  const values = {};
  for (const f of state.fields) {
    const input = $("custom-inputs").querySelector(`[data-field="${CSS.escape(f.id)}"]`);
    if (!input) continue;   // Feld kam erst nach dem Öffnen dazu
    if (input.validity.badInput) throw new Error(`„${f.name}“ ist nicht richtig ausgefüllt.`);
    const raw = input.value.trim();
    if (raw) values[f.id] = parse(f.type, raw);
  }
  return values;
}
