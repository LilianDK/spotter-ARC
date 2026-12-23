// Auswertung einer Ausschreibung: Text auslesen -> für den Chat einbetten -> einstufen -> Absätze zuordnen -> je Teil Dokument, Prüfung und
// Fragenkatalog -> Überblick -> Management-Bericht
import { api } from "../api.js";
import { state } from "../state.js";
import { indexPassages } from "../embed.js";
import { attempt, enqueue, progress, stopIfGone } from "./job.js";
import { summarize } from "./overview.js";
import { askQuestions, newPart, predict, review, writeDocument } from "./parts.js";
import { analyzeReport } from "./report.js";
import { saveFile } from "../opportunity-file.js";

/** Auswertung einreihen und danach das Opportunity File ablegen oder erneuern. */
const enqueueAndSave = (t, job) => enqueue(t, async () => {
  try {
    await job();
  } catch (err) {
    stopIfGone(t);
    t.error = err.message;
    // Auch eine abgebrochene Auswertung bleibt im Menü, überschreibt aber keine vollständige
    if (t.passages.length && !t.fileId) await saveFile(t);
    throw err;
  }
  progress(t, "Opportunity File ablegen");
  await saveFile(t);
});

export const analyze = (t) => enqueueAndSave(t, () => run(t));

/** Nur den Bericht mit den gespeicherten Prompts neu erstellen. */
export const rebuildReport = (t) => enqueueAndSave(t, () => analyzeReport(t));

/** Nur einen Teil mit dem aktuell gespeicherten Prompt neu erstellen. */
export function rewritePart(t, id) {
  const saved = state.anatomy.find((p) => p.id === id);
  const out = t.parts.find((p) => p.id === id);
  if (!saved || !out) return;
  enqueueAndSave(t, async () => {
    const part = { ...saved };
    progress(t, `Dokument: ${part.name}`);
    await writeDocument(t, out, part);
    await review(t, out, part);
    await predict(t, out, part);
    progress(t, `Bieterfragen: ${part.name}`);
    await askQuestions(t, out, part);
  });
}

async function run(t) {
  Object.assign(t, { result: null, overview: null, analysis: null, details: null, gaps: t.skipped.map((x) => `Nicht gelesen: ${x}`), reviewedAt: null, parts: [], passages: [], error: null, warnings: [...t.skipped], rejected: 0, readable: false, indexed: false });
  const packets = await readDocuments(t);
  if (!packets.length) throw new Error("Aus keinem Dokument konnte Text gelesen werden.");
  await indexDocuments(t);
  t.readable = true;   // ab hier sind Fragen im Chat möglich, auch während die Auswertung läuft
  await classify(t, packets);
  await analyzeParts(t, packets);
  progress(t, "Zusammenfassen");
  await summarize(t);
  await analyzeReport(t);
}

/** Text aller Dokumente auslesen. Füllt t.passages mit durchnummerierten Absätzen und liefert Textpakete
    {name, blocks, passages}: blocks wie vom Server, passages dieselben Absätze mit Nummer und Dokument. */
async function readDocuments(t) {
  const packets = [];
  for (const [i, d] of t.docs.entries()) {
    progress(t, `Text auslesen ${i + 1}/${t.docs.length}`);
    d.blocks = [];
    const r = await attempt(t, d.name, () => api.extract(d.file));
    if (!r) { t.gaps.push(`Nicht gelesen: ${d.name}`); continue; }
    t.chunkChars = r.chunk_chars;
    for (const blocks of r.chunks) {
      const first = t.passages.length + 1;
      const passages = blocks.map((b, k) => ({ number: first + k, document: d.name, location: b.label, text: b.text }));
      t.passages.push(...passages);
      d.blocks.push(...passages);
      packets.push({ name: d.name, blocks, passages });
    }
  }
  return packets;
}

/** Für den Chat einbetten. Fällt das Embedding-Modell aus, läuft die Auswertung weiter, der Chat sucht dann nur nach Wörtern. */
async function indexDocuments(t) {
  try {
    await indexPassages(t.passages, (text) => progress(t, text));
    t.indexed = true;
  } catch (err) {
    stopIfGone(t);
    t.warnings.push(`Chat: Die Unterlagen konnten nicht eingebettet werden (${err.message}). Die Suche läuft dann nur über Wörter (BM25).`);
  }
}

/** Einstufung RFI oder RFP. */
async function classify(t, packets) {
  const signals = [];
  for (const [i, p] of packets.entries()) {
    progress(t, `Textstellen suchen ${i + 1}/${packets.length}`);
    const r = await attempt(t, `${p.name}, Einstufung, Textpaket ${i + 1}`, () => api.signals(p.name, p.blocks));
    if (!r) continue;
    signals.push(...r.signals);
    t.rejected += r.rejected;
  }
  progress(t, "Einstufen");
  t.result = await attempt(t, "Einstufung", () => api.classify(t.name, signals));
}

/** RFx-Anatomie: Absätze zuordnen und jeden Teil auswerten. */
async function analyzeParts(t, packets) {
  const parts = state.anatomy.map((p) => ({ ...p }));   // Stand beim Start, spätere Änderungen gelten erst für die nächste Auswertung
  t.parts = parts.map(newPart);
  await assignPassages(t, packets, parts);
  for (const [i, part] of parts.entries()) {
    progress(t, `Dokument ${i + 1}/${parts.length}: ${part.name}`);
    await writeDocument(t, t.parts[i], part);
  }
  for (const [i, part] of parts.entries()) {
    await review(t, t.parts[i], part);
    await predict(t, t.parts[i], part);
  }
  // Erst wenn alle Teile gelesen sind: Was anderswo beantwortet wird, muss nicht gefragt werden
  for (const [i, part] of parts.entries()) {
    progress(t, `Bieterfragen ${i + 1}/${parts.length}: ${part.name}`);
    await askQuestions(t, t.parts[i], part);
  }
}

async function assignPassages(t, packets, parts) {
  for (const [i, p] of packets.entries()) {
    progress(t, `Abschnitte zuordnen ${i + 1}/${packets.length}`);
    const r = await attempt(t, `${p.name}, Zuordnung, Textpaket ${i + 1}`, () => api.assign(p.name, p.blocks, parts));
    if (!r) t.gaps.push(`${p.name}: Abschnitte nicht zugeordnet`);
    r?.parts.forEach((ids, k) => t.parts.forEach((x) => { if (ids.includes(x.id)) x.passages.push(p.passages[k]); }));
  }
  const used = new Set(t.parts.flatMap((x) => x.passages));
  t.unassigned = t.passages.filter((p) => !used.has(p));
}
