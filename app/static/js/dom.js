// Kleine Hilfsfunktionen für DOM, Texte und Browser-Speicher

export const $ = (id) => document.getElementById(id);

/** Text für die Ausgabe in HTML entschärfen. */
export const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/** Platzhalter für leere Werte in Tabellen. */
export const EMPTY = '<span class="null">–</span>';

/** Fehler in einem Meldungsfeld anzeigen. */
export function showError(id, err) {
  $(id).hidden = false;
  $(id).innerHTML = `<span class="status-err">${esc(err.message)}</span>`;
}

/** Optionen einer Auswahl aus Paaren [Wert, Beschriftung], z. B. Object.entries(STATUS). */
export const optionsHtml = (pairs, selected) => pairs.map(([value, label]) =>
  `<option value="${esc(value)}"${value === String(selected ?? "") ? " selected" : ""}>${esc(label)}</option>`).join("");

/** Löschen-Knopf absichern: Der erste Klick fragt nach, erst der zweite liefert true. */
export function confirmed(button, question) {
  if (button.dataset.label) {
    disarm(button);
    return true;
  }
  button.dataset.label = Lang.source(button);
  button.textContent = question;
  button.addEventListener("blur", () => disarm(button), { once: true });
  return false;
}

/** Nachfrage zurücknehmen. Nötig, wo der Knopf stehen bleibt: Safari löst nach einem Klick kein blur aus. */
export function disarm(button) {
  if (!button.dataset.label) return;
  button.textContent = button.dataset.label;
  delete button.dataset.label;
}

// Einstellungen im Browser merken. Kann in privaten Fenstern fehlen, daher immer abgesichert.
// Texte werden unverändert gespeichert, alles andere als JSON.
export const settings = {
  get(key, fallback = null) {
    let raw;
    try { raw = localStorage.getItem(key); } catch { return fallback; }
    if (raw === null) return fallback;
    try { return JSON.parse(raw); } catch { return raw; }
  },
  set(key, value) {
    try { localStorage.setItem(key, typeof value === "string" ? value : JSON.stringify(value)); } catch { /* ohne Speicher weiterarbeiten */ }
  },
};
