// Tabelle mit Filter, Suche und Sortierung
import { $, EMPTY, esc } from "./dom.js";
import { daysUntil, remainingText, showDate, showEuro, showNumber } from "./format.js";
import { countsText, LEVELS, lightHtml } from "./risk.js";
import { lightOf, PHASE_HELP, PHASES, state, STATUS, VOTES } from "./state.js";

const FILTERS = {
  aktuell: ["Aktuell", ["entdeckt", "evaluierung"]],
  entdeckt: ["Entdeckt", ["entdeckt"]],
  evaluierung: ["In Evaluierung", ["evaluierung"]],
  entschieden: ["Entschieden", ["bid", "no_bid"]],
  alle: ["Alle", Object.keys(STATUS)],
};
const COLUMNS = [["title", "Ausschreibung"], ["risk", "Vertragsrisiko"], ["status", "Status"], ["phase", "Phase"], ["votes", "Rückmeldung"], ["deadline", "Abgabefrist"],
  ["volume_eur", "Volumen"]];
const SOON_DAYS = 7;
const DEFAULT_SORT = { key: "deadline", dir: 1 };

function deadlineCell(t) {
  if (!t.deadline) return `<td>${EMPTY}</td>`;
  const days = daysUntil(t.deadline);
  const open = t.status !== "no_bid";
  const soon = open && days >= 0 && days <= SOON_DAYS;
  return `<td class="nowrap${soon ? " soon" : ""}">${showDate(t.deadline)}${open ? `<span class="sub">${remainingText(days)}</span>` : ""}</td>`;
}

// Wonach eine Spalte sortiert: Status und Phase nach ihrer Reihenfolge, Risiko mit dem höchsten zuerst, Rückmeldungen nach Zahl der offenen Antworten
function sortValue(t, key) {
  if (key === "status") return Object.keys(STATUS).indexOf(t.status);
  if (key === "phase") return Object.keys(PHASES).indexOf(t.phase);
  if (key === "risk") return lightOf(t)?.level && Object.keys(LEVELS).indexOf(lightOf(t).level);
  if (key === "votes") return state.departments.filter((d) => !t.votes[d.id]).length;
  return key in t ? t[key] : t.custom[key];
}

function sorted(list) {
  const { key, dir } = state.sort;
  const missing = (v) => v === undefined || v === null || v === "";
  return [...list].sort((a, b) => {
    const x = sortValue(a, key), y = sortValue(b, key);
    if (missing(x) || missing(y)) return missing(x) - missing(y);   // leere Werte immer unten
    return dir * (typeof x === "string" ? x.localeCompare(y, "de") : x - y);
  });
}

function matches(t) {
  const q = state.search.trim().toLowerCase();
  return !q || [t.title, t.client, t.source, t.owner, t.notes, PHASES[t.phase], ...Object.values(t.custom)].some((s) => String(s).toLowerCase().includes(q));
}

const tableFields = () => state.fields.filter((f) => f.in_table);

function customCell(f, value) {
  if (value === undefined || value === null) return `<td>${EMPTY}</td>`;
  if (f.type === "boolean") return `<td>${value ? "Ja" : "Nein"}</td>`;
  if (f.type === "number") return `<td class="nowrap num">${showNumber(value)}</td>`;
  if (f.type === "date") return `<td class="nowrap">${showDate(value)}</td>`;
  return `<td translate="no">${esc(value)}</td>`;
}

// Vier Striche, gefüllt bis zur aktuellen Phase
function phaseBars(phase) {
  const reached = Object.keys(PHASES).indexOf(phase);
  const bars = Object.keys(PHASES).map((_, i) => `<i${i <= reached ? ' class="on"' : ""}></i>`).join("");
  return `<span class="phase" aria-hidden="true">${bars}</span>`;
}
const phaseCell = (phase) => `<td class="nowrap" title="${PHASE_HELP[phase]}">${PHASES[phase]}${phaseBars(phase)}</td>`;

// Eine Zeile je Abteilung, damit alle sehen, wer anbieten will
function votesCell(votes) {
  return `<td>${state.departments.map((d) => {
    const vote = votes[d.id] ?? "offen";
    return `<span class="vote ${vote}"><b>${VOTES[vote]}</b> <span class="vote-name" title="${esc(d.name)}">${esc(d.name)}</span></span>`;
  }).join("")}</td>`;
}

