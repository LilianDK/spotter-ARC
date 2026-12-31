// Reiter „Einstufung“: Begründung, Belege und Hinweise
import { errorHtml, esc } from "../dom.js";
import { VERDICTS } from "../state.js";
import { hint, label, place } from "./html.js";

/** Verweise [3] im Text in Knöpfe umwandeln. */
const withRefs = (text) => esc(text).replace(/\[(\d+)\]/g, '<button class="ref" type="button" data-evidence="$1">[$1]</button>');

const evidenceHtml = (e) => `<button class="evidence${e.key ? "" : " minor"}" type="button" data-evidence="${e.number}">
    <span class="source">[${e.number}] ${esc(place(e))}</span><q translate="no">${esc(e.quote)}</q><span class="sub">spricht für ${e.direction}: ${esc(e.reason)}</span></button>`;

const evidenceList = (title, list) => (list.length ? label(title) + list.map(evidenceHtml).join("") : "");

function notesHtml(t) {
  const notes = [...t.warnings];
  if (t.rejected) notes.push(`${t.rejected} von der KI genannte Textstellen wurden verworfen, weil sie so nicht im Dokument stehen.`);
  return notes.length ? label("Hinweise") + notes.map((n) => hint(esc(n))).join("") : "";
}

export function verdictHtml(t) {
  const r = t.result;
  const footer = notesHtml(t) + (t.running ? "" : '<div class="part-tools"><button class="secondary" type="button" data-again>Neu auswerten</button></div>');
  if (!r) return hint(t.running ? `${esc(t.progress)} …` : errorHtml(t.error || "Keine Einstufung möglich.")) + footer;
  return `<span class="verdict ${r.verdict}">${VERDICTS[r.verdict]}</span>
    ${r.note ? hint(`⚠ ${esc(r.note)}`) : ""}
    ${label("Begründung")}<div>${withRefs(r.reasoning)}</div>
    ${evidenceList("Entscheidende Belege", r.evidence.filter((e) => e.key))}
    ${evidenceList("Weitere Belege", r.evidence.filter((e) => !e.key))}${footer}`;
}
