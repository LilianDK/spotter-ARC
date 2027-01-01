// Datei aus probe-ARC hochladen: Daraus entsteht eine neue Ausschreibung
import { $, showError } from "./dom.js";
import { api } from "./api.js";
import { openTender } from "./detail.js";
import { readProbeFile, sameTender } from "./probe-file.js";
import { state, withItem } from "./state.js";

async function load(file) {
  $("list-msg").hidden = true;
  try {
    const tender = readProbeFile(await file.text());
    if (!tender) throw new Error("Das ist keine Datei aus probe-ARC. Dort im Abschnitt „spotter-ARC“ herunterladen.");
    state.tenders = await api.list();   // andere können den Eintrag inzwischen angelegt haben
    const existing = sameTender(state.tenders, tender.title);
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
