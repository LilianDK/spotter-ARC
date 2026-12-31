// Frühere Legal-Kommentare: hochladen, je Organisation verwalten, Prompt für den Abgleich
import { asIs, $, count, errorHtml, esc, okHtml, settings } from "../dom.js";
import { api } from "../api.js";
import { state } from "../state.js";
import { onOpen, setOpen } from "./accordion.js";

const orgs = () => state.legal.organisations;
let busy = false;

/** Auswahl für den Abgleich: "all", "none" oder ID einer Organisation. */
const scope = () => {
  const saved = settings.get("legal-scope", "all");
  return saved === "none" || orgs().some((o) => o.id === saved) ? saved : "all";
};

/** Einwände für den Abgleich mit Herkunft, passend zur gewählten Organisation. */
export function selectedPoints() {
  const chosen = scope();
  if (chosen === "none") return [];
  return orgs().filter((o) => chosen === "all" || o.id === chosen)
    .flatMap((o) => o.documents.flatMap((d) => d.points.map((p) => ({ ...p, organisation: o.name, document: d.name }))));
}

const option = (value, text) => `<option value="${esc(value)}">${esc(text)}</option>`;

const pointHtml = (p) => `<li><strong translate="no">${esc(p.topic)}</strong>: ${asIs(p.objection)}${p.position ? ` Verlangt wurde: ${esc(p.position)}` : ""}
      <span class="question-why">„${esc(p.quote)}“ ${esc(p.location)}</span></li>`;

const documentHtml = (d) => `<details class="part">
    <summary>${esc(d.name)} <span class="acc-meta label">${count(d.points.length, "Einwand", "Einwände")}</span></summary>
    <div class="part-body"><ul>${d.points.map(pointHtml).join("")}</ul>
    <div class="part-tools"><button class="secondary" type="button" data-remove="${esc(d.id)}">Entfernen</button></div></div></details>`;

export function renderLegal() {
  $("legal-count").textContent = orgs().flatMap((o) => o.documents).reduce((n, d) => n + d.points.length, 0);
  $("legal-names").innerHTML = orgs().map((o) => `<option value="${esc(o.name)}">`).join("");
  $("legal-scope").innerHTML = option("all", "Alle Organisationen") + orgs().map((o) => option(o.id, o.name)).join("") + option("none", "Kein Abgleich");
  $("legal-scope").value = scope();
  $("legal-list").innerHTML = orgs().map((o) => `<span class="label">${esc(o.name)}</span>${o.documents.map(documentHtml).join("")}`).join("")
    || '<p class="hint">Noch keine Kommentare vorhanden. Ohne sie entfällt der Abgleich.</p>';
}

const message = (html) => { $("legal-msg").innerHTML = html; };

async function readFile(file) {
  const { chunks } = await api.extractLegal(file);
  const points = [];
  let rejected = 0;
  const failed = [];
  for (const [i, blocks] of chunks.entries()) {
    message(`${esc(file.name)}: Einwände lesen ${i + 1}/${chunks.length} …`);
    try {
      const r = await api.legalPoints(file.name, blocks);
      points.push(...r.points);
      rejected += r.rejected;
    } catch (err) {
      if (err.fatal) throw err;
      failed.push(`Textpaket ${i + 1}: ${err.message}`);
    }
  }
  return { points, rejected, failed };
}

/** Eine Datei einlesen und ihre Einwände speichern. Liefert die Meldung dazu. */
async function importFile(organisation, file) {
  message(`${esc(file.name)} wird gelesen …`);
  try {
    const { points, rejected, failed } = await readFile(file);
    if (points.length) state.legal = await api.addLegal(organisation, file.name, points);
    const extra = (rejected ? `, ${rejected} ohne nachweisbares Zitat verworfen` : "") + (failed.length ? `, nicht gelesen: ${failed.map(esc).join("; ")}` : "");
    return (points.length ? okHtml(`${file.name}: ${points.length} Einwände gespeichert`) : errorHtml(`${file.name}: keine Einwände gefunden`)) + extra;
  } catch (err) {
    return errorHtml(`${file.name}: ${err.message}`);
  }
}

async function upload(files) {
  const organisation = $("legal-org").value.trim();
  if (!organisation) { message(errorHtml("Bitte zuerst die Organisation eintragen.")); $("legal-org").focus(); return; }
  if (busy || !files.length) return;
  busy = true;
  $("legal-pick").disabled = true;
  const notes = [];
  for (const file of files) notes.push(await importFile(organisation, file));
  busy = false;
  $("legal-pick").disabled = false;
  renderLegal();
  message(notes.join("<br>"));
}

async function savePrompt(text) {
  try {
    state.legal = await api.saveLegalPrompt(text);
    $("legal-prompt").value = state.legal.prompt;
    $("legal-prompt-msg").innerHTML = okHtml("Gespeichert.");
  } catch (err) {
    $("legal-prompt-msg").innerHTML = errorHtml(err.message);
  }
}

export function initLegal() {
  $("legal-pick").addEventListener("click", () => {
    if ($("legal-org").value.trim()) $("legal-file").click(); else upload([]);
  });
  $("legal-file").addEventListener("change", (e) => { upload([...e.target.files]); e.target.value = ""; });
  $("legal-scope").addEventListener("change", (e) => settings.set("legal-scope", e.target.value));
  $("legal-list").addEventListener("click", async (e) => {
    const b = e.target.closest("[data-remove]");
    if (!b) return;
    if (!b.dataset.sure) { b.dataset.sure = "1"; b.textContent = "Wirklich entfernen?"; return; }   // erst der zweite Klick löscht
    try {
      state.legal = await api.removeLegal(b.dataset.remove);
      renderLegal();
      message("");
    } catch (err) {
      message(errorHtml(err.message));
    }
  });
  $("legal-save").addEventListener("click", () => savePrompt($("legal-prompt").value));
  $("legal-reset").addEventListener("click", () => savePrompt(""));
  $("legal-cancel").addEventListener("click", () => setOpen("legal", false));
  onOpen("legal", () => { $("legal-prompt").value = state.legal.prompt; $("legal-prompt-msg").textContent = ""; });
}
