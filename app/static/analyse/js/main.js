// Einstieg: alle Bereiche verdrahten und Daten laden
import { $ } from "./dom.js";
import { api } from "./api.js";
import { onChange, state } from "./state.js";
import { initAccordion } from "./panels/accordion.js";
import { loadAccess } from "./access.js";
import { initCriteria, renderCriteriaState } from "./panels/criteria.js";
import { initAnatomy, renderAnatomyState } from "./panels/anatomy.js";
import { initLegal, renderLegal } from "./panels/legal.js";
import { initChatPrompt, renderChatPromptState } from "./panels/chat-prompt.js";
import { initReportPrompts } from "./panels/report-prompts.js";
import { initUpload } from "./panels/upload.js";
import { initResults, renderResults } from "./results.js";
import { initViewer } from "./viewer/index.js";
import { initMenu } from "./menu.js";
import { checkHealth } from "./health.js";

await loadAccess();   // zuerst, davon hängt ab, was sichtbar und änderbar ist
initCriteria();
initAnatomy();
initLegal();
initChatPrompt();
initReportPrompts();
await initUpload();
$("view-only").hidden = state.editor;
initResults();
initViewer();
onChange(renderResults);
initMenu({ newTab: true, onRemove: (id) => {
  state.tenders.filter((t) => t.fileId === id).forEach((t) => { t.fileId = null; });
  renderResults();
} });

[state.criteria, state.anatomy, state.legal, state.chatPrompt, state.reportSections] = await Promise.all([
  api.getCriteria(), api.getAnatomy(), api.getLegal(), api.getChatPrompt(), api.getReportPrompts(),
]);
renderCriteriaState();
renderAnatomyState();
renderLegal();
renderChatPromptState();
initAccordion();   // erst nach dem Laden, damit aufgeklappte Abschnitte gefüllt werden
renderResults();
checkHealth();
