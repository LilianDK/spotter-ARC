// System-Prompt für den Chat mit den Unterlagen bearbeiten
import { $, errorHtml, okHtml } from "../dom.js";
import { api } from "../api.js";
import { state } from "../state.js";
import { onOpen, setOpen } from "./accordion.js";

export function renderChatPromptState() {
  $("chat-prompt-state").textContent = state.chatPrompt.text === state.chatPrompt.default ? "Standard" : "Angepasst";
}

/** Leerer Text setzt auf den Standard zurück. */
async function save(text) {
  try {
    state.chatPrompt = await api.saveChatPrompt(text);
  } catch (err) {
    $("chat-prompt-msg").innerHTML = errorHtml(err.message);
    return;
  }
  $("chat-prompt-text").value = state.chatPrompt.text;
  renderChatPromptState();
  $("chat-prompt-msg").innerHTML = okHtml("Gespeichert. Gilt ab der nächsten Frage.");
}

export function initChatPrompt() {
  $("chat-prompt-save").addEventListener("click", () => save($("chat-prompt-text").value));
  $("chat-prompt-reset").addEventListener("click", () => save(""));
  $("chat-prompt-cancel").addEventListener("click", () => setOpen("chat", false));
  onOpen("chat", () => {
    $("chat-prompt-text").value = state.chatPrompt.text;
    $("chat-prompt-msg").textContent = "";
  });
}
