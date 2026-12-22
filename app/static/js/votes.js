// Rückmeldung der Abteilungen in den Details, wird sofort gespeichert.
// Jeder sieht beide Antworten, ändern darf nur die eigene Abteilung oder der Admin.
import { $, esc, showError } from "./dom.js";
import { api } from "./api.js";
import { currentUser, state, VOTES, withItem } from "./state.js";
import { renderTable } from "./table.js";

export function renderVotes() {
  const tender = state.tenders.find((t) => t.id === state.selectedId);
  $("votes").hidden = !tender;
  if (!tender) return;
  const user = currentUser();
  $("votes").innerHTML = '<span class="label">Will die Abteilung anbieten?</span>' + state.departments.map((d) => {
    const allowed = user?.right === "admin" || user?.department === d.id;
    const current = tender.votes[d.id] ?? "offen";
    const buttons = Object.entries(VOTES).map(([key, label]) =>
      `<button type="button" data-vote="${key}" aria-pressed="${key === current}"${allowed ? "" : " disabled"}>${label}</button>`);
    return `<div class="vote-row" role="group" aria-label="${esc(d.name)}" data-department="${esc(d.id)}">
      <span>${esc(d.name)}</span><div class="choice">${buttons.join("")}</div></div>`;
  }).join("");
}

async function vote(e) {
  const button = e.target.closest("[data-vote]");
  if (!button) return;
  const { department } = button.closest("[data-department]").dataset;
  const choice = button.dataset.vote;
  const id = state.selectedId;
  try {
    const { votes } = await api.vote(id, department, choice === "offen" ? null : choice);
    const tender = state.tenders.find((t) => t.id === id);
    if (tender) state.tenders = withItem(state.tenders, { ...tender, votes });
    renderTable();
    if (state.selectedId !== id) return;   // inzwischen etwas anderes geöffnet
    $("detail-msg").textContent = "";
    renderVotes();
    $("votes").querySelector(`[data-department="${CSS.escape(department)}"] [data-vote="${choice}"]`).focus();
  } catch (err) { showError("detail-msg", err); }
}

export function initVotes() {
  $("votes").addEventListener("click", vote);
}
