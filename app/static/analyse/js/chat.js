// Chat mit den Unterlagen einer Ausschreibung, als Baustein für jede Seite:
//
//   const chat = mountChat(element, { onSource });
//   chat.show(t);   // bei jeder Änderung an t erneut aufrufen
//
// t: { id, name,
//      passages: [{ number, document, location, text }],            Absätze, fortlaufend ab 1 nummeriert
//      parts: [{ id, name, description, passages: [{ number }] }],  Teile der RFx-Anatomie mit ihren Absätzen, darf leer sein
//      readable: true,                                              Text ist vollständig, Fragen sind möglich
//      chat: [] }                                                   Verlauf, füllt dieses Modul
// onSource(passage): Klick auf eine Quelle. passage ist der Absatz aus t.passages.
// Aussehen: css/components.css, Abschnitt „Chat mit den Unterlagen“. Die Aufrufe gehen relativ zur Adresse der Seite an api/chat/….
import { asIs, count, errorHtml, esc } from "./dom.js";
import { api } from "./api.js";
import { indexPassages } from "./embed.js";
import { hint, place, refs } from "./viewer/html.js";

const HISTORY = 20;   // so viele beantwortete Fragen gehen höchstens mit, wie viele davon zählen, steht in der Steering-Datei

// Auswahl „Suchen in“
const AUTO = "";
const EVERYWHERE = "*";

const INTRO = "Stellen Sie eine Frage zu den Unterlagen, zum Beispiel: Bis wann muss das Angebot vorliegen? "
  + "Welche Referenzen werden verlangt? Gibt es eine Obergrenze für die Haftung?";

const FORM = `<div class="chat-log" aria-live="polite"></div>
  <form class="chat-form">
    <select class="input" aria-label="Suchen in"></select>
    <textarea class="input" rows="2" maxlength="2000" placeholder="Frage zu den Unterlagen" aria-label="Frage zu den Unterlagen"></textarea>
    <button class="primary" type="submit">Fragen</button>
  </form>`;

const busy = (t) => t.chat.some((c) => c.progress);

// ---------- Fragen ----------
/** Teile mit Absätzen. Vor der Zuordnung der Absätze gibt es noch keine. */
const usedParts = (t) => t.parts.filter((p) => p.passages.length);

/** Absätze mit den Teilen der Anatomie, denen die KI sie bei der Auswertung zugeordnet hat. */
function withParts(t) {
  const parts = new Map();
  for (const x of t.parts) x.passages.forEach((p) => parts.set(p.number, [...(parts.get(p.number) || []), x.id]));
  return t.passages.map((p) => ({ ...p, parts: parts.get(p.number) || [] }));
}

/** Beantwortete Fragen für Rückfragen. */
const historyOf = (t) => t.chat.filter((c) => c.answer?.found).slice(-HISTORY)
  .map((c) => ({ question: c.question, answer: c.answer.points.map((p) => p.text).join(" ").slice(0, 2000) }));

/** Eintrag im Verlauf: {question, progress | error | answer, passages, names, only, widened, numbers} und die Angaben der Suche
    (app/llm/chat.py, find_passages). choice: AUTO, EVERYWHERE oder die Kennung eines Teils. */
async function ask(t, question, choice, redraw) {
  const history = historyOf(t);
  const tagged = withParts(t);
  // passages merken: „Neu auswerten“ legt für die Ausschreibung eine neue Liste an
  const entry = { question, passages: t.passages, names: Object.fromEntries(t.parts.map((x) => [x.id, x.name])),
    only: [AUTO, EVERYWHERE].includes(choice) ? "" : choice };
  const step = (text) => { entry.progress = text; redraw(); };

  async function search(parts) {
    step("Passende Textstellen werden gesucht");
    Object.assign(entry, await api.chatSearch({ name: t.name, question, history, passages: tagged, parts, only: entry.only }));
    step("Antwort wird formuliert");
    entry.answer = entry.numbers.length
      ? await api.chatAnswer({ name: t.name, question, history, passages: entry.numbers.map((n) => entry.passages[n - 1]) })
      : { found: false, points: [] };
  }

  t.chat.push(entry);
  try {
    if (!t.indexed) {   // z. B. eine geladene Ausschreibung: erst einbetten, damit die Suche nicht alles auf einmal berechnen muss
      step("Unterlagen werden eingelesen");
      try { await indexPassages(t.passages, step); t.indexed = true; } catch { /* die Suche nennt den Grund */ }
    }
    await search(choice === AUTO ? usedParts(t).map(({ id, name, description = "" }) => ({ id, name, description })) : []);
    if (!entry.answer.found && !entry.only && entry.filtered.length) {   // Filter war zu eng: noch einmal überall suchen
      entry.widened = entry.filtered;
      await search([]);
    }
  } catch (err) {
    entry.error = err.message;
  }
  entry.progress = null;
  redraw();
}

// ---------- Anzeige ----------
const percent = (share) => `${Math.round(share * 100)} %`;

/** Ein Chunk mit seinen Metadaten. Ein Klick öffnet seinen ersten Absatz im Dokument. */
function chunkHtml(c, x) {
  const parts = Object.entries(x.parts).map(([id, share]) => `${c.names[id] || id} ${percent(share)}`).join(" · ");
  return `<button class="evidence minor" type="button" data-passage="${x.numbers[0]}">
    <span class="source">${esc(place({ document: x.document, location: x.locations.join(" · ") }))}</span>
    <span class="sub">Chunk ${x.index} von ${x.total} · etwa ${x.tokens} Token${x.type ? ` · ${esc(x.type.toUpperCase())}` : ""}</span>
    <span class="sub">Anatomie: ${esc(parts || "keinem Teil zugeordnet")}</span></button>`;
}

