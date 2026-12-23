// Unterlagen für den Chat einbetten: Der Server schneidet sie in Chunks und berechnet je Aufruf ein Paket Embeddings
import { api } from "./api.js";

/** passages: alle Absätze einer Ausschreibung. onStep(Text) meldet den Fortschritt. */
export async function indexPassages(passages, onStep) {
  const documents = [...Map.groupBy(passages, (p) => p.document).values()];
  for (const [i, items] of documents.entries()) {
    const step = `Für den Chat einlesen ${i + 1}/${documents.length}`;
    onStep(step);
    let left = Infinity;
    while (left > 0) {
      const { total, missing } = await api.chatIndex(items);
      if (missing >= left) break;   // kein Fortschritt, z. B. weil der Speicher voll ist
      left = missing;
      onStep(`${step}, ${total - missing} von ${total} Chunks`);
    }
  }
}
