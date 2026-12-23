// Kriterien für RFI und RFP bearbeiten
import { $, errorHtml, okHtml } from "../dom.js";
import { api } from "../api.js";
import { state } from "../state.js";
import { onOpen, setOpen } from "./accordion.js";

export function renderCriteriaState() {
  $("criteria-state").textContent = state.criteria.text === state.criteria.default ? "Standard" : "Angepasst";
}

/** Leerer Text setzt auf den Standard zurück. */
async function save(text) {
  try {
    state.criteria = await api.saveCriteria(text);
  } catch (err) {
    $("criteria-msg").innerHTML = errorHtml(err.message);
    return;
  }
  $("criteria-text").value = state.criteria.text;
  renderCriteriaState();
  $("criteria-msg").innerHTML = okHtml("Gespeichert.");
}

export function initCriteria() {
  $("criteria-save").addEventListener("click", () => save($("criteria-text").value));
  $("criteria-reset").addEventListener("click", () => save(""));
  $("criteria-cancel").addEventListener("click", () => setOpen("criteria", false));
  onOpen("criteria", () => {
    $("criteria-text").value = state.criteria.text;
    $("criteria-msg").textContent = "";
  });
}