/** Welche Teile der Anatomie erkannt wurden und ob danach gefiltert wurde. */
function filterText(c) {
  const names = (ids) => ids.map((id) => c.names[id] || id).join(", ");
  if (c.only) return `Gesucht nur in: ${names([c.only])}`;
  if (c.widened) return `Zuerst gesucht in: ${names(c.widened)}. Dort stand keine Antwort, danach überall gesucht`;
  if (!c.recognized.length) return "";
  const list = c.recognized.map((p) => `${c.names[p.id] || p.id} (Sicherheit laut KI ${percent(p.certainty)})`).join(", ");
  return `Erkannte Teile: ${list}. ${c.filtered.length ? `Gesucht nur in: ${names(c.filtered)}` : `Überall gesucht: ${c.filter_note}`}`;
}

function basisHtml(c) {
  const all = c.numbers.length === c.passages.length;
  const parts = [all ? "Grundlage: die gesamten Unterlagen" : `Grundlage: ${c.numbers.length} von ${count(c.passages.length, "Absatz", "Absätzen")}`,
    c.keywords_only ? "gesucht nur nach Wörtern (BM25)" : "", c.reranked ? "mit Reranker sortiert" : "",
    c.terms.length ? `Suchbegriffe: ${c.terms.join(", ")}` : ""];
  const lines = [filterText(c), parts.filter(Boolean).join(" · ")].filter(Boolean);
  return lines.map((x) => `<span class="chat-basis">${esc(x)}</span>`).join("")
    + c.problems.map((p) => hint(errorHtml(`Ausgefallen: ${p}`))).join("")
    + (c.chunks.length ? `<details class="chat-chunks"><summary>${count(c.chunks.length, "Chunk", "Chunks")} mit Metadaten</summary>
      ${hint("Prozent: Anteil des Chunks, den die KI dem Teil der Anatomie zugeordnet hat. Das ist keine Wahrscheinlichkeit.")}${c.chunks.map((x) => chunkHtml(c, x)).join("")}</details>` : "");
}

function answerHtml(c) {
  if (c.progress) return hint(`${esc(c.progress)} …`);
  if (c.error) return hint(errorHtml(c.error));
  const { found, points } = c.answer;
  const where = c.numbers.length === c.passages.length ? "In den Unterlagen" : "In den gefundenen Textstellen";
  const missing = found ? "" : `<p>${where} steht dazu keine Antwort. Eine andere Formulierung kann helfen.</p>`;
  return missing + points.map((p) => `<p>${asIs(p.text)} ${found || p.sources.length ? refs(c, p) : ""}</p>`).join("") + basisHtml(c);
}

function logHtml(t) {
  if (!t.chat.length) {
    if (t.readable) return hint(INTRO);
    return hint(t.running ? "Fragen sind möglich, sobald der Text der Unterlagen ausgelesen ist." : "Aus den Unterlagen konnte kein Text gelesen werden.");
  }
  return t.chat.map((c, i) => `<div class="chat-question" translate="no">${esc(c.question)}</div><div class="chat-answer" data-entry="${i}">${answerHtml(c)}</div>`).join("")
    + (busy(t) ? "" : '<div class="part-tools"><button class="secondary" type="button" data-forget>Neues Gespräch</button></div>');
}

/** Auswahl „Suchen in“: automatisch, überall oder ein Teil mit Absätzen. */
function fillParts(select, t) {
  const parts = usedParts(t);
  const key = JSON.stringify([t.id, parts.map((p) => [p.id, p.name])]);
  if (select.dataset.key === key) return;
  const chosen = select.dataset.tender === t.id ? select.value : AUTO;
  select.innerHTML = [[AUTO, "Suchen in: automatisch erkennen"], [EVERYWHERE, "Suchen in: allen Unterlagen"],
    ...parts.map((p) => [p.id, `Suchen in: ${p.name}`])].map(([id, text]) => `<option value="${esc(id)}">${esc(text)}</option>`).join("");
  select.value = chosen;
  if (select.selectedIndex < 0) select.value = AUTO;
  Object.assign(select.dataset, { key, tender: t.id });
}

export function mountChat(root, { onSource }) {
  root.innerHTML = FORM;
  const [log, form, select, input, send] = [".chat-log", "form", "select", "textarea", "form button"].map((x) => root.querySelector(x));
  let t = null;
  let shown = null;   // zuletzt gezeichneter Verlauf, damit aufgeklappte Chunks und die Scrollposition erhalten bleiben

  function render() {
    if (!t) return;
    send.disabled = !t.readable || busy(t);
    fillParts(select, t);
    const html = logHtml(t);
    if (html === shown) return;
    shown = html;
    log.innerHTML = html;
    [...log.querySelectorAll(".chat-question")].at(-1)?.scrollIntoView({ block: "nearest" });
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const question = input.value.trim();
    if (!t || !question || send.disabled) return;
    input.value = "";
    ask(t, question, select.value, render);
  });
  // Enter sendet, Umschalt+Enter beginnt eine neue Zeile
  input.addEventListener("keydown", (e) => {
    if (e.key !== "Enter" || e.shiftKey || e.isComposing) return;
    e.preventDefault();
    form.requestSubmit();
  });
  log.addEventListener("click", (e) => {
    const button = e.target.closest("button");
    if (!button) return;
    e.stopPropagation();
    if ("forget" in button.dataset) { t.chat = []; render(); return; }
    const entry = t.chat[button.closest("[data-entry]")?.dataset.entry];
    if (entry && button.dataset.passage) onSource(entry.passages[button.dataset.passage - 1]);
  });

  return {
    show(tender) {
      if (tender?.id !== t?.id) input.value = "";
      t = tender;
      render();
    },
  };
}
