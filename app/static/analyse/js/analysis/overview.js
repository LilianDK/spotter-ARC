// Gesamtzusammenfassung und Vorschlag für die Übersicht. Der Eintrag selbst entsteht erst nach OK (viewer/spotter.js).
import { api } from "../api.js";
import { VERDICTS, verdictOf } from "../state.js";
import { attempt } from "./job.js";

const START_CHARS = 4000;   // vom Anfang der Unterlagen, dort stehen meist Titel und Auftraggeber

export async function summarize(t) {
  const start = [];
  let size = 0;
  for (const p of t.passages) {
    size += p.text.length;
    if (size > START_CHARS) break;
    start.push(p);
  }
  t.overview = await attempt(t, "Zusammenfassung", () => api.overview(t.name, verdictOf(t), t.parts.flatMap((p) => p.summary), start));
  // Nach dem Anlegen bleiben die geprüften Angaben. Bei einer vorhandenen Ausschreibung zählt deren Titel
  if (t.overview && !t.created) t.entry = { ...suggestEntry(t), ...(t.tender && { title: t.tender.title }) };
}

/** Vorschlag aus der Auswertung, in der Oberfläche änderbar. Feldnamen wie bei den Ausschreibungen. */
function suggestEntry(t) {
  const o = t.overview;
  const notes = [`Einstufung: ${VERDICTS[verdictOf(t)]}`, ...o.summary.map((p) => `- ${p.text}`)].join("\n");
  return { title: o.title || t.name, client: o.client, deadline: o.deadline || "", volume_eur: o.volume_eur ?? "",
    source: "Analyse", url: "", notes: notes.slice(0, 10000) };
}
