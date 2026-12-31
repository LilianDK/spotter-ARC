// Inhalt des Opportunity Files, geordnet nach dem, was für das Angebot gebraucht wird
import { asIs, count, esc } from "../dom.js";
import { VERDICTS } from "../state.js";
import { hint, label, points, refs } from "../viewer/html.js";
import { taskHtml } from "./progress.js";

const NOTHING = hint("In den Unterlagen nichts gefunden.");
const TASKS = ["muss", "nachweise", "deliverables", "kompetenzen", "soll"];   // Bestandteile der Arbeitsliste
const TERMS = ["vertragsmodell", "haftung", "strafen", "ip", "zahlung", "kuendigung", "compliance"];

const date = (iso) => new Date(iso).toLocaleDateString(Lang.locale, { day: "2-digit", month: "2-digit", year: "numeric" });

// ---------- Kopf ----------
/** Tage bis zur Abgabe, nach Kalendertagen am Ort des Lesers. */
function daysLeft(deadline) {
  const [y, m, d] = deadline.split("-").map(Number);
  const now = new Date();
  const days = Math.round((Date.UTC(y, m - 1, d) - Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())) / 86400000);
  if (days < 0) return "abgelaufen";
  return days === 0 ? "heute" : `noch ${count(days, "Tag", "Tage")}`;
}

export function headHtml(t, savedAt) {
  const facts = [
    ["Einstufung", VERDICTS[t.verdict] || VERDICTS.unklar],
    ["Auftraggeber", t.client || "nicht erkannt"],
    ["Abgabefrist", t.deadline ? `${date(t.deadline)} (${daysLeft(t.deadline)})` : "nicht erkannt"],
    ["Volumen", t.volume_eur == null ? "nicht genannt" : `${t.volume_eur.toLocaleString(Lang.locale)} €`],
    ["Stand", date(savedAt)],
  ];
  return `<h1 translate="no">${esc(t.title)}</h1><dl class="facts">${facts.map(([k, v]) => `<div><dt class="label">${k}</dt><dd>${esc(v)}</dd></div>`).join("")}<div><dt class="label">Vertragsrisiko</dt><dd id="risk-fact"></dd></div></dl>
    <p class="lead">Arbeitsgrundlage für das Angebot. Von einem lokalen Sprachmodell erstellt, es kann Anforderungen übersehen oder falsch deuten. Vor der Abgabe anhand der Unterlagen prüfen.</p>
    ${t.warnings.length ? `<details class="notice warn"><summary>${count(t.warnings.length, "Hinweis", "Hinweise")} zur Auswertung, Angaben können fehlen</summary><ul>${t.warnings.map((w) => `<li>${esc(w)}</li>`).join("")}</ul></details>` : ""}`;
}

// ---------- Bausteine ----------
const itemHtml = (t, i) => `${i.label ? `<strong translate="no">${esc(i.label)}</strong> ` : ""}${asIs(i.text)} ${refs(t, i)}${i.unverified ? ' <span class="no-source">Zahl prüfen</span>' : ""}`;

/** Alle Angaben zu einem Bestandteil, gleichlautende einmal. Ohne sie die verdichteten aus dem Bericht. */
function all(t, key) {
  const items = t.details[key] || t.content[key] || t.contract[key] || [];
  return [...new Map(items.map((i) => [`${i.label}|${i.text}`, i])).values()];
}

const condensed = (t, key) => t.content[key] || t.contract[key] || [];
const list = (t, items) => (items.length ? `<ul>${items.map((i) => `<li>${itemHtml(t, i)}</li>`).join("")}</ul>` : NOTHING);
const taskText = (i) => [i.label, i.text].filter(Boolean).join(": ");
const taskList = (rows) => `<ul class="tasks">${rows.join("")}</ul>`;

// ---------- Abschnitte ----------
const briefing = (t, titles) => points(t, "Worum geht es?", t.summary)
  + ["aufgabe", "scope"].map((key) => label(titles[key]) + list(t, condensed(t, key))).join("");

const dates = (t) => list(t, all(t, "termine"));

function criteria(t) {
  const items = all(t, "kriterien");
  return items.length ? `<ul class="bars">${items.map((i) => {
    const share = i.label.match(/(\d{1,3})(?:[.,]\d+)?\s*(?:%|Prozent)/)?.[1];
    return `<li>${itemHtml(t, i)}${share ? `<div class="bar"><i style="width:${Math.min(Number(share), 100)}%"></i></div>` : ""}</li>`;
  }).join("")}</ul>` : NOTHING;
}

