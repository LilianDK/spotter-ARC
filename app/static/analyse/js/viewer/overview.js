// Reiter „Überblick“: worum es geht, Management-Bericht und Eintrag in der Übersicht
import { errorHtml, esc } from "../dom.js";
import { VERDICTS } from "../state.js";
import { fileUrl } from "../menu.js";
import { hint, label, points } from "./html.js";
import { spotterHtml } from "./spotter.js";

function reportHtml(t) {
  const made = t.analysis && (t.analysis.content || t.analysis.contract);
  return `${label("Management-Bericht")}${made ? "" : hint(errorHtml("Der Bericht konnte nicht erstellt werden."))}
    <div class="part-tools">${made ? '<button class="primary" type="button" data-report>Bericht öffnen</button>' : ""}<button class="secondary" type="button" data-rebuild>Neu erstellen</button></div>
    ${t.reportError ? hint(errorHtml(t.reportError)) : ""}`;
}

function fileHtml(t) {
  return `${label("Opportunity File")}
    ${t.fileId ? hint("Arbeitsgrundlage für das Angebot, auf einer eigenen Seite. Bleibt auch nach dem Neuladen erhalten.") : ""}
    ${t.fileError ? hint(errorHtml(t.fileError)) : ""}
    ${t.fileId ? `<div class="part-tools"><a class="button primary" href="${fileUrl(t.fileId)}" target="_blank" rel="noopener">Opportunity File öffnen</a></div>` : ""}`;
}

export function overviewHtml(t) {
  const verdict = t.result ? `<span class="verdict ${t.result.verdict}">${VERDICTS[t.result.verdict]}</span>` : "";
  if (!t.overview) return verdict + hint(t.running ? `${esc(t.progress)} …` : errorHtml(t.error || "Die Zusammenfassung konnte nicht erstellt werden.")) + (t.running || !t.fileId ? "" : fileHtml(t));
  return verdict + points(t, "Worum geht es?", t.overview.summary) + (t.running ? "" : fileHtml(t) + reportHtml(t) + spotterHtml(t));
}
