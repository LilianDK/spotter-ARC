// Upload von Unterlagen und ZIP-Archiven. Ein ZIP bzw. eine gemeinsame Auswahl ist eine Ausschreibung.
import { $, asIs, base64ToBytes, count, errorHtml, esc, okHtml } from "../dom.js";
import { api } from "../api.js";
import { newTender, state } from "../state.js";
import { analyze } from "../analysis/index.js";
import { showTender } from "../viewer/index.js";
import { readProbeFile, sameTender } from "../../../js/probe-file.js";

const TYPES = /\.(pdf|docx|xlsx|txt|md|csv|json)$/i;
const isZip = (f) => /\.zip$/i.test(f.name);

function setUploadMsg(html) { const el = $("upload-msg"); el.innerHTML = html; el.hidden = !html; }

function addTender(name, docs, skipped) {
  const t = newTender(name, docs, skipped);
  if (state.target) {   // nur einmal, weitere Unterlagen gelten wieder als eigene Ausschreibung
    const { id, title, analysisId } = state.target;
    Object.assign(t, { name: title, tender: { id, title }, fileId: analysisId });
    setTarget(null);
  }
  state.tenders.push(t);
  if (!state.selectedId || state.tenders.length === 1) showTender(t);
  analyze(t);
}

/** Ausschreibung der Übersicht, zu der die nächsten Unterlagen gehören. */
function setTarget(target) {
  state.target = target;
  $("target").hidden = !target;
  $("target").textContent = target ? `Die nächsten Unterlagen gehören zu „${target.title}“.${target.analysisId ? " Sie ersetzen die bisherige Auswertung, Haken und Notizen bleiben." : ""}` : "";
}

/** Datei aus probe-ARC: Die Auswertung ist dort schon gelaufen, hier entsteht ohne KI nur der Eintrag in der Übersicht.
    Liefert die Meldung dazu oder null bei jeder anderen Datei. */
async function importProbeFile(file) {
  if (!/\.json$/i.test(file.name)) return null;
  try {
    const entry = readProbeFile(await file.text());
    if (!entry) return null;
    const existing = sameTender(await api.listTenders(), entry.title);
    const { id, title } = existing || await api.createTender(entry);
    return `${okHtml(existing ? "Diese Ausschreibung gibt es schon, es wurde nichts geändert." : "Datei aus probe-ARC erkannt, Ausschreibung angelegt.")}
      ${asIs(title)} · <a href="../#ausschreibung-${encodeURIComponent(id)}">In der Übersicht öffnen</a>`;
  } catch (err) {
    return errorHtml(`${file.name}: ${err.message}`);
  }
}

async function handleFiles(fileList) {
  const all = [];
  const notes = [];
  for (const file of fileList) {
    const note = await importProbeFile(file);
    if (note) notes.push(note); else all.push(file);
  }
  const single = all.filter((f) => TYPES.test(f.name));
  const other = all.filter((f) => !TYPES.test(f.name) && !isZip(f));
  if (other.length) notes.push(errorHtml(`Dateityp nicht unterstützt: ${other.map((f) => f.name).join(", ")}`));
  if (single.length) {
    const more = single.length - 1;
    addTender(single[0].name + (more ? ` und ${more} weitere` : ""), single.map((file) => ({ name: file.name, file })));
  }
  for (const zip of all.filter(isZip)) {
    setUploadMsg([...notes, `${esc(zip.name)} wird entpackt …`].join("<br>"));
    try {
      const { files, skipped } = await api.unzip(zip);
      const docs = files.map((f) => ({ name: f.filename, file: new File([base64ToBytes(f.base64)], f.filename.split("/").at(-1)) }));
      notes.push(`${esc(zip.name)}: ${count(docs.length, "Dokument", "Dokumente")} gefunden`
        + (skipped.length ? `, übersprungen: ${skipped.map(esc).join(", ")}` : ""));
      if (docs.length) addTender(zip.name.replace(/\.zip$/i, ""), docs, skipped);
    } catch (err) {
      notes.push(errorHtml(`${zip.name}: ${err.message}`));
    }
  }
  setUploadMsg(notes.join("<br>"));
}

/** Aus der Übersicht kommt die Kennung der Ausschreibung in der Adresse mit (?tender=…). */
async function loadTarget() {
  const id = new URLSearchParams(location.search).get("tender");
  if (!id) return;
  try {
    const [tenders, { lights }] = await Promise.all([api.listTenders(), api.getLights()]);
    const found = tenders.find((t) => t.id === id);
    if (!found) throw new Error("Diese Ausschreibung gibt es nicht mehr. Unterlagen gelten als neue Ausschreibung.");
    setTarget({ id, title: found.title, analysisId: found.analysis_id in lights ? found.analysis_id : null });
  } catch (err) {
    setUploadMsg(errorHtml(err.message));
  }
}

export async function initUpload() {
  await loadTarget();   // erst danach Dateien annehmen, sonst fehlt ihnen die Ausschreibung
  const drop = $("drop");
  ["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
  drop.addEventListener("drop", (e) => handleFiles([...e.dataTransfer.files]));
  $("file-input").addEventListener("change", (e) => { handleFiles([...e.target.files]); e.target.value = ""; });
}