function tasks(t, titles, progress) {
  const known = new Set();
  const groups = TASKS.map((key) => {
    const rows = all(t, key).map((i) => {
      known.add(`${key}|${taskText(i)}`);
      return taskHtml(progress, key, taskText(i), itemHtml(t, i));
    });
    return label(titles[key]) + (rows.length ? taskList(rows) : NOTHING);
  });
  // Nach einer neuen Auswertung können Einträge anders lauten. Ihre Notizen gehen nicht verloren
  const old = progress.filter((x) => TASKS.includes(x.section) && !known.has(`${x.section}|${x.text}`));
  return groups.join("") + (old.length ? label("Aus einer früheren Auswertung") + taskList(old.map((x) => taskHtml(progress, x.section, x.text, asIs(x.text)))) : "");
}

const riskHtml = (t, c) => `<div class="evidence risk-${c.risk}"><span class="risk">Risiko ${c.risk}</span> <strong translate="no">${esc([c.clause, c.topic].filter(Boolean).join(" · "))}</strong>
  ${c.quote ? `<q translate="no">${esc(c.quote)}</q>` : ""}<span class="finding">${asIs(c.issue)} ${refs(t, c)}</span>
  ${c.measure ? `<span class="finding"><strong>Handlungsmöglichkeit:</strong> ${asIs(c.measure)}</span>` : ""}
  ${(c.topics || []).length ? `<span class="finding"><strong>Thema der Risiko-Ampel:</strong> ${esc(c.topics.join(", "))}</span>` : ""}
  ${c.legal ? '<span class="finding">Legal hat Vergleichbares schon beanstandet.</span>' : ""}</div>`;

const contract = (t, titles) => '<div id="risk-why"></div>' + (t.clauses.length ? t.clauses.map((c) => riskHtml(t, c)).join("") : hint("Keine ungünstigen Ziffern gefunden. Das ersetzt keine eigene Durchsicht."))
  + TERMS.map((key) => label(titles[key]) + list(t, condensed(t, key))).join("");

function questions(t, titles, progress) {
  const known = new Set();
  const groups = t.parts.filter((p) => !p.questions || p.questions.length).map((p) => {
    if (!p.questions) return p.summary.length || p.error ? label(esc(p.name)) + hint("Der Fragenkatalog konnte nicht erstellt werden.") : "";
    const rows = p.questions.map((q) => {
      known.add(q.question);
      return taskHtml(progress, "fragen", q.question, `<strong translate="no">${esc(q.question)}</strong>
        <span class="question-why">${asIs([q.topic, q.issue].filter(Boolean).join(": "))} ${refs(t, q)}</span>`);
    });
    return label(esc(p.name)) + taskList(rows);
  });
  const old = progress.filter((x) => x.section === "fragen" && !known.has(x.text));
  return (groups.join("") || hint("Keine offenen Fragen gefunden."))
    + (old.length ? label("Aus einer früheren Auswertung") + taskList(old.map((x) => taskHtml(progress, "fragen", x.text, asIs(x.text)))) : "")
    + label(titles.risiken) + list(t, all(t, "risiken"));
}

const anatomy = (t) => t.parts.map((p) => `<details class="part"><summary>${esc(p.name)}</summary><div class="part-body">
  ${p.error ? hint(esc(p.error)) : points(t, "Zusammenfassung", p.summary) + points(t, "Deutung", p.interpretation) || NOTHING}</div></details>`).join("") || NOTHING;

const documents = (t) => `<ul>${t.documents.map((d) => `<li translate="no">${esc(d)}</li>`).join("")}</ul>`;

const SECTIONS = [
  ["auftrag", "Auftrag", briefing],
  ["termine", "Termine", dates],
  ["kriterien", "Bewertungskriterien", criteria],
  ["arbeitsliste", "Arbeitsliste für das Angebot", tasks, true],
  ["fragen", "Bieterfragen und Risiken", questions, true],
  ["vertrag", "Vertrag", contract],
  ["anatomie", "RFx-Anatomie", anatomy],
  ["unterlagen", "Ausgewertete Unterlagen", documents],
];

export function sectionsHtml(t, titles, progress) {
  return `<nav class="jump" aria-label="Abschnitte">${SECTIONS.map(([id, title]) => `<a href="#${id}">${title}</a>`).join("")}</nav>`
    + SECTIONS.map(([id, title, render, counted]) => `<section id="${id}" class="panel op"><h2>${title}${counted ? '<span class="acc-meta label" data-tasks></span>' : ""}</h2>${render(t, titles, progress)}</section>`).join("");
}
