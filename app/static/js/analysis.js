// Auswertung der Unterlagen in den Details: Risiko-Ampel mit Begründung, das Wichtigste und Wege zur ganzen Analyse
import { $, esc } from "./dom.js";
import { api } from "./api.js";
import { countsText, lightHtml, LEVELS, whyHtml } from "./risk.js";
import { canEdit, lightOf, state } from "./state.js";

const briefs = new Map();   // Kennung und Stand der Auswertung -> das Wichtigste daraus

const uploadLink = (t, text, style) => (canEdit() ? `<a class="button ${style}" href="analyse/?tender=${encodeURIComponent(t.id)}">${text}</a>` : "");
const more = (shown, all) => (all > shown ? ` · ${all}` : "");

function briefHtml(b) {
  const clauses = b.clauses.map((c) => `<div class="clause ${c.risk}"><strong translate="no">${esc([c.clause, c.topic].filter(Boolean).join(" "))}</strong><span translate="no">${esc(c.issue)}</span></div>`).join("");
  return `${b.summary.length ? `<p translate="no">${b.summary.map(esc).join(" ")}</p>` : ""}
    ${clauses ? `<span class="label">Kritische Ziffern${more(b.clauses.length, b.clause_count)}</span>${clauses}` : ""}
    ${b.questions.length ? `<span class="label">Offene Bieterfragen${more(b.questions.length, b.question_count)}</span><ul>${b.questions.map((q) => `<li translate="no">${esc(q)}</li>`).join("")}</ul>` : ""}`;
}

function missingHtml(t) {
  const step = state.running[t.id];
  return `<div class="analysis-head"><span class="label">Analyse</span>${lightHtml(null, step ? "Wird analysiert" : "Nicht analysiert")}</div>
    <p class="hint">${step ? esc(step) : "Zu dieser Ausschreibung wurden noch keine Unterlagen ausgewertet."}</p>${step ? "" : uploadLink(t, "Unterlagen hochladen", "secondary")}`;
}

function foundHtml(t, light) {
  const id = encodeURIComponent(t.analysis_id);
  const step = state.running[t.id];
  return `<div class="analysis-head"><span class="label">Analyse</span><span>${light.verdict in { RFI: 1, RFP: 1 } ? `<span class="tag">${light.verdict}</span> ` : ""}${
    lightHtml(light.level, light.level ? `Risiko ${LEVELS[light.level].toLowerCase()}` : "Ohne Farbe")}</span></div>
    ${step ? `<p class="hint">Neue Auswertung läuft: ${esc(step)}</p>` : ""}
    <p class="hint">${esc(countsText(light))}</p>
    ${whyHtml(light, state.rulesChanged)}<div id="brief"></div>
    <div class="buttons"><a class="button primary" href="analyse/opportunity.html?id=${id}">Analyse öffnen</a>
      <a class="button secondary" href="api/analyse/opportunities/${id}/report" target="_blank" rel="noopener">Management-Bericht</a>
      ${step ? "" : uploadLink(t, "Neue Unterlagen", "ghost")}</div>`;
}

export async function renderAnalysis() {
  const t = state.tenders.find((x) => x.id === state.selectedId);
  $("analysis").hidden = !t;
  if (!t) return;
  const light = lightOf(t);
  $("analysis").innerHTML = light ? foundHtml(t, light) : missingHtml(t);
  if (!light) return;
  const key = `${t.analysis_id}|${light.saved_at}`;
  try {
    if (!briefs.has(key)) briefs.set(key, await api.brief(t.analysis_id));
    if (state.selectedId === t.id) $("brief").innerHTML = briefHtml(briefs.get(key));   // inzwischen kann etwas anderes geöffnet sein
  } catch (err) {
    if (state.selectedId === t.id) $("brief").innerHTML = `<p class="status-err">${esc(err.message)}</p>`;
  }
}
