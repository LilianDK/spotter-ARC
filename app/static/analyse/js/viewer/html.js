// Bausteine der Ansicht: Quellenverweise und Listen mit Fundstellen.
// Die data-Attribute der Knöpfe wertet index.js aus.
import { asIs, esc } from "../dom.js";

export const label = (text) => `<span class="label">${text}</span>`;
export const hint = (html) => `<p class="hint">${html}</p>`;

/** Fundstelle, z. B. "Vertrag.pdf, Seite 3". */
export const place = (x) => `${x.document}${x.location ? `, ${x.location}` : ""}`;

/** Absatz zu einer Quellennummer. */
export const passage = (t, number) => t.passages[number - 1];

/** Knöpfe zu den Quellen einer Aussage. */
export const refs = (t, p) => (p.sources.length
  ? p.sources.map((n) => `<button class="ref" type="button" data-passage="${n}" title="${esc(place(passage(t, n)))}">[${n}]</button>`).join("")
  : '<span class="no-source">ohne Quelle</span>');

/** Überschrift und Aussagen mit Quellen, leer ohne Aussagen. */
export const points = (t, title, list) => (list.length
  ? `${label(title)}<ul>${list.map((p) => `<li>${asIs(p.text)} ${refs(t, p)}</li>`).join("")}</ul>`
  : "");
