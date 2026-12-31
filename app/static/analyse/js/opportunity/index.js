// Eigene Seite eines Opportunity Files: laden, anzeigen, Quellen öffnen und Bearbeitungsstände speichern
import { $, errorHtml, esc } from "../dom.js";
import { api, texts } from "../api.js";
import { showTranslations } from "../../../js/translations.js";
import { loadAccess } from "../access.js";
import { initMenu } from "../menu.js";
import { mountChat } from "../chat.js";
import { label, place } from "../viewer/html.js";
import { headHtml, sectionsHtml } from "./sections.js";
import { initTender } from "./tender.js";
import { initProgress } from "./progress.js";

const CONTEXT = 2;   // so viele Absätze vor und nach der Textstelle

/** Rechts zwischen Chat und Textstelle wechseln. */
function openSide(name) {
  document.querySelectorAll("[data-side]").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.side === name)));
  ["chat", "source"].forEach((x) => { $(`pane-${x}`).hidden = x !== name; });
}

function showSource(t, number) {
  const found = t.passages[number - 1];
  if (!found) return;
  const near = t.passages.slice(Math.max(0, number - 1 - CONTEXT), number + CONTEXT).filter((p) => p.document === found.document);
  openSide("source");
  $("pane-source").innerHTML = label(`[${number}] ${esc(place(found))}`) + near.map((p) => `<p class="source-text${p === found ? " hit" : ""}">${esc(p.text)}</p>`).join("");
  const hit = $("pane-source").querySelector(".hit");
  $("pane-source").scrollTop = hit.offsetTop - $("pane-source").offsetTop - 20;
  // Auf schmalen Bildschirmen steht die Ansicht unter dem Inhalt
  if (getComputedStyle($("side")).position === "static") $("side").scrollIntoView({ block: "start" });
}

/** Herkunft der Übersetzungen unter den Abschnitten, kurz nach jeder Eingabe neu. */
function initTranslations(id) {
  $("sections").insertAdjacentHTML("beforeend", '<div id="file-translations" hidden></div>');
  const load = () => showTranslations($("file-translations"), () => api.getTranslations(id));
  let timer;
  $("sections").addEventListener("change", () => { clearTimeout(timer); timer = setTimeout(load, 3000); });
  load();
}

/** Nach dem Umschalten die Eingaben in der anderen Sprache holen. Gespeichert ist alles, nur der Chat steht allein auf der Seite. */
function initLanguage(chatTender) {
  document.addEventListener("lang:change", () => {
    $("language-note")?.remove();
    if (texts.language === Lang.current) return;
    document.activeElement?.blur();   // speichert, was gerade eingegeben wird
    if (!chatTender.chat.length) { setTimeout(() => location.reload(), 600); return; }
    $("head").insertAdjacentHTML("beforeend", `<p id="language-note" class="hint">Die Notizen auf dieser Seite stehen noch in der bisherigen Sprache, damit der Chat erhalten bleibt.
      <button class="secondary" type="button">Seite neu laden</button></p>`);
    $("language-note").querySelector("button").addEventListener("click", () => location.reload());
  });
}

async function start() {
  $("print").addEventListener("click", () => window.print());
  await loadAccess();
  const id = new URLSearchParams(location.search).get("id") || "";
  initMenu({ current: id, onRemove: (removed) => { if (removed === id) location.href = "./"; } });
  let file;
  try {
    if (!id) throw new Error("In der Adresse fehlt die Kennung des Opportunity Files.");
    file = await api.getOpportunity(id);
  } catch (err) {
    $("head").innerHTML = `<h1>Opportunity File</h1><p>${errorHtml(err.message)}</p>`;
    return;
  }
  const t = file.data;
  document.title = `${t.title} · Opportunity File`;
  $("head").innerHTML = headHtml(t, file.saved_at);
  $("sections").innerHTML = sectionsHtml(t, file.titles, file.progress);
  $("side").hidden = false;
  initProgress(id);
  initTender(id);
  document.querySelector(".tabs").addEventListener("click", (e) => {
    const tab = e.target.closest("[data-side]");
    if (tab) openSide(tab.dataset.side);
  });
  const chatTender = { id, name: t.title, passages: t.passages, readable: t.passages.length > 0, chat: [],
    parts: t.parts.map((p) => ({ id: p.id, name: p.name, description: p.description, passages: p.numbers.map((number) => ({ number })) })) };
  mountChat($("pane-chat"), { onSource: (p) => showSource(t, p.number) }).show(chatTender);
  initTranslations(id);
  initLanguage(chatTender);
  document.querySelector("main").addEventListener("click", (e) => {
    const ref = e.target.closest("[data-passage]");
    if (ref) showSource(t, Number(ref.dataset.passage));
  });
}

start();
