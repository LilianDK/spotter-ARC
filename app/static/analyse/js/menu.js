// Menü „Gespeicherte Auswertungen“ in der Kopfzeile beider Seiten: alle bisher ausgewerteten Ausschreibungen öffnen oder löschen
import { $, errorHtml, esc } from "./dom.js";
import { api } from "./api.js";
import { state, VERDICTS } from "./state.js";

const FILTER_FROM = 7;   // ab so vielen Einträgen erscheint das Suchfeld

const PANEL = `<div class="menu-head"><strong>Bisher ausgewertete Ausschreibungen</strong>
    <input id="menu-filter" class="input" type="search" placeholder="Titel oder Auftraggeber suchen" aria-label="Ausschreibungen durchsuchen"></div>
  <div id="menu-msg" class="msg"></div><div id="menu-list"></div>
  <p class="hint">Gespeichert sind Auswertung, Notizen und der ausgelesene Text der Unterlagen, sichtbar für alle Nutzer.</p>`;

let files = [];
let options = {};

export const fileUrl = (id) => `opportunity.html?id=${encodeURIComponent(id)}`;

const day = (iso) => new Date(iso).toLocaleDateString(Lang.locale, { day: "2-digit", month: "2-digit", year: "numeric" });

function rowHtml(f) {
  const facts = [f.client, VERDICTS[f.verdict], f.deadline && `Abgabe ${day(f.deadline)}`, `Stand ${day(f.saved_at)}`].filter(Boolean);
  const target = f.id === options.current ? ' aria-current="page"' : options.newTab ? ' target="_blank" rel="noopener"' : "";
  return `<div class="file-row"><a href="${fileUrl(f.id)}"${target}><strong translate="no">${esc(f.title)}</strong><span class="sub">${esc(facts.join(" · "))}</span></a>
    ${state.admin ? `<button class="secondary" type="button" data-remove="${esc(f.id)}" aria-label="${esc(f.title)} löschen">Löschen</button>` : ""}</div>`;
}

function render() {
  const wanted = $("menu-filter").value.trim().toLowerCase();
  const found = files.filter((f) => `${f.title} ${f.client}`.toLowerCase().includes(wanted));
  $("menu-count").textContent = files.length;
  $("menu-filter").hidden = files.length < FILTER_FROM && !wanted;
  $("menu-list").innerHTML = found.map(rowHtml).join("")
    || `<p class="hint">${files.length ? "Keine Ausschreibung passt zur Suche." : "Noch keine Ausschreibung ausgewertet."}</p>`;
}

/** Liste neu laden, z. B. nach einer Auswertung. */
export async function loadMenu() {
  try {
    files = await api.getOpportunities();
    $("menu-msg").textContent = "";
    render();
  } catch (err) {
    $("menu-msg").innerHTML = errorHtml(err.message);
  }
}

async function remove(id) {
  try {
    files = await api.removeOpportunity(id);
    render();
    options.onRemove?.(id);
  } catch (err) {
    $("menu-msg").innerHTML = errorHtml(err.message);
  }
}

function setOpen(open) {
  $("menu").hidden = !open;
  $("menu-toggle").setAttribute("aria-expanded", String(open));
  if (open) loadMenu();
}

/** newTab: Einträge in neuem Tab öffnen, damit eine laufende Auswertung nicht abbricht. current: Kennung der offenen Seite. */
export function initMenu(settings) {
  options = settings;
  $("menu").innerHTML = PANEL;
  $("menu-toggle").addEventListener("click", () => setOpen($("menu").hidden));
  $("menu-filter").addEventListener("input", render);
  document.addEventListener("lang:change", render);   // Datum in der Schreibweise der Sprache
  $("menu-list").addEventListener("click", (e) => {
    const b = e.target.closest("[data-remove]");
    if (!b) return;
    if (!b.dataset.sure) { b.dataset.sure = "1"; b.textContent = "Mit allen Notizen löschen?"; return; }   // erst der zweite Klick löscht
    e.stopPropagation();   // die Zeile verschwindet, der Klick gälte sonst als außerhalb
    remove(b.dataset.remove);
  });
  document.addEventListener("click", (e) => { if (!$("menu").hidden && !e.target.closest("#menu, #menu-toggle")) setOpen(false); });
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || $("menu").hidden) return;
    setOpen(false);
    $("menu-toggle").focus();
  });
  loadMenu();
}