function riskCell(t) {
  const light = lightOf(t);
  if (state.running[t.id]) return `<td>${lightHtml(null, "Wird analysiert")}<span class="sub">${esc(state.running[t.id])}</span></td>`;
  if (!light) return `<td class="nowrap">${lightHtml(null, "Nicht analysiert")}</td>`;
  return `<td>${lightHtml(light.level, LEVELS[light.level] || "Ohne Farbe")}<span class="sub">${countsText(light)}${light.gaps.length ? ", Prüfung unvollständig" : ""}</span></td>`;
}

/** Einstufung der Unterlagen, soweit eindeutig. */
const verdictTag = (t) => (["RFI", "RFP"].includes(lightOf(t)?.verdict) ? `<span class="tag">${lightOf(t).verdict}</span> ` : "");

function row(t) {
  return `<tr data-id="${esc(t.id)}" class="${t.id === state.selectedId ? "selected" : ""}">
    <td class="title"><button type="button" translate="no">${esc(t.title)}</button>${t.example ? ' <span class="tag">Beispiel</span>' : ""}
      <span class="sub">${verdictTag(t)}${esc(t.client)}</span></td>
    ${riskCell(t)}
    <td><span class="state ${t.status}">${STATUS[t.status]}</span><span class="sub nowrap">entdeckt ${showDate(t.discovered)}</span></td>
    ${phaseCell(t.phase)}
    ${votesCell(t.votes)}
    ${deadlineCell(t)}
    <td class="nowrap num">${t.volume_eur === null ? EMPTY : showEuro(t.volume_eur)}</td>${tableFields().map((f) => customCell(f, t.custom[f.id])).join("")}</tr>`;
}

function renderFilters(found) {
  const count = (statuses) => found.filter((t) => statuses.includes(t.status)).length;
  $("filters").innerHTML = Object.entries(FILTERS).map(([key, [label, statuses]]) =>
    `<button type="button" data-filter="${key}" aria-pressed="${key === state.filter}">${label} ${count(statuses)}</button>`).join("");
}

function renderHead() {
  const columns = [...COLUMNS, ...tableFields().map((f) => [f.id, f.name])];
  if (!columns.some(([key]) => key === state.sort.key)) state.sort = DEFAULT_SORT;   // Feld wurde entfernt
  const up = state.sort.dir === 1;
  $("head").innerHTML = columns.map(([key, label]) => {
    const active = state.sort.key === key;
    return `<th scope="col"${active ? ` aria-sort="${up ? "ascending" : "descending"}"` : ""}>`
      + `<button type="button" data-sort="${key}">${esc(label)}${active ? (up ? " ↑" : " ↓") : ""}</button></th>`;
  }).join("");
}

export function renderTable() {
  const found = state.tenders.filter(matches);
  renderFilters(found);
  renderHead();
  const visible = sorted(found.filter((t) => FILTERS[state.filter][1].includes(t.status)));
  $("rows").innerHTML = visible.map(row).join("");
  $("empty").hidden = visible.length > 0;
  $("empty").textContent = state.tenders.length ? "Keine Ausschreibung passt zu Filter und Suche." : "Noch keine Ausschreibungen eingetragen.";
  $("example-note").hidden = !state.tenders.some((t) => t.example);
}

export function initTable(onSelect) {
  $("phase-list").innerHTML = Object.entries(PHASES).map(([key, name]) =>
    `<div><dt>${name}${phaseBars(key)}</dt><dd>${PHASE_HELP[key]}</dd></div>`).join("");
  $("filters").addEventListener("click", (e) => {
    const key = e.target.closest("[data-filter]")?.dataset.filter;
    if (!key) return;
    state.filter = key;
    renderTable();
    $("filters").querySelector(`[data-filter="${key}"]`).focus();
  });
  $("head").addEventListener("click", (e) => {
    const key = e.target.closest("[data-sort]")?.dataset.sort;
    if (!key) return;
    state.sort = { key, dir: state.sort.key === key ? -state.sort.dir : 1 };
    renderTable();
    $("head").querySelector(`[data-sort="${key}"]`).focus();
  });
  $("search").addEventListener("input", (e) => { state.search = e.target.value; renderTable(); });
  $("rows").addEventListener("click", (e) => {
    const id = e.target.closest("tr")?.dataset.id;
    if (id) onSelect(id);
  });
}
