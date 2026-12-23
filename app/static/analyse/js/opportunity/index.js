// Eigene Seite eines Opportunity Files: laden, anzeigen, Quellen öffnen und Bearbeitungsstände speichern
import { $, errorHtml, esc } from "../dom.js";
import { api } from "../api.js";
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
  mountChat($("pane-chat"), { onSource: (p) => showSource(t, p.number) }).show({ id, name: t.title, passages: t.passages, readable: t.passages.length > 0, chat: [],
    parts: t.parts.map((p) => ({ id: p.id, name: p.name, description: p.description, passages: p.numbers.map((number) => ({ number })) })) });
  document.querySelector("main").addEventListener("click", (e) => {
    const ref = e.target.closest("[data-passage]");
    if (ref) showSource(t, Number(ref.dataset.passage));
  });
}

start();
