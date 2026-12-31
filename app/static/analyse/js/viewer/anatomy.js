// Reiter „Anatomie“: je Teil Zusammenfassung, Deutung, kritische Ziffern und Bieterfragen
import { asIs, $, count, errorHtml, esc } from "../dom.js";
import { state } from "../state.js";
import { hint, label, passage, place, points, refs } from "./html.js";

const openParts = new Set();   // aufgeklappte Teile, bleiben beim Neuzeichnen offen
export const closeParts = () => openParts.clear();

export function initAnatomyPane() {
  $("pane-anatomy").addEventListener("toggle", (e) => {
    const id = e.target.dataset?.part;
    if (id) openParts[e.target.open ? "add" : "delete"](id);
  }, true);
}

// ---------- Kritische Ziffern ----------
// Karten für die Vorhersage der Einwände (predictions) und die kritische Prüfung (findings)
const CLAUSE_LISTS = [
  { list: "predictions", failed: "predictFailed", title: "Hier wird Legal voraussichtlich widersprechen", risk: "Einspruch",
    failedText: "Der Abgleich ist unvollständig.", none: "Keine Ziffer passt zu früheren Einwänden. Neue Probleme kann der Abgleich nicht erkennen." },
  { list: "findings", failed: "reviewFailed", title: "Kritische Prüfung", risk: "Risiko",
    failedText: "Die Prüfung ist unvollständig.", none: "Keine ungünstigen Ziffern gefunden. Das ersetzt keine eigene Durchsicht." },
];

const measuresHtml = (f) => (f.measures.length
  ? `<span class="finding">Handlungsmöglichkeiten:</span>${f.measures.map((m) => `<span class="measure">${m.kind ? `<b>${esc(m.kind)}:</b> ` : ""}${asIs(m.text)}</span>`).join("")}`
  : "");

const precedentsHtml = (f) => (f.precedents || []).map((x) => `<span class="sub">Früher beanstandet (${esc(x.organisation)}, ${esc(place(x))}): „${esc(x.quote)}“</span>`).join("");

const clauseHtml = (t, p, { list, risk }, f, i) => `<button class="evidence risk-${f.risk}" type="button" data-finding="${esc(p.id)}" data-list="${list}" data-index="${i}">
    <span class="risk">${risk} ${f.risk}</span> <strong translate="no">${esc([f.clause, f.topic].filter(Boolean).join(" · "))}</strong>
    <q translate="no">${esc(f.quote)}</q><span class="source">[${f.sources[0]}] ${esc(place(passage(t, f.sources[0])))}</span>
    ${f.objection ? `<span class="finding">Erwarteter Einwand: ${asIs(f.objection)}</span>` : ""}<span class="finding">${f.objection ? "Risiko: " : ""}${asIs(f.issue)}</span>
    ${measuresHtml(f)}${precedentsHtml(f)}</button>`;

function clausesHtml(t, p, kind) {
  const failed = p[kind.failed] ? hint(errorHtml(`${kind.failedText} Details stehen unter „Einstufung“.`)) : "";
  const found = p[kind.list];
  if (!found) return failed ? label(kind.title) + failed : "";
  if (!found.length) return label(kind.title) + failed + hint(kind.none);
  return label(`${kind.title} (${found.length})`) + failed + found.map((f, i) => clauseHtml(t, p, kind, f, i)).join("");
}

// ---------- Bieterfragen ----------
function questionsHtml(t, p) {
  if (!p.questions) return label("Bieterfragen") + hint(t.running ? "werden noch formuliert …" : "Der Fragenkatalog konnte nicht erstellt werden.");
  if (!p.questions.length) return label("Bieterfragen") + hint("Keine offenen Fragen gefunden.");
  return `${label(`Bieterfragen (${p.questions.length})`)}<ol>${p.questions.map((q) => `<li><strong translate="no">${esc(q.question)}</strong>
    <span class="question-why">${asIs([q.topic, q.issue].filter(Boolean).join(": "))} ${refs(t, q)}</span></li>`).join("")}</ol>`;
}

// ---------- Teile ----------
function folder(id, name, passages, body) {
  return `<details class="part" data-part="${esc(id)}"${openParts.has(id) ? " open" : ""}><summary>${esc(name)}
    <span class="acc-meta label">${count(passages.length, "Absatz", "Absätze")}</span></summary><div class="part-body">${body}</div></details>`;
}

function partBody(t, p) {
  if (p.error) return errorHtml(p.error);
  if (p.state !== "fertig") return hint(p.state === "läuft" ? "wird erstellt …" : "wartet …");
  if (!p.passages.length) return hint("In den Unterlagen wurde zu diesem Teil nichts gefunden.");
  return points(t, "Zusammenfassung", p.summary) + points(t, "Deutung", p.interpretation)
    + CLAUSE_LISTS.map((kind) => clausesHtml(t, p, kind)).join("") + questionsHtml(t, p);
}

/** Knöpfe nur, solange es den Teil in den Einstellungen noch gibt. */
function partTools(t, p) {
  if (t.running || !state.anatomy.some((a) => a.id === p.id)) return "";
  return `<div class="part-tools"><button class="secondary" type="button" data-edit="${esc(p.id)}">Zum Prompt</button>`
    + (p.passages.length ? `<button class="secondary" type="button" data-rewrite="${esc(p.id)}">Neu erstellen</button>` : "") + "</div>";
}

const passageHtml = (p) => `<button class="evidence minor" type="button" data-passage="${p.number}">
  <span class="source">[${p.number}] ${esc(place(p))}</span><q translate="no">${esc(p.text.length > 240 ? `${p.text.slice(0, 240)} …` : p.text)}</q></button>`;

export function anatomyHtml(t) {
  if (!t.parts.length) return hint(t.running ? "Die Zerlegung beginnt nach der Einstufung." : "Keine Zerlegung vorhanden.");
  const ready = !t.running && t.result;
  return `<div class="results-head"><span class="spacer"></span><button class="primary" type="button" data-export${ready ? "" : " disabled"}>Dokumente herunterladen</button></div>
    ${t.exportError ? errorHtml(t.exportError) : ""}${t.parts.map((p) => folder(p.id, p.name, p.passages, partBody(t, p) + partTools(t, p))).join("")}`
    + (t.unassigned.length ? folder("_rest", "Nicht zugeordnet", t.unassigned, t.unassigned.map(passageHtml).join("")) : "");
}
