// Upload von Unterlagen und ZIP-Archiven. Ein ZIP bzw. eine gemeinsame Auswahl ist eine Ausschreibung.
import { $, base64ToBytes, count, errorHtml, esc } from "../dom.js";
import { api } from "../api.js";
import { newTender, state } from "../state.js";
import { analyze } from "../analysis/index.js";
import { showTender } from "../viewer/index.js";

const TYPES = /\.(pdf|docx|xlsx|txt|md|csv)$/i;
const isZip = (f) => /\.zip$/i.test(f.name);

function setUploadMsg(html) { const el = $("upload-msg"); el.innerHTML = html; el.hidden = !html; }

function addTender(name, docs, skipped) {
  const t = newTender(name, docs, skipped);
  state.tenders.push(t);
  if (!state.selectedId || state.tenders.length === 1) showTender(t);
  analyze(t);
}

async function handleFiles(fileList) {
  const all = [...fileList];
  const notes = [];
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

export function initUpload() {
  const drop = $("drop");
  ["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
  drop.addEventListener("drop", (e) => handleFiles(e.dataTransfer.files));
  $("file-input").addEventListener("change", (e) => { handleFiles(e.target.files); e.target.value = ""; });
}
