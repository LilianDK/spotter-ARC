// Alle Aufrufe an das Backend an einer Stelle
import { state } from "./state.js";

/** Sprache, in der die Seite eingetragene Texte geladen hat. In ihr gehen Änderungen zurück, auch wenn inzwischen umgeschaltet wurde. */
export const texts = { language: Lang.current };

/** Mit welchen Rechten gehandelt wird: Der Admin kann in der Übersicht „Ansicht als“ gewählt haben. */
const asUser = (options) => ({ ...options, headers: { ...options.headers, "X-Language": texts.language, ...(state.userId ? { "X-Test-User": state.userId } : {}) } });

/** Ohne gültige Anmeldung zurück zur Übersicht, dort steht das Anmeldeformular. */
function checkLogin(r) {
  if (r.status === 401) location.href = "../";
}

async function request(path, options = {}) {
  let r;
  try { r = await fetch(path, asUser(options)); } catch { throw Object.assign(new Error("Backend nicht erreichbar."), { fatal: true }); }
  checkLogin(r);
  const body = await r.json().catch(() => ({}));
  // fatal: Backend oder KI-Server fällt aus, weitere Aufrufe haben keinen Sinn
  if (!r.ok) throw Object.assign(new Error(detailText(body.detail) || `Fehler ${r.status}`), { fatal: r.status >= 500 || r.status === 401 });
  return body;
}

// FastAPI liefert Fehler als Text oder als Liste von Prüffehlern
function detailText(detail) {
  if (Array.isArray(detail)) return detail.map((d) => d.msg.replace(/^Value error, /, "")).join("; ");
  return detail;
}

const json = (method, data) => ({ method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
const post = (path, data) => request(path, json("POST", data));
const put = (path, data) => request(path, json("PUT", data));
const remove = (path) => request(path, { method: "DELETE" });

function upload(path, file) {
  const body = new FormData();
  body.append("file", file);
  return request(path, { method: "POST", body });
}

/** Antwort als Datei statt als JSON. */
async function download(path, data, errorText) {
  const r = await fetch(path, asUser(json("POST", data)));
  checkLogin(r);
  if (!r.ok) throw new Error(errorText(r.status));
  return r;
}

export const api = {
  // Nutzer der Übersicht: Der Admin steht vorn, alle anderen sehen nur sich selbst
  listUsers: () => request("../api/users"),

  // Status
  health: () => request("../api/analyse/health"),

  // Einstellungen
  getCriteria: () => request("../api/analyse/criteria"),
  saveCriteria: (text) => put("../api/analyse/criteria", { text }),
  getAnatomy: () => request("../api/analyse/anatomy"),
  saveAnatomy: (parts) => put("../api/analyse/anatomy", parts),
  resetAnatomy: () => remove("../api/analyse/anatomy"),

  // Unterlagen
  unzip: (file) => upload("../api/analyse/unzip", file),
  extract: (file) => upload("../api/analyse/extract", file),

  // Auswertung
  signals: (document, sections) => post("../api/analyse/signals", { document, sections }),
  classify: (name, signals) => post("../api/analyse/classify", { name, signals }),
  assign: (document, sections, parts) => post("../api/analyse/assign", { document, sections, parts }),
  writePart: (name, verdict, part, passages) => post("../api/analyse/part", { name, verdict, part, passages }),
  mergePart: (name, verdict, part, results) => post("../api/analyse/part/merge", { name, verdict, part, results }),
  review: (name, verdict, part, passages) => post("../api/analyse/review", { name, verdict, part, passages }),
  questions: (name, verdict, part, passages, known) => post("../api/analyse/questions", { name, verdict, part, passages, known }),
  mergeQuestions: (name, part, questions) => post("../api/analyse/questions/merge", { name, part, questions }),
  overview: (name, verdict, points, passages) => post("../api/analyse/overview", { name, verdict, points, passages }),

  // Chat mit den Unterlagen
  getChatPrompt: () => request("../api/analyse/chat/prompt"),
  saveChatPrompt: (text) => put("../api/analyse/chat/prompt", { text }),
  chatIndex: (passages) => post("../api/analyse/chat/index", { passages }),
  chatSearch: (data) => post("../api/analyse/chat/search", data),
  chatAnswer: (data) => post("../api/analyse/chat/answer", data),

  // Frühere Legal-Kommentare
  getLegal: () => request("../api/analyse/legal"),
  saveLegalPrompt: (text) => put("../api/analyse/legal/prompt", { text }),
  extractLegal: (file) => upload("../api/analyse/legal/extract", file),
  legalPoints: (document, sections) => post("../api/analyse/legal/points", { document, sections }),
  addLegal: (organisation, name, points) => post("../api/analyse/legal/documents", { organisation, name, points }),
  removeLegal: (id) => remove(`../api/analyse/legal/documents/${encodeURIComponent(id)}`),
  predict: (name, part, passages, points) => post("../api/analyse/legal/predict", { name, part, passages, points }),

  // Management-Bericht
  getReportPrompts: () => request("../api/analyse/report/prompts"),
  saveReportPrompts: (prompts) => put("../api/analyse/report/prompts", prompts),
  collectAnalysis: (name, kind, passages) => post("../api/analyse/report/collect", { name, kind, passages }),
  condense: (name, key, items, passages) => post("../api/analyse/report/condense", { name, key, items, passages }),
  async previewReport(data) {
    return (await download("../api/analyse/report", data, (status) => `Der Bericht konnte nicht erstellt werden (${status}).`)).blob();
  },

  // Opportunity Files
  getOpportunities: () => request("../api/analyse/opportunities"),
  getOpportunity: (id) => request(`../api/analyse/opportunities/${encodeURIComponent(id)}`),
  addOpportunity: (data) => post("../api/analyse/opportunities", data),
  saveOpportunity: (id, data) => put(`../api/analyse/opportunities/${encodeURIComponent(id)}`, data),
  getTranslations: (id) => request(`../api/analyse/opportunities/${encodeURIComponent(id)}/translations`),
  saveProgress: (id, entry) => put(`../api/analyse/opportunities/${encodeURIComponent(id)}/progress`, entry),
  removeOpportunity: (id) => remove(`../api/analyse/opportunities/${encodeURIComponent(id)}`),

  // Ergebnis weitergeben
  listTenders: () => request("../api/tenders"),
  listDepartments: () => request("../api/departments"),
  vote: (id, department, vote) => put(`../api/tenders/${encodeURIComponent(id)}/votes/${encodeURIComponent(department)}`, { vote }),
  getLights: () => request("../api/analyse/risk/lights"),
  linkAnalysis: (tenderId, id) => put(`../api/analyse/tender/${encodeURIComponent(tenderId)}/analysis`, { analysis_id: id }),
  setRunning: (tenderId, step) => put(`../api/analyse/tender/${encodeURIComponent(tenderId)}/running`, { step }),
  createTender: (entry) => post("../api/analyse/tender", entry),
  async exportZip(data) {
    const r = await download("../api/analyse/export", data, (status) => `Export fehlgeschlagen (${status})`);
    const name = (r.headers.get("Content-Disposition") || "").match(/filename="(.+)"/)?.[1] || "rfx-anatomie.zip";
    return { blob: await r.blob(), name };
  },
};
