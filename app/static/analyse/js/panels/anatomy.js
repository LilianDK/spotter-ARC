// Teile der RFx-Anatomie mit ihren Prompts bearbeiten
import { $, confirmClick, errorHtml, esc, okHtml } from "../dom.js";
import { api } from "../api.js";
import { state } from "../state.js";
import { locked } from "../access.js";
import { onOpen, setOpen } from "./accordion.js";

export function renderAnatomyState() { $("anatomy-count").textContent = state.anatomy.length; }

// Neue Teile beginnen mit diesen Prompts
const NEW_PART = {
  name: "",
  description: "",
  prompt: "Fasse die wichtigsten Angaben zusammen.\nDeute, was sie für einen Bieter bedeuten und was unklar bleibt.",
  question_prompt: "Achte auf mehrdeutige, widersprüchliche oder fehlende Angaben.",
};

const card = (p) => `<div class="part-edit" data-id="${esc(p.id)}">
  <div class="part-edit-head">
    <input class="input" data-field="name" value="${esc(p.name)}" maxlength="100" placeholder="Name des Teils" aria-label="Name des Teils"${locked()}>
    <button class="icon" type="button" data-admin data-remove title="Teil entfernen" aria-label="Teil entfernen">✕</button>
  </div>
  <label>Was gehört hinein?<textarea class="input" data-field="description" rows="2"${locked()}>${esc(p.description)}</textarea></label>
  <label>Prompt für Zusammenfassung und Deutung<textarea class="input mono" data-field="prompt" rows="5" spellcheck="false"${locked()}>${esc(p.prompt)}</textarea></label>
  <label>Prompt für den Fragenkatalog (Bieterfragen)<textarea class="input mono" data-field="question_prompt" rows="3" spellcheck="false"${locked()}>${esc(p.question_prompt)}</textarea></label>
  <label>Prompt für die kritische Prüfung einzelner Ziffern (leer = keine Prüfung)<textarea class="input mono" data-field="review_prompt" rows="${p.review_prompt ? 9 : 2}" spellcheck="false"${locked()}>${esc(p.review_prompt)}</textarea></label>
</div>`;

function fill() {
  $("anatomy-list").innerHTML = state.anatomy.map(card).join("");
  $("anatomy-msg").textContent = "";
}

const cards = () => [...document.querySelectorAll("#anatomy-list .part-edit")];

const read = () => cards().map((el) => ({
  id: el.dataset.id,
  ...Object.fromEntries([...el.querySelectorAll("[data-field]")].map((f) => [f.dataset.field, f.value.trim()])),
}));

async function apply(request) {
  try {
    state.anatomy = await request;
  } catch (err) {
    $("anatomy-msg").innerHTML = errorHtml(err.message);
    return;
  }
  fill();
  renderAnatomyState();
  $("anatomy-msg").innerHTML = okHtml("Gespeichert.");
}

/** Vom Ergebnis zum Prompt eines Teils springen. */
export function editPart(id) {
  setOpen("anatomy", true);
  const el = cards().find((x) => x.dataset.id === id);
  el?.scrollIntoView({ block: "center" });
  el?.querySelector('[data-field="prompt"]').focus({ preventScroll: true });
}

export function initAnatomy() {
  $("anatomy-list").addEventListener("click", (e) => { if (e.target.closest("[data-remove]")) e.target.closest(".part-edit").remove(); });
  $("anatomy-add").addEventListener("click", () => {
    const id = `teil-${Date.now().toString(36)}`;
    $("anatomy-list").insertAdjacentHTML("beforeend", card({ id, ...NEW_PART }));
    $("anatomy-list").lastElementChild.querySelector("input").focus();
  });
  $("anatomy-save").addEventListener("click", () => apply(api.saveAnatomy(read())));
  confirmClick($("anatomy-reset"), () => apply(api.resetAnatomy()));
  $("anatomy-cancel").addEventListener("click", () => setOpen("anatomy", false));
  onOpen("anatomy", fill);
}
