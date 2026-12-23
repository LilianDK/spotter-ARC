// Prompts der Bestandteile des Management-Berichts bearbeiten
import { $, confirmClick, errorHtml, esc, okHtml } from "../dom.js";
import { api } from "../api.js";
import { state } from "../state.js";
import { locked } from "../access.js";
import { onOpen, setOpen } from "./accordion.js";

const PAGES = { content: "Seite 1: Inhaltliche Analyse", contract: "Seite 2: Vertragliche Analyse" };

function fill() {
  $("report-list").innerHTML = Object.entries(PAGES).map(([kind, title]) => `<span class="label">${title}</span>
    ${state.reportSections.filter((s) => s.kind === kind).map((s) => `<div class="part-edit"><label for="rp-${s.key}"><strong>${esc(s.title)}</strong></label>
      <textarea id="rp-${s.key}" class="input mono" data-key="${s.key}" rows="3" maxlength="5000" spellcheck="false"${locked()}>${esc(s.prompt)}</textarea></div>`).join("")}`).join("");
  $("report-msg").textContent = "";
}

async function save(prompts) {
  try {
    state.reportSections = await api.saveReportPrompts(prompts);
    fill();
    $("report-msg").innerHTML = okHtml("Gespeichert.");
  } catch (err) {
    $("report-msg").innerHTML = errorHtml(err.message);
  }
}

export function initReportPrompts() {
  $("report-save").addEventListener("click", () => save(Object.fromEntries([...document.querySelectorAll("#report-list [data-key]")].map((el) => [el.dataset.key, el.value]))));
  confirmClick($("report-reset"), () => save({}));
  $("report-cancel").addEventListener("click", () => setOpen("report", false));
  onOpen("report", fill);
}
