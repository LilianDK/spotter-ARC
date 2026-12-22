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
export const RIGHTS = { sehen: "Felder sehen", anlegen: "Felder sehen und anlegen" };

export const state = {
  departments: [],                     // zwei Abteilungen, Namen vergibt der Admin
  fields: [],                          // vom Admin definierte Felder
  users: [],
  userId: "admin",                     // gewählter Testnutzer, noch keine Anmeldung
  tenders: [],
  selectedId: null,                    // null = nichts gewählt oder neuer Eintrag
  filter: "aktuell",
  search: "",
  sort: { key: "deadline", dir: 1 },
};
