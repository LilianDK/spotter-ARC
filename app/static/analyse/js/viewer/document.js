// Reiter „Dokument“: PDF auf der richtigen Seite, sonst der Text mit markierter Fundstelle
import { $, esc } from "../dom.js";
import { label, place } from "./html.js";

let docUrl = null;   // Adresse der angezeigten PDF im Browser, wird beim Wechsel freigegeben

const squash = (s) => s.replace(/\s+/g, " ").trim();

function pdfFrame(file, page) {
  docUrl = URL.createObjectURL(new Blob([file], { type: "application/pdf" }));
  return Object.assign(document.createElement("iframe"),
    { className: "viewer-frame", title: "PDF-Vorschau", src: `${docUrl}#page=${page}&view=FitH&navpanes=0` });
}

/** Text des Absatzes, die gesuchte Stelle darin markiert. */
function markedText(raw, wanted) {
  const text = squash(raw);
  const at = wanted ? text.indexOf(wanted) : -1;
  return at < 0 ? esc(raw) : `${esc(text.slice(0, at))}<mark>${esc(wanted)}</mark>${esc(text.slice(at + wanted.length))}`;
}

function textHtml(blocks, wanted) {
  let last = null;
  return blocks.map((b) => {
    const head = b.location && b.location !== last ? label(esc(b.location)) : "";
    last = b.location;
    return `${head}<p translate="no">${markedText(b.text, wanted)}</p>`;
  }).join("");
}

/** cite: Fundstelle {document, location, text} oder null für das erste Dokument. */
export function renderDocument(t, cite) {
  const pane = $("pane-doc");
  const doc = t.docs.find((d) => d.name === cite?.document) || t.docs[0];
  if (docUrl) { URL.revokeObjectURL(docUrl); docUrl = null; }
  const options = t.docs.map((d, i) => `<option value="${i}"${d === doc ? " selected" : ""}>${esc(d.name)}</option>`).join("");
  pane.innerHTML = `<select class="input doc-select" aria-label="Dokument wählen">${options}</select>`
    + (cite?.text ? `<div class="cite"><span class="source">${esc(place(cite))}</span><br>„${esc(squash(cite.text))}“</div>` : "");
  if (/\.pdf$/i.test(doc.name)) {
    pane.append(pdfFrame(doc.file, cite?.location.match(/^Seite (\d+)/)?.[1] || 1));
    return;
  }
  const html = textHtml(doc.blocks || [], cite ? squash(cite.text) : "");
  pane.insertAdjacentHTML("beforeend", `<div class="doc-text">${html || '<span class="hint">Kein Text vorhanden.</span>'}</div>`);
  pane.querySelector("mark")?.scrollIntoView({ block: "center" });
}
