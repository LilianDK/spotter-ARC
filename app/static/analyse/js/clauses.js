// Ziffern aus kritischer Prüfung und Legal-Abgleich: sortieren und zusammenführen

const RISK = { hoch: 0, mittel: 1, niedrig: 2 };

/** Sortierung: höchstes Risiko zuerst. */
export const byRisk = (a, b) => RISK[a.risk] - RISK[b.risk];

export const higherRisk = (a, b) => (RISK[a] < RISK[b] ? a : b);

/** Erkennt dieselbe Textstelle in mehreren Ergebnissen. */
export const clauseKey = (f) => `${f.sources[0]}|${f.quote}`;

/** Alle Ziffern einer Ausschreibung für den Bericht, jede Textstelle einmal, höchstes Risiko zuerst. */
export function clauses(t) {
  const found = new Map();
  const add = (f, legal) => {
    const measure = f.measures[0]?.text || "";
    const known = found.get(clauseKey(f));
    if (!known) {
      found.set(clauseKey(f), { clause: f.clause, topic: f.topic, risk: f.risk, issue: f.issue, quote: f.quote, sources: f.sources, measure, legal });
      return;
    }
    known.legal ||= legal;
    known.measure ||= measure;
    known.risk = higherRisk(f.risk, known.risk);
  };
  for (const p of t.parts) {
    (p.findings || []).forEach((f) => add(f, false));
    (p.predictions || []).forEach((f) => add(f, true));
  }
  return [...found.values()].sort((a, b) => byRisk(a, b) || b.legal - a.legal);
}
