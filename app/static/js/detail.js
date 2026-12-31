// Detailansicht rechts: ansehen, bearbeiten, anlegen, löschen
import { $, confirmed, disarm, esc, optionsHtml, showError } from "./dom.js";
import { renderAnalysis } from "./analysis.js";
import { api, texts } from "./api.js";
import { readCustomInputs, renderCustomInputs } from "./custom-fields.js";
import { showDate, todayIso } from "./format.js";
import { canEdit, isAdmin, lightOf, PHASE_HELP, PHASES, state, STATUS, withItem, withoutId } from "./state.js";
import { renderTable } from "./table.js";
import { showTranslations } from "./translations.js";
import { initVotes, renderVotes } from "./votes.js";

const INPUTS = ["title", "client", "status", "phase", "owner", "deadline", "discovered", "volume_eur", "source", "url", "notes"];
const form = $("detail");
const LANGUAGE_HINT = {
  de: "Notiz und eigene Textfelder sind hier deutsch. Was Sie ändern, wird ins Englische übersetzt und ersetzt dort die bisherige Fassung.",
  en: "Notiz und eigene Textfelder sind hier englisch. Was Sie ändern, wird ins Deutsche übersetzt und ersetzt dort die bisherige Fassung.",
};
let changed = false;   // Eingaben, die noch nicht gespeichert sind

const showPhaseHelp = () => { $("phase-help").textContent = PHASE_HELP[form.elements.phase.value]; };

/** Eingaben und Knöpfe an die Rechte des Nutzers anpassen. */
export function renderRights() {
  const editable = canEdit();
  form.querySelectorAll(".input").forEach((input) => { input.disabled = !editable; });
  form.querySelector("[type=submit]").hidden = !editable;
  $("cancel").textContent = editable ? "Abbrechen" : "Schließen";
  $("delete").hidden = !isAdmin() || !state.selectedId;
  $("add").hidden = !editable;
  $("import").hidden = !editable;
  $("upload").hidden = !editable;
  $("remove-examples").hidden = !isAdmin();
  renderAnalysis();
}

/** Formular füllen und zeigen. Ohne id ist es ein neuer Eintrag. */
function show(tender, heading) {
  state.selectedId = tender.id ?? null;
  changed = false;
  $("detail-language").textContent = LANGUAGE_HINT[texts.language];
  showTranslations($("detail-translations"), () => (tender.id ? api.translations(tender.id) : Promise.resolve(null)));
  INPUTS.forEach((name) => { form.elements[name].value = tender[name] ?? ""; });
  $("detail-title").innerHTML = tender.id ? `<strong translate="no">${esc(tender.title)}</strong><span class="sub">${
    esc([tender.client, tender.deadline && `Abgabe ${showDate(tender.deadline)}`].filter(Boolean).join(" · "))}</span>` : "";
  $("edit").open = !tender.id || !lightOf(tender);   // mit Auswertung steht das Wichtigste schon oben
  showPhaseHelp();
  renderVotes();
  renderCustomInputs(tender.custom);
  $("detail-heading").textContent = heading;
  $("open-link").hidden = !tender.url;
  if (tender.url) $("open-link").href = tender.url;
  disarm($("delete"));
  renderRights();
  $("detail-msg").textContent = "";
  form.hidden = false;
  $("detail-empty").hidden = true;
  renderTable();
}

export function openTender(id) {
  show(state.tenders.find((t) => t.id === id), "Details");
  if (matchMedia("(max-width: 1100px)").matches) $("viewer").scrollIntoView();
}

function openNew() {
  show({ status: "entdeckt", phase: "forming", discovered: todayIso() }, "Neue Ausschreibung");
  form.elements.title.focus();
}

/** Nach dem Umschalten der Sprache, sobald nichts Ungespeichertes mehr offen ist. */
export async function syncLanguage() {
  if (texts.language === Lang.current || !state.userId || (changed && !form.hidden)) return;
  texts.language = Lang.current;
  try {
    state.tenders = await api.list();
  } catch (err) { showError("list-msg", err); return; }
  renderTable();
  if (form.hidden) return;
  if (state.selectedId) openTender(state.selectedId); else $("detail-language").textContent = LANGUAGE_HINT[texts.language];
}

export function closeDetail() {
  state.selectedId = null;
  form.hidden = true;
  $("detail-empty").hidden = false;
  $("detail-heading").textContent = "Details";
  renderTable();
  changed = false;
  syncLanguage();
}

function read() {
  const t = Object.fromEntries(INPUTS.map((name) => [name, form.elements[name].value.trim()]));
  if (!t.title) throw new Error("Bitte einen Titel eintragen.");
  if (form.elements.volume_eur.validity.badInput) throw new Error("Das Volumen muss eine Zahl sein.");
  t.volume_eur = t.volume_eur === "" ? null : Number(t.volume_eur);
  t.deadline ||= null;
  t.discovered ||= todayIso();
  t.custom = readCustomInputs();
  return t;
}

async function save(e) {
  e.preventDefault();
  const button = form.querySelector("[type=submit]");
  button.disabled = true;
  try {
    const id = state.selectedId;
    const saved = id ? await api.update(id, read()) : await api.create(read());
    state.tenders = withItem(state.tenders, saved);
    openTender(saved.id);
    await syncLanguage();
    $("detail-msg").textContent = "Gespeichert.";
  } catch (err) {
    showError("detail-msg", err);
  } finally {
    button.disabled = false;
  }
}

async function remove() {
  if (!confirmed($("delete"), "Wirklich löschen?")) return;
  const id = state.selectedId;
  try {
    await api.remove(id);
    state.tenders = withoutId(state.tenders, id);
    closeDetail();
  } catch (err) { showError("detail-msg", err); }
}

export function initDetail() {
  form.elements.status.innerHTML = optionsHtml(Object.entries(STATUS));
  form.elements.phase.innerHTML = optionsHtml(Object.entries(PHASES));
  form.elements.phase.addEventListener("change", showPhaseHelp);
  form.addEventListener("input", () => { changed = true; });
  document.addEventListener("lang:change", syncLanguage);
  form.addEventListener("submit", save);
  $("add").addEventListener("click", openNew);
  $("cancel").addEventListener("click", closeDetail);
  $("delete").addEventListener("click", remove);
  initVotes();
}
