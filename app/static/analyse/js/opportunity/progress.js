// Arbeitsliste: Einträge abhaken und mit Zuständigkeit oder Notiz versehen. Der Stand liegt auf dem Server und gilt für alle.
import { $, esc, errorHtml } from "../dom.js";
import { api } from "../api.js";
import { state } from "../state.js";

const entryOf = (progress, section, text) => progress.find((x) => x.section === section && x.text === text) || { done: false, note: "" };

/** Zeile mit Haken und Notizfeld. text kennzeichnet den Eintrag, html ist seine Anzeige. */
export function taskHtml(progress, section, text, html) {
  const { done, note } = entryOf(progress, section, text);
  return `<li class="task" data-section="${esc(section)}" data-text="${esc(text)}">
    <input type="checkbox" aria-label="Erledigt"${done ? " checked" : ""}${state.editor ? "" : " disabled"}><div class="task-text">${html}</div>
    <input class="input" type="text" maxlength="2000" placeholder="Zuständig, Notiz" aria-label="Zuständig, Notiz" value="${esc(note)}"${state.editor ? "" : " disabled"}>
    <span class="task-msg"></span></li>`;
}

function renderCounts() {
  document.querySelectorAll("[data-tasks]").forEach((el) => {
    const boxes = [...el.closest("section").querySelectorAll('.task input[type="checkbox"]')];
    el.textContent = `${boxes.filter((b) => b.checked).length} von ${boxes.length} erledigt`;
  });
}

export function initProgress(id) {
  renderCounts();
  let queue = Promise.resolve();   // nacheinander speichern, damit der letzte Stand gewinnt
  $("sections").addEventListener("change", (e) => {
    const row = e.target.closest(".task");
    if (!row) return;
    renderCounts();
    const [box, note] = row.querySelectorAll("input");
    const entry = { section: row.dataset.section, text: row.dataset.text, done: box.checked, note: note.value.trim() };
    const message = row.querySelector(".task-msg");
    queue = queue.then(async () => {
      try {
        await api.saveProgress(id, entry);
        message.innerHTML = "";
      } catch (err) {
        message.innerHTML = errorHtml(`Nicht gespeichert: ${err.message}`);
      }
    });
  });
}
