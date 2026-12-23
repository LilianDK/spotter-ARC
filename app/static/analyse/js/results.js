// Tabelle der Ausschreibungen
import { $, count, esc } from "./dom.js";
import { state, VERDICTS } from "./state.js";
import { renderViewer, showTender } from "./viewer/index.js";

function statusCell(t) {
  if (t.running) return `<span class="status-run">${esc(t.progress)} …</span>`;
  if (t.error) return `<span class="status-err">${esc(t.error)}</span>`;
  const open = t.warnings.length + t.parts.filter((p) => p.error).length;
  return '<span class="status-ok">Fertig</span>' + (open ? `<span class="status-note">${count(open, "Hinweis", "Hinweise")}</span>` : "");
}

const NONE = '<span class="null">–</span>';

function row(t) {
  const r = t.result;
  return `<tr class="${t.id === state.selectedId ? "selected" : ""}" data-id="${t.id}"><td class="id">${t.id}</td>`
    + `<td class="file"><strong>${esc(t.name)}</strong><span class="sub">${count(t.docs.length, "Dokument", "Dokumente")}</span></td>`
    + `<td>${r ? `<span class="verdict ${r.verdict}">${VERDICTS[r.verdict]}</span>` : NONE}</td>`
    + `<td>${r ? `${r.counts.RFI} RFI · ${r.counts.RFP} RFP` : NONE}</td><td>${statusCell(t)}</td></tr>`;
}

export function renderResults() {
  const n = state.tenders.length;
  $("res-rows").innerHTML = state.tenders.map(row).join("");
  $("tender-count").textContent = n;
  $("tender-word").textContent = n === 1 ? "Ausschreibung" : "Ausschreibungen";
  $("empty").hidden = n > 0;
  $("table-wrap").hidden = n === 0;
  renderViewer();
}

export function initResults() {
  $("res-rows").addEventListener("click", (e) => {
    const tr = e.target.closest("tr[data-id]");
    if (tr) showTender(state.tenders.find((t) => t.id === tr.dataset.id));
  });
  // Laufende Auswertungen brechen ab, sobald ihre Ausschreibung nicht mehr in der Liste steht
  $("clear").addEventListener("click", () => { state.tenders = []; showTender(null); renderResults(); });
}
