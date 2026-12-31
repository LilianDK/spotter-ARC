// Risiko-Ampel anzeigen, in der Übersicht und auf den Seiten der Analyse. Die Farbe berechnet das Backend nach den Regeln des Admins.
import { esc } from "./dom.js";

export const LEVELS = { hoch: "Hoch", mittel: "Mittel", niedrig: "Niedrig" };
const COLORS = { hoch: "rot", mittel: "gelb", niedrig: "grün" };

export const lightHtml = (level, text) => `<span class="light ${level || "none"}">${esc(text)}</span>`;

/** Anzahl der Ziffern je Stufe, z. B. "2 hoch, 3 mittel". */
export const countsText = ({ counts }) => Object.keys(LEVELS).filter((level) => counts[level]).map((level) => `${counts[level]} ${level}`).join(", ")
  || "keine riskante Ziffer";

const list = (items) => `<ul>${items.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>`;

/** Begründung der Ampel. rulesChanged: letzte Änderung der Regeln oder null, home: Weg zur Übersicht. */
export function whyHtml(light, rulesChanged, home = "") {
  const day = rulesChanged ? `Regeln vom ${new Date(rulesChanged).toLocaleDateString(Lang.locale, { day: "2-digit", month: "2-digit", year: "numeric" })}` : "Standardregeln";
  return `<div class="why"><strong>Warum ${COLORS[light.level] || "ohne Farbe"}?</strong>
    ${light.reasons.length ? list(light.reasons) : ""}
    ${light.gaps.length ? `<p>${light.level ? "Die Prüfung war nicht vollständig, es kann mehr Risiken geben:" : "Keine Regel für Rot oder Gelb trifft zu, aber die Prüfung war nicht vollständig:"}</p>${list(light.gaps)}` : ""}
    ${light.outdated ? "<p>Risikostufen oder Themen wurden nach dieser Auswertung geändert. Sie gelten hier erst nach einer neuen Auswertung.</p>" : ""}
    <p>${day} · <a href="${home}#admin-ampel">Regeln ansehen</a></p></div>`;
}
