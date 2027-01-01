// Datei aus probe-ARC lesen, für die Übersicht und die Analyse. Aufbau der Datei wie in probe-ARC, static/js/spotter-form.js

const FIELDS = ["title", "client", "source", "url", "deadline", "volume_eur", "notes"];

/** Angaben zur Ausschreibung aus dem Text der Datei, alles andere darin wird nicht übernommen. null = andere Datei. */
export function readProbeFile(text) {
  let data;
  try { data = JSON.parse(text); } catch { data = null; }
  if (data?.format !== "spotter-arc" || !data.tender?.title) return null;
  if (data.version !== 1) throw new Error("Diese Datei stammt aus einer neueren Version von probe-ARC. Bitte spotter-ARC aktualisieren.");
  return Object.fromEntries(FIELDS.filter((name) => data.tender[name] != null).map((name) => [name, data.tender[name]]));
}

/** Eintrag mit demselben Titel. Beispiele zählen nicht. */
export function sameTender(tenders, title) {
  const plain = (s) => String(s).trim().toLowerCase();
  return tenders.find((t) => !t.example && plain(t.title) === plain(title));
}
