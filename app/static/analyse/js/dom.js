// Kleine Hilfsfunktionen für DOM, Texte und Browser-Speicher

export const $ = (id) => document.getElementById(id);

/** Text für die Ausgabe in HTML entschärfen. */
export const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

/** Inhalte aus Unterlagen, KI oder Eingaben: Der Umschalter für Englisch lässt sie stehen (lang.js). */
export const asIs = (s) => `<span translate="no">${esc(s)}</span>`;

/** Base64 aus der API in Bytes umwandeln. */
export const base64ToBytes = (b64) => Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));

// Meldungen in einem Meldungsfeld
export const errorHtml = (text) => `<span class="status-err">${esc(text)}</span>`;
export const okHtml = (text) => `<span class="status-ok">${esc(text)}</span>`;

/** Anzahl mit passendem Wort, z. B. count(2, "Absatz", "Absätze") -> "2 Absätze". */
export const count = (n, one, many) => `${n} ${n === 1 ? one : many}`;

/** Eine Aktion erst beim zweiten Klick ausführen, weil dabei eigene Prompts verloren gehen. Nach vier Sekunden zurück auf Anfang. */
export function confirmClick(button, action) {
  const label = Lang.source(button);   // der deutsche Text, auch wenn gerade der englische dasteht
  let timer = null;
  const reset = () => { clearTimeout(timer); timer = null; button.textContent = label; };
  button.addEventListener("click", () => {
    if (timer) { reset(); action(); return; }
    button.textContent = "Wirklich? Eigene Prompts werden gelöscht";
    timer = setTimeout(reset, 4000);
  });
}

// Einstellungen im Browser merken. Kann in privaten Fenstern fehlen, daher immer abgesichert.
// Texte werden unverändert gespeichert (das Farbschema liest index.html direkt), alles andere als JSON.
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
