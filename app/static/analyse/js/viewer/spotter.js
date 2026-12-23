// Ausschreibung in die Übersicht aufnehmen. Angelegt wird erst, wenn OK gedrückt wird.
import { $, errorHtml, esc, okHtml } from "../dom.js";
import { api } from "../api.js";
import { amount, publishReport } from "../report.js";
import { saveFile } from "../opportunity-file.js";
import { hint, label, refs } from "./html.js";

const MAX_NOTES = 10000;   // Grenze der Übersicht
const field = (label, name, attrs = "", extra = "") => `<label for="sp-${name}">${label}</label><div><input id="sp-${name}" class="input" data-entry="${name}" ${attrs}>${extra}</div>`;

/** Hinweis, wenn der Link zum Bericht nur auf diesem Rechner funktioniert. */
function localLinkHint(reportUrl) {
  if (!reportUrl) return "";
  const { host, hostname } = new URL(reportUrl);
  return ["localhost", "127.0.0.1"].includes(hostname)
    ? hint(`Der Link zum Bericht zeigt auf ${esc(host)} und funktioniert nur auf diesem Rechner. Für andere in der .env <code>PUBLIC_URL</code> setzen.`)
    : "";
}

function createdHtml(t) {
  const link = ' <a href="../" target="_blank" rel="noopener">Übersicht öffnen</a>';
  return `${label("Eintrag in der Übersicht")}<p>${okHtml(`Angelegt: ${t.spotter.title}.`)}${link}</p>${localLinkHint(t.reportUrl)}`;
}

export function spotterHtml(t) {
  if (t.spotter) return createdHtml(t);
  const source = t.overview.deadline_sources.length ? `<span class="hint">Quelle: ${refs(t, { sources: t.overview.deadline_sources })}</span>` : "";
  return `${label("Eintrag in der Übersicht")}
    <p class="hint">Bitte prüfen und bei Bedarf ändern. Angelegt wird der Eintrag erst mit OK, mit Status „Entdeckt“. Dabei wird auch der Management-Bericht abgelegt und verlinkt. Lesen kann ihn jeder angemeldete Nutzer.</p>
    <form id="spotter-form" novalidate><div class="form-grid">
      ${field("Titel", "title", 'maxlength="300"')}
      ${field("Auftraggeber", "client", 'maxlength="200"')}
      ${field("Abgabefrist", "deadline", 'type="date"', source)}
      ${field("Volumen (€)", "volume_eur", 'type="number" min="0" step="any"')}
      ${field("Quelle", "source", 'maxlength="200"')}
      ${field("Link", "url", 'type="url" maxlength="2000" placeholder="leer = Link zum Management-Bericht"')}
      <label for="sp-notes">Notiz</label><textarea id="sp-notes" class="input" data-entry="notes" rows="7" maxlength="${MAX_NOTES}"></textarea>
    </div><div id="spotter-msg" class="msg">${t.spotterError ? errorHtml(t.spotterError) : ""}</div>
    <div class="panel-foot"><button class="primary" type="submit"${t.sending ? " disabled" : ""}>${t.sending ? "Wird angelegt …" : "OK, in die Übersicht aufnehmen"}</button></div></form>`;
}

export function fillEntry(t) {
  document.querySelectorAll("#pane-overview [data-entry]").forEach((el) => { el.value = t.entry?.[el.dataset.entry] ?? ""; });
}

/** Bericht ablegen und den Eintrag mit Link darauf anlegen. Ein eigener Link bleibt, der Bericht steht dann in der Notiz. */
async function createEntry(t) {
  const entry = { ...t.entry, deadline: t.entry.deadline || null, volume_eur: amount(t.entry.volume_eur) };
  if (t.analysis) {
    t.reportUrl = await publishReport(t);
    if (!entry.url) entry.url = t.reportUrl;
    else entry.notes = `Management-Bericht: ${t.reportUrl}\n${entry.notes}`.slice(0, MAX_NOTES);
  }
  return { ...(await api.createTender(entry)), title: entry.title };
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
    if (!t || t.sending || t.spotter) return;
    if ([...e.target.elements].some((el) => el.validity.badInput)) {
      $("spotter-msg").innerHTML = errorHtml("Frist oder Volumen ist nicht richtig ausgefüllt.");
      return;
    }
    t.sending = true;
    t.spotterError = null;
    render();
    try {
      t.spotter = await createEntry(t);
    } catch (err) {
      t.spotterError = err.message;
    }
    t.sending = false;
    render();
  });
}
