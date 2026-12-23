// Gemeinsamer Zustand der Oberfläche
export const STATUS = { entdeckt: "Entdeckt", evaluierung: "In Evaluierung", bid: "Bid", no_bid: "No-Bid" };

export const PHASES = { forming: "Forming", storming: "Storming", norming: "Norming", performing: "Performing" };
// Erklärungen zu den Phasen, sichtbar über der Tabelle und in den Details
export const PHASE_HELP = {
  forming: "Ausschreibung entdeckt, erste Sichtung, Beteiligte finden sich.",
  storming: "Chancen, Risiken und Zuständigkeiten werden diskutiert, die Abteilungen geben ihre Rückmeldung.",
  norming: "Vorgehen, Rollen und Zeitplan sind vereinbart.",
  performing: "Das Angebot wird ausgearbeitet und abgegeben.",
};
export const VOTES = { offen: "Offen", anbieten: "Anbieten", ablehnen: "Ablehnen" };
export const FIELD_TYPES = { text: "Text", number: "Zahl", date: "Datum", boolean: "Ja/Nein", select: "Auswahl" };
export const RIGHTS = { sehen: "Nur sehen", anlegen: "Sehen und anlegen" };

export const state = {
  departments: [],                     // zwei Abteilungen, Namen vergibt der Admin
  fields: [],                          // vom Admin definierte Felder
  users: [],
  userId: null,                        // angemeldeter Nutzer, beim Admin der unter „Ansicht als“ gewählte
  tenders: [],
  lights: {},                          // Kennung der Auswertung -> Risiko-Ampel mit Begründung
  running: {},                         // Kennung der Ausschreibung -> Schritt der laufenden Auswertung
  rulesChanged: null,                  // letzte Änderung an den Regeln der Ampel, null = Standard
  selectedId: null,                    // null = nichts gewählt oder neuer Eintrag
  filter: "aktuell",
  search: "",
  sort: { key: "deadline", dir: 1 },
};

export const currentUser = () => state.users.find((u) => u.id === state.userId);
export const isAdmin = () => currentUser()?.right === "admin";
export const canEdit = () => ["admin", "anlegen"].includes(currentUser()?.right);

/** Ampel einer Ausschreibung, undefined ohne Auswertung. */
export const lightOf = (t) => state.lights[t.analysis_id];

// Listen immer ersetzen statt verändern: Eintrag mit gleicher id austauschen, sonst anhängen
export const withItem = (list, item) =>
  list.some((x) => x.id === item.id) ? list.map((x) => (x.id === item.id ? item : x)) : [...list, item];
export const withoutId = (list, id) => list.filter((x) => x.id !== id);
