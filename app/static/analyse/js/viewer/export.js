// Ausgabedokumente als ZIP herunterladen
import { api } from "../api.js";
import { reportData } from "../report.js";
import { passage } from "./html.js";

function exportData(t) {
  const { reasoning, verdict, evidence, note } = t.result;
  const summary = t.overview?.summary || [];
  return {
    name: t.name,
    summary,
    summary_passages: [...new Set(summary.flatMap((p) => p.sources))].map((n) => passage(t, n)),
    report: t.analysis ? reportData(t) : null,
    documents: t.docs.map((d) => d.name),
    verdict,
    reasoning,
    evidence,
    parts: t.parts.map((p) => ({ ...p, questions: p.questions || [], review_failed: p.reviewFailed, predict_failed: p.predictFailed })),
    unassigned: t.unassigned,
    warnings: [...t.warnings, ...(note ? [note] : [])],
  };
}

export async function downloadDocuments(t) {
  const { blob, name } = await api.exportZip(exportData(t));
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: name });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
