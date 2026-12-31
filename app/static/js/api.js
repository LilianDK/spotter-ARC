// Alle Aufrufe an das Backend an einer Stelle
import { state } from "./state.js";

/** Sprache, in der die eingetragenen Texte geladen sind. In ihr gehen Änderungen zurück, auch wenn inzwischen umgeschaltet wurde. */
export const texts = { language: Lang.current };

let onLoggedOut = () => {};
/** Wird gerufen, wenn das Backend eine Anmeldung verlangt. */
export const whenLoggedOut = (callback) => { onLoggedOut = callback; };

async function request(path, method = "GET", data) {
  const options = { method, headers: { "X-Language": texts.language, ...(state.userId ? { "X-Test-User": state.userId } : {}) } };
  if (data) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(data);
  }
  const r = await fetch(path, options);
  const body = await r.json().catch(() => ({}));
  if (r.status === 401 && path !== "api/login") onLoggedOut();
  if (!r.ok) throw new Error(detailText(body.detail) || `Fehler ${r.status}`);
  return body;
}

// FastAPI liefert Fehler als Text oder als Liste von Prüffehlern
const detailText = (d) => Array.isArray(d) ? d.map((e) => e.msg.replace("Value error, ", "")).join("; ") : d;

export const api = {
  health: () => request("api/health"),
  login: (name, password) => request("api/login", "POST", { name, password }),
  logout: () => request("api/logout", "POST"),
  list: () => request("api/tenders"),
  create: (t) => request("api/tenders", "POST", t),
  update: (id, t) => request(`api/tenders/${encodeURIComponent(id)}`, "PUT", t),
  translations: (id) => request(`api/tenders/${encodeURIComponent(id)}/translations`),
  remove: (id) => request(`api/tenders/${encodeURIComponent(id)}`, "DELETE"),
  vote: (id, department, vote) => request(`api/tenders/${encodeURIComponent(id)}/votes/${encodeURIComponent(department)}`, "PUT", { vote }),
  listDepartments: () => request("api/departments"),
  renameDepartment: (id, name) => request(`api/departments/${encodeURIComponent(id)}`, "PUT", { name }),
  listFields: () => request("api/fields"),
  createField: (f) => request("api/fields", "POST", f),
  updateField: (id, f) => request(`api/fields/${encodeURIComponent(id)}`, "PUT", f),
  removeField: (id) => request(`api/fields/${encodeURIComponent(id)}`, "DELETE"),
  listUsers: () => request("api/users"),
  createUser: (u) => request("api/users", "POST", u),
  updateUser: (id, u) => request(`api/users/${encodeURIComponent(id)}`, "PUT", u),
  removeUser: (id) => request(`api/users/${encodeURIComponent(id)}`, "DELETE"),
  // Ampeln und laufende Auswertungen, Namen wie in state.js
  overviewState: async () => {
    const { lights, running, rules_changed: rulesChanged } = await request("api/analyse/risk/lights");
    return { lights, running, rulesChanged };
  },
  brief: (id) => request(`api/analyse/opportunities/${encodeURIComponent(id)}/brief`),
  riskRules: () => request("api/analyse/risk/rules"),
  saveRiskRules: (rules) => request("api/analyse/risk/rules", "PUT", rules),
  previewRisk: (rules) => request("api/analyse/risk/preview", "POST", rules),
  removeExamples: () => request("api/examples", "DELETE"),
};
