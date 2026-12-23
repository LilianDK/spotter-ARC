// Gemeinsamer Zustand der Oberfläche

export const VERDICTS = { RFI: "eher RFI", RFP: "eher RFP", unklar: "nicht eindeutig" };

export const state = {
  userId: null,                          // Nutzer, mit dessen Rechten gehandelt wird (access.js)
  department: null,                      // Abteilung, für die der Nutzer antworten darf
  admin: false,                          // darf Prompts ändern und löschen
  editor: false,                         // darf Unterlagen auswerten und Arbeitslisten pflegen
  criteria: { text: "", default: "" },   // Kriterien für RFI und RFP
  anatomy: [],                           // Teile der RFx-Anatomie: {id, name, description, prompt, question_prompt, review_prompt}
  legal: { prompt: "", default: "", organisations: [] },   // frühere Legal-Kommentare
  chatPrompt: { text: "", default: "" }, // System-Prompt für den Chat mit den Unterlagen
  reportSections: [],                    // Bestandteile des Management-Berichts: {key, kind, title, prompt}
  target: null,                          // Ausschreibung der Übersicht, zu der die nächsten Unterlagen gehören: {id, title, analysisId}
  tenders: [],                           // ein Eintrag je Ausschreibung (siehe newTender)
  selectedId: null,                      // Ausschreibung in der Ansicht rechts
};

let seq = 0;

/** Neue Ausschreibung. docs: [{name, file}], skipped: übersprungene Dateien aus dem ZIP. Den Rest füllt analysis/. */
export const newTender = (name, docs, skipped = []) => (
  { id: `rfx-${String(++seq).padStart(4, "0")}`, name, docs, skipped, warnings: [], parts: [], passages: [], unassigned: [], chat: [],
    // fileId: gespeicherte Auswertung, tender: Ausschreibung der Übersicht {id, title}, gaps: was nicht gelesen oder zugeordnet wurde
    fileId: null, tender: null, gaps: [], reviewedAt: null });

/** Einstufung einer Ausschreibung: RFI, RFP oder unklar. */
export const verdictOf = (t) => t.result?.verdict || "unklar";

// Wer den Zustand einer Ausschreibung ändert, ruft changed() auf. Was dann neu gezeichnet wird, legt main.js fest.
let listener = () => {};
export const onChange = (fn) => { listener = fn; };
export const changed = () => listener();
