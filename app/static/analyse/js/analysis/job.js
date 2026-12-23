// Ablaufsteuerung: eine Auswertung nach der anderen, Fortschritt, Abbruch und Umgang mit Fehlern
import { api } from "../api.js";
import { changed, state } from "../state.js";

let queue = Promise.resolve();
class Cancelled extends Error {}

/** Mit „Leeren“ verschwindet eine Ausschreibung aus der Liste, ihre Auswertung bricht dann ab. */
const gone = (t) => !state.tenders.includes(t);
export function stopIfGone(t) { if (gone(t)) throw new Cancelled(); }

/** Schritt für die Übersicht melden, leer = fertig. Scheitert das, läuft die Auswertung trotzdem weiter. */
function tellOverview(t, step) {
  if (t.tender) api.setRunning(t.tender.id, step).catch(() => {});
}

export function progress(t, text) {
  stopIfGone(t);
  t.progress = text;
  tellOverview(t, text);
  changed();
}

/** Bricht dieser Fehler die ganze Auswertung ab? Sonst geht es mit dem nächsten Schritt weiter. */
export const stopsRun = (err) => Boolean(err.fatal) || err instanceof Cancelled;

/** Aufruf ausführen; unbrauchbare KI-Antworten als Hinweis sammeln (Ergebnis null), bei Ausfall des Servers abbrechen. */
export async function attempt(t, what, call) {
  try {
    return await call();
  } catch (err) {
    if (err.fatal) throw err;
    t.warnings.push(`${what}: ${err.message}`);
    return null;
  }
}

/** Auswertung einreihen, damit das lokale LLM nicht überlastet wird. */
export function enqueue(t, job) {
  t.running = true;
  t.error = null;
  t.progress = "wartet";
  tellOverview(t, t.progress);
  changed();
  queue = queue.then(async () => {
    if (gone(t)) { tellOverview(t, ""); return; }
    try {
      await job();
    } catch (err) {
      if (err instanceof Cancelled) return;
      t.error = err.message;
    } finally {
      tellOverview(t, "");
    }
    t.running = false;
    changed();
  });
  return queue;
}
