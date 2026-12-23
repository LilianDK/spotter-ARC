// Ausschreibung in die Übersicht aufnehmen. Angelegt wird erst, wenn OK gedrückt wird.
import { $, errorHtml, esc, okHtml } from "../dom.js";
import { api } from "../api.js";
import { amount } from "../report.js";
import { saveFile } from "../opportunity-file.js";
import { hint, label, refs } from "./html.js";

const MAX_NOTES = 10000;   // Grenze der Übersicht
const field = (label, name, attrs = "", extra = "") => `<label for="sp-${name}">${label}</label><div><input id="sp-${name}" class="input" data-entry="${name}" ${attrs}>${extra}</div>`;

function linkedHtml(t) {
  return `${label("Eintrag in der Übersicht")}<p>${okHtml(`${t.created ? "Angelegt" : "Gehört zu"}: ${t.tender.title}.`)}
    <a href="../#ausschreibung-${encodeURIComponent(t.tender.id)}">In der Übersicht öffnen</a></p>`;
}

export function spotterHtml(t) {
  if (t.tender) return linkedHtml(t);
  const source = t.overview.deadline_sources.length ? `<span class="hint">Quelle: ${refs(t, { sources: t.overview.deadline_sources })}</span>` : "";
  return `${label("Eintrag in der Übersicht")}
    <p class="hint">Bitte prüfen und bei Bedarf ändern. Angelegt wird der Eintrag erst mit OK, mit Status „Entdeckt“. Die Auswertung mit Risiko-Ampel und Management-Bericht hängt dann daran.</p>
    <form id="spotter-form" novalidate><div class="form-grid">
      ${field("Titel", "title", 'maxlength="300"')}
      ${field("Auftraggeber", "client", 'maxlength="200"')}
      ${field("Abgabefrist", "deadline", 'type="date"', source)}
      ${field("Volumen (€)", "volume_eur", 'type="number" min="0" step="any"')}
      ${field("Quelle", "source", 'maxlength="200"')}
      ${field("Link", "url", 'type="url" maxlength="2000" placeholder="z. B. Seite im Vergabeportal"')}
      <label for="sp-notes">Notiz</label><textarea id="sp-notes" class="input" data-entry="notes" rows="7" maxlength="${MAX_NOTES}"></textarea>
    </div><div id="spotter-msg" class="msg">${t.spotterError ? errorHtml(t.spotterError) : ""}</div>
    <div class="panel-foot"><button class="primary" type="submit"${t.sending ? " disabled" : ""}>${t.sending ? "Wird angelegt …" : "OK, in die Übersicht aufnehmen"}</button></div></form>`;
}

export function fillEntry(t) {
  document.querySelectorAll("#pane-overview [data-entry]").forEach((el) => { el.value = t.entry?.[el.dataset.entry] ?? ""; });
}

async function createEntry(t) {
  const entry = { ...t.entry, deadline: t.entry.deadline || null, volume_eur: amount(t.entry.volume_eur), analysis_id: t.fileId };
  const { id, title } = await api.createTender(entry);
  t.tender = { id, title };
  t.created = true;
}

export function initSpotter(current, render) {
  const pane = $("pane-overview");
  pane.addEventListener("input", (e) => {
    const t = current();
    if (t?.entry && e.target.dataset.entry) t.entry[e.target.dataset.entry] = e.target.value;
  });
  // Berichtigte Angaben wie Auftraggeber oder Frist auch ins Opportunity File übernehmen
  pane.addEventListener("change", async (e) => {
    const t = current();
    if (!t?.entry || !e.target.dataset.entry || !t.fileId || t.running) return;
    await saveFile(t);
    if (t.fileError) render();
  });
  pane.addEventListener("submit", async (e) => {
    e.preventDefault();
    const t = current();
    if (!t || t.sending || t.tender) return;
    if ([...e.target.elements].some((el) => el.validity.badInput)) {
      $("spotter-msg").innerHTML = errorHtml("Frist oder Volumen ist nicht richtig ausgefüllt.");
      return;
    }
    t.sending = true;
    t.spotterError = null;
    render();
    try {
      await createEntry(t);
    } catch (err) {
      t.spotterError = err.message;
    }
    t.sending = false;
    render();
  });
}
