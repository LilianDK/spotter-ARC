// Admin: Regeln der Risiko-Ampel. Ansehen darf sie jeder, ändern nur der Admin.
import { $, confirmed, esc, optionsHtml, showError } from "./dom.js";
import { api } from "./api.js";
import { LEVELS, lightHtml } from "./risk.js";
import { isAdmin, state } from "./state.js";
import { renderTable } from "./table.js";

const TOPIC_LEVELS = { hoch: "Immer rot", mittel: "Mindestens gelb" };
const NUMBERS = ["red_high", "red_medium", "yellow_medium"];
const form = $("risk-form");
let standard = null;
let timer = null;
let latest = 0;   // nur die Antwort auf die letzte Vorschau zeigen

const topicRow = ({ name, level }) => `<tr><td><input class="input" data-topic maxlength="200" value="${esc(name)}" aria-label="Thema"></td>
  <td><select class="input" data-level aria-label="Ampel">${optionsHtml(Object.entries(TOPIC_LEVELS), level)}</select></td>
  <td class="actions"><button class="ghost" type="button" data-remove>Entfernen</button></td></tr>`;

function fill(rules) {
  Object.keys(LEVELS).forEach((level) => { form.elements[level].value = rules.definitions[level]; });
  NUMBERS.forEach((name) => { form.elements[name].value = rules[name]; });
  $("topic-rows").innerHTML = rules.topics.map(topicRow).join("");
}

function read() {
  const names = { hoch: "Hoch", mittel: "Mittel", niedrig: "Niedrig" };
  const definitions = Object.fromEntries(Object.keys(LEVELS).map((level) => [level, form.elements[level].value.trim()]));
  const empty = Object.keys(LEVELS).find((level) => !definitions[level]);
  if (empty) throw new Error(`Bitte beschreiben, wann eine Ziffer das Risiko „${names[empty]}“ hat.`);
  const numbers = Object.fromEntries(NUMBERS.map((name) => [name, Number(form.elements[name].value)]));
  if (Object.values(numbers).some((n) => !Number.isInteger(n) || n < 1 || n > 999)) throw new Error("Die Anzahl der Ziffern muss eine ganze Zahl von 1 bis 999 sein.");
  const topics = [...$("topic-rows").rows].map((tr) => ({ name: tr.querySelector("[data-topic]").value.trim(), level: tr.querySelector("[data-level]").value }));
  return { definitions, ...numbers, topics: topics.filter((t) => t.name) };
}

const change = ({ title, before, after }) => {
  const light = (level) => lightHtml(level, LEVELS[level] || "Ohne Farbe");
  return `<li${before === after ? "" : ' class="changed"'}><span>${esc(title)}</span><span class="nowrap">${before === after ? "" : `${light(before)} → `}${light(after)}</span></li>`;
};

async function preview() {
  const number = ++latest;
  try {
    const rows = await api.previewRisk(read());
    if (number !== latest) return;
    const changed = rows.filter((r) => r.before !== r.after);
    $("risk-preview").innerHTML = !rows.length ? '<p class="hint">Noch keine Ausschreibung ausgewertet.</p>'
      : `<p>${changed.length ? `${changed.length === 1 ? "Eine Ampel ändert" : `${changed.length} Ampeln ändern`} sich.` : "Keine Ampel ändert sich."}</p>
         <ul class="preview">${[...changed, ...rows.filter((r) => r.before === r.after)].map(change).join("")}</ul>`;
  } catch (err) {
    if (number === latest) showError("risk-preview", err);
  }
}

function changed() {
  $("risk-msg").textContent = "";
  clearTimeout(timer);
  timer = setTimeout(preview, 400);
}

/** Regeln laden und zeigen. Nicht gespeicherte Eingaben gehen dabei verloren. */
export async function renderRisk() {
  const { rules, default: defaults } = await api.riskRules();
  standard = defaults;
  fill(rules);
  form.querySelectorAll("input, select, textarea").forEach((el) => { el.disabled = !isAdmin(); });
  form.querySelectorAll("button").forEach((el) => { el.hidden = !isAdmin(); });
  $("risk-side").hidden = !isAdmin();
  $("risk-readonly").hidden = isAdmin();
  $("risk-msg").textContent = "";
  if (isAdmin()) await preview();
}

async function save(e) {
  e.preventDefault();
  try {
    await api.saveRiskRules(read());
    Object.assign(state, await api.overviewState());
    await renderRisk();
    renderTable();
    $("risk-msg").textContent = "Gespeichert.";
  } catch (err) { showError("risk-msg", err); }
}

export function initRisk() {
  form.addEventListener("submit", save);
  form.addEventListener("input", changed);
  $("topic-add").addEventListener("click", () => {
    $("topic-rows").insertAdjacentHTML("beforeend", topicRow({ name: "", level: "hoch" }));
    $("topic-rows").lastElementChild.querySelector("input").focus();
  });
  $("topic-rows").addEventListener("click", (e) => {
    if (!e.target.closest("[data-remove]")) return;
    e.target.closest("tr").remove();
    changed();
  });
  $("risk-reset").addEventListener("click", () => {
    if (!confirmed($("risk-reset"), "Standard einsetzen?")) return;
    fill(standard);
    changed();
  });
}
