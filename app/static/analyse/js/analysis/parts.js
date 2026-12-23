// Auswertung eines Anatomie-Teils: Dokument, kritische Prüfung, Abgleich mit Legal-Kommentaren und Fragenkatalog.
// t: Ausschreibung, out: Ergebnis des Teils in t.parts, part: der Teil mit seinen Prompts
import { api } from "../api.js";
import { byRisk, clauseKey, higherRisk } from "../clauses.js";
import { selectedPoints } from "../panels/legal.js";
import { changed, verdictOf } from "../state.js";
import { attempt, progress, stopIfGone, stopsRun } from "./job.js";
import { eachPortion, portions, split } from "./portions.js";

const MAX_POINT_CHARS = 6000;   // so viele Zeichen frühere Einwände gehen je Anfrage an die KI

// questions, findings und predictions bleiben null, wenn es sie nicht gibt oder sie nicht erstellt werden konnten
const emptyResult = () => ({ summary: [], interpretation: [], questions: null, findings: null, reviewFailed: false, reviewRejected: 0, predictions: null, predictFailed: false, error: null });

export const newPart = (part) => ({ id: part.id, name: part.name, description: part.description, reviewable: Boolean(part.review_prompt), passages: [], ...emptyResult(), state: "wartet" });

/** Zusammenfassung und Deutung erstellen, lange Teile in Portionen. */
export async function writeDocument(t, out, part) {
  Object.assign(out, { name: part.name, reviewable: Boolean(part.review_prompt), ...emptyResult(), state: "läuft" });
  changed();
  try {
    if (out.passages.length) Object.assign(out, await summarizePart(t, out, part));
  } catch (err) {
    out.error = err.message;
    if (stopsRun(err)) throw err;
  } finally {
    out.state = "fertig";
  }
}

async function summarizePart(t, out, part) {
  const results = [];
  for (const batch of portions(t, out.passages)) {
    stopIfGone(t);
    results.push(await api.writePart(t.name, verdictOf(t), part, batch));
  }
  const merged = results.length > 1
    ? await attempt(t, `${part.name}, Zusammenführen`, () => api.mergePart(t.name, verdictOf(t), part, results))
    : null;
  // Scheitert das Zusammenführen, bleiben die Teilergebnisse stehen
  return merged || { summary: results.flatMap((r) => r.summary), interpretation: results.flatMap((r) => r.interpretation) };
}

/** Ziffern kritisch prüfen, wenn der Teil einen Prüf-Prompt hat. */
export async function review(t, out, part) {
  if (!part.review_prompt || !out.passages.length) return;
  t.reviewedAt = new Date().toISOString();
  const found = [];
  const batches = portions(t, out.passages);
  const answered = await eachPortion(t, batches, {
    what: `${part.name}, kritische Prüfung`,
    before: (i, n) => progress(t, `Kritische Prüfung ${part.name} ${i + 1}/${n}`),
    call: (batch) => api.review(t.name, verdictOf(t), part, batch),
    onResult: (r) => {
      found.push(...r.findings);
      out.reviewRejected += r.rejected;
      if (r.rejected) t.warnings.push(`${part.name}, kritische Prüfung: ${r.rejected} Befunde ohne nachweisbares Zitat verworfen.`);
    },
  });
  out.reviewFailed = answered < batches.length;
  if (answered) out.findings = found.sort(byRisk);
}

/** Was an der kritischen Prüfung fehlt, leer = vollständig. Nur eine vollständige Prüfung darf zu einer grünen Ampel führen. */
export function reviewGaps(t) {
  const checked = t.parts.filter((p) => p.reviewable && p.passages.length);
  const parts = checked.flatMap((p) => [
    ...(p.reviewFailed || !p.findings ? [`${p.name}: nicht vollständig geprüft`] : []),
    ...(p.reviewRejected ? [`${p.name}: ${p.reviewRejected} ${p.reviewRejected === 1 ? "Befund" : "Befunde"} ohne nachweisbares Zitat verworfen`] : []),
  ]);
  return [...t.gaps, ...(checked.length ? parts : ["In den Unterlagen wurden keine Vertragsbedingungen gefunden"])];
}

/** Einsprüche von Legal vorhersagen, wenn der Teil einen Prüf-Prompt hat und es frühere Kommentare gibt. */
export async function predict(t, out, part) {
  const points = selectedPoints();
  if (!part.review_prompt || !out.passages.length || !points.length) return;
  const groups = split(points, (p) => p.topic.length + p.objection.length + p.position.length, MAX_POINT_CHARS);
  const jobs = portions(t, out.passages).flatMap((batch) => groups.map((group) => [batch, group]));
  const found = new Map();
  const answered = await eachPortion(t, jobs, {
    what: `${part.name}, Abgleich mit Legal-Kommentaren`,
    before: (i, n) => progress(t, `Abgleich mit Legal-Kommentaren ${i + 1}/${n}`),
    call: ([batch, group]) => api.predict(t.name, part, batch, group),
    onResult: (r) => {
      if (r.rejected) t.warnings.push(`${part.name}, Abgleich: ${r.rejected} Vorhersagen ohne nachweisbares Zitat oder früheren Einwand verworfen.`);
      r.predictions.forEach((p) => addPrediction(found, p));
    },
  });
  out.predictFailed = answered < jobs.length;
  if (answered) out.predictions = [...found.values()].sort(byRisk);
}

/** Dieselbe Stelle aus mehreren Portionen nur einmal zeigen. */
function addPrediction(found, p) {
  const known = found.get(clauseKey(p));
  if (!known) { found.set(clauseKey(p), p); return; }
  known.precedents.push(...p.precedents);
  known.measures.push(...p.measures);
  known.risk = higherRisk(p.risk, known.risk);
}

/** Fragenkatalog erstellen. */
export async function askQuestions(t, out, part) {
  if (!out.passages.length || out.error) return;
  const known = t.parts.flatMap((p) => p.summary.map((x) => x.text));
  const found = [];
  const batches = portions(t, out.passages);
  const answered = await eachPortion(t, batches, {
    what: `${part.name}, Fragenkatalog`,
    before: () => stopIfGone(t),
    call: (batch) => api.questions(t.name, verdictOf(t), part, batch, known),
    onResult: (r) => found.push(...r),
  });
  if (!answered) return;
  const merged = batches.length > 1 && found.length > 1
    ? await attempt(t, `${part.name}, Fragen zusammenfassen`, () => api.mergeQuestions(t.name, part, found))
    : null;
  out.questions = merged || found;
  changed();
}
