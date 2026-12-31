// Datum und Zahlen. Daten kommen als "2026-12-31" aus der API.

const dayNumber = (iso) => { const [y, m, d] = iso.split("-").map(Number); return Date.UTC(y, m - 1, d) / 864e5; };

export function todayIso() {
  const n = new Date();
  return [n.getFullYear(), String(n.getMonth() + 1).padStart(2, "0"), String(n.getDate()).padStart(2, "0")].join("-");
}

export const daysUntil = (iso) => dayNumber(iso) - dayNumber(todayIso());

export function remainingText(days) {
  if (days < 0) return "abgelaufen";
  return days === 0 ? "heute" : days === 1 ? "morgen" : `in ${days} Tagen`;
}

export const showDate = (iso) => iso.split("-").reverse().join(Lang.current === "en" ? "/" : ".");
export const showNumber = (n) => n.toLocaleString(Lang.locale);

export const showEuro = (n) => n.toLocaleString(Lang.locale, { style: "currency", currency: "EUR", maximumFractionDigits: 0 });
