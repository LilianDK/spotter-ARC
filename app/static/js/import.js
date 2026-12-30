// Datei aus probe-ARC hochladen: Daraus entsteht eine neue Ausschreibung. Aufbau der Datei wie in probe-ARC, static/js/spotter-form.js
import { $, showError } from "./dom.js";
import { api } from "./api.js";
import { openTender } from "./detail.js";
import { state, withItem } from "./state.js";

const FIELDS = ["title", "client", "source", "url", "deadline", "volume_eur", "notes"];

/** Angaben zur Ausschreibung aus dem Text der Datei. Alles andere darin wird nicht übernommen. */
function read(text) {
  let data;
  try { data = JSON.parse(text); } catch { data = null; }
  if (data?.format !== "spotter-arc" || !data.tender?.title) throw new Error("Das ist keine Datei aus probe-ARC. Dort im Abschnitt „spotter-ARC“ herunterladen.");
  if (data.version !== 1) throw new Error("Diese Datei stammt aus einer neueren Version von probe-ARC. Bitte spotter-ARC aktualisieren.");
  return Object.fromEntries(FIELDS.filter((name) => data.tender[name] != null).map((name) => [name, data.tender[name]]));
}

const sameTitle = (a, b) => a.trim().toLowerCase() === b.trim().toLowerCase();

async function load(file) {
  $("list-msg").hidden = true;
  try {
    const tender = read(await file.text());
    state.tenders = await api.list();   // andere können den Eintrag inzwischen angelegt haben
    const existing = state.tenders.find((t) => !t.example && sameTitle(t.title, String(tender.title)));
    if (existing) {
      openTender(existing.id);
      throw new Error("Diese Ausschreibung gibt es schon, sie ist jetzt geöffnet. Es wurde nichts angelegt oder geändert.");
    }
    const saved = await api.create(tender);
    state.tenders = withItem(state.tenders, saved);
    openTender(saved.id);
    $("detail-msg").textContent = "Aus der Datei angelegt.";
  } catch (err) { showError("list-msg", err); }
}

export function initImport() {
  $("import").addEventListener("click", () => $("import-file").click());
  $("import-file").addEventListener("change", async (e) => {
    const [file] = e.target.files;
    if (file) await load(file);
    e.target.value = "";   // dieselbe Datei lässt sich erneut wählen
  });
}
