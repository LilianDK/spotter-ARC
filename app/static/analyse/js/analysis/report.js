// Inhaltliche und vertragliche Analyse für den Management-Bericht: Angaben sammeln, dann je Bestandteil verdichten
import { api } from "../api.js";
import { clauses } from "../clauses.js";
import { state } from "../state.js";
import { attempt, progress } from "./job.js";
import { portions } from "./portions.js";

const PAGES = [["content", "Inhaltliche Analyse"], ["contract", "Vertragliche Analyse"]];
const FALLBACK_ITEMS = 5;   // so viele Angaben bleiben stehen, wenn das Verdichten scheitert

export async function analyzeReport(t) {
  const unassigned = new Set(t.unassigned);
  const assigned = t.passages.filter((p) => !unassigned.has(p));
  const passages = assigned.length ? assigned : t.passages;
  const analysis = {};
  const details = {};   // alle Angaben, für das Opportunity File. Der Bericht zeigt nur die wichtigsten
  for (const [kind, title] of PAGES) {
    const sections = state.reportSections.filter((s) => s.kind === kind);
    const collected = await collect(t, kind, title, sections, passages);
    if (!collected) continue;
    Object.assign(details, collected);
    analysis[kind] = await condense(t, title, sections, collected, passages);
  }
  t.analysis = analysis;
  t.details = details;
}

/** Angaben je Bestandteil aus allen Portionen, null, wenn keine Portion gelesen werden konnte. */
async function collect(t, kind, title, sections, passages) {
  const collected = Object.fromEntries(sections.map((s) => [s.key, []]));
  const batches = portions(t, passages);
  let answered = false;
  for (const [i, batch] of batches.entries()) {
    progress(t, `${title} ${i + 1}/${batches.length}`);
    const r = await attempt(t, `${title}, Portion ${i + 1}`, () => api.collectAnalysis(t.name, kind, batch));
    if (!r) continue;
    answered = true;
    sections.forEach((s) => collected[s.key].push(...(r[s.key] || [])));
  }
  if (!answered) return null;
  // Was Fragenkatalog und Vertragsprüfung schon gefunden haben, fließt ein
  collected.offene_punkte?.push(...t.parts.flatMap((p) => (p.questions || []).map((q) => ({ label: q.topic, text: q.issue || q.question, sources: q.sources }))));
  collected.ungewoehnlich?.push(...clauses(t).map((c) => ({ label: c.clause || c.topic, text: `${c.issue} (Risiko ${c.risk})`, sources: c.sources })));
  return collected;
}

async function condense(t, title, sections, collected, passages) {
  const result = {};
  for (const s of sections) {
    const items = collected[s.key];
    progress(t, `${title}: ${s.title}`);
    const condensed = items.length
      ? await attempt(t, `Bericht, ${s.title} (zeigt nur die ersten Angaben)`, () => api.condense(t.name, s.key, items, passages))
      : null;
    result[s.key] = condensed || items.slice(0, FALLBACK_ITEMS);
  }
  return result;
}
