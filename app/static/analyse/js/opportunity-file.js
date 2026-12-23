// Opportunity File einer Ausschreibung ablegen. Angezeigt wird es auf einer eigenen Seite (opportunity/index.js).
import { api } from "./api.js";
import { reviewGaps } from "./analysis/parts.js";
import { reportData } from "./report.js";
import { loadMenu } from "./menu.js";

const fileData = (t) => ({
  ...reportData(t),
  documents: t.docs.map((d) => d.name),
  summary: t.overview?.summary || [],
  details: t.details || {},
  parts: t.parts.map(({ passages, ...part }) => ({ ...part, numbers: passages.map((p) => p.number) })),
  warnings: t.error ? [`Die Auswertung wurde abgebrochen: ${t.error}`, ...t.warnings] : t.warnings,
  review_gaps: reviewGaps(t),
  reviewed_at: t.reviewedAt,
});

/** Anlegen oder erneuern. Ein Fehler steht danach in t.fileError, die Auswertung selbst bleibt gültig. */
export async function saveFile(t) {
  t.fileError = null;
  try {
    if (t.fileId) await api.saveOpportunity(t.fileId, fileData(t));
    else t.fileId = (await api.addOpportunity(fileData(t))).id;
    if (t.tender) await api.linkAnalysis(t.tender.id, t.fileId);
    await loadMenu();
  } catch (err) {
    t.fileError = `Das Opportunity File konnte nicht gespeichert werden: ${err.message}`;
  }
}
