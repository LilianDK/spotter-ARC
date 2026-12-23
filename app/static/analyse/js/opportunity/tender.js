// Verbindung zur Ausschreibung in der Übersicht: Risiko-Ampel mit Begründung und Rückmeldung der Abteilungen
import { $, errorHtml, esc } from "../dom.js";
import { api } from "../api.js";
import { state } from "../state.js";
import { countsText, LEVELS, lightHtml, whyHtml } from "../../../js/risk.js";
import { VOTES } from "../../../js/state.js";

let tender = null;
let tenders = [];
let departments = [];

function votesHtml() {
  return `<a href="../#ausschreibung-${encodeURIComponent(tender.id)}">${esc(tender.title)} in der Übersicht</a>
    <span class="label">Will die Abteilung anbieten?</span>${departments.map((d) => {
    const allowed = state.admin || state.department === d.id;
    const current = tender.votes[d.id] ?? "offen";
    return `<div class="vote-row" role="group" aria-label="${esc(d.name)}"><span>${esc(d.name)}</span><div class="choice">${Object.entries(VOTES).map(([key, text]) =>
      `<button type="button" data-vote="${key}" data-department="${esc(d.id)}" aria-pressed="${key === current}"${allowed ? "" : " disabled"}>${text}</button>`).join("")}</div></div>`;
  }).join("")}`;
}

/** Auswertungen ohne Eintrag lassen sich hier zuordnen. */
function assignHtml() {
  const free = tenders.filter((t) => !t.analysis_id && !t.example);
  return `<p class="hint">Diese Auswertung gehört noch zu keiner Ausschreibung in der Übersicht.</p>${state.editor && free.length
    ? `<div class="with-button"><select id="assign-to" class="input" aria-label="Ausschreibung">${free.map((t) => `<option value="${esc(t.id)}">${esc(t.title)}</option>`).join("")}</select>
      <button class="secondary" type="button" data-assign>Zuordnen</button></div>` : ""}`;
}

function render(error = "") {
  $("tender").innerHTML = (tender ? votesHtml() : assignHtml()) + (error && errorHtml(error));
}

async function act(e, id) {
  const button = e.target.closest("button");
  if (!button) return;
  try {
    if ("assign" in button.dataset) {
      tender = await api.linkAnalysis($("assign-to").value, id);
    } else {
      const { vote, department } = button.dataset;
      tender = await api.vote(tender.id, department, vote === "offen" ? null : vote);
    }
    render();
  } catch (err) { render(err.message); }
}

/** Ampel in Kopf und Vertrag zeigen, dazu die Rückmeldungen über dem Chat. */
export async function initTender(id) {
  try {
    const [overview, ...lists] = await Promise.all([api.getLights(), api.listTenders(), api.listDepartments()]);
    [tenders, departments] = lists;
    const light = overview.lights[id];
    $("risk-fact").innerHTML = `${lightHtml(light.level, LEVELS[light.level] || "Ohne Farbe")} <span class="sub">${esc(countsText(light))}</span>`;
    $("risk-why").innerHTML = whyHtml(light, overview.rules_changed, "../");
    tender = tenders.find((t) => t.analysis_id === id) || null;
    render();
    $("tender").addEventListener("click", (e) => act(e, id));
  } catch (err) {
    $("tender").innerHTML = errorHtml(err.message);
  }
}
