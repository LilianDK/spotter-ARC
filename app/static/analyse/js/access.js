// Rechte des angemeldeten Nutzers. Der Server prüft sie bei jedem Aufruf, hier wird nur ausgeblendet, was nicht erlaubt ist.
import { api } from "./api.js";
import { settings } from "./dom.js";
import { state } from "./state.js";

/** Attribute für Eingabefelder, die nur der Admin ändern darf. */
export const locked = () => ` data-prompt${state.admin ? "" : " readonly"}`;

/** Nutzer laden und Oberfläche anpassen. Wie in der Übersicht gilt beim Admin der unter „Ansicht als“ gewählte Nutzer. */
export async function loadAccess() {
  const users = await api.listUsers();
  const [me] = users;
  const chosen = me.right === "admin" ? settings.get("test-user", me.id) : me.id;
  const user = users.find((u) => u.id === chosen) || me;
  Object.assign(state, { userId: user.id, department: user.department, admin: user.right === "admin", editor: ["admin", "anlegen"].includes(user.right) });
  document.body.classList.toggle("prompts-locked", !state.admin);
  document.body.classList.toggle("view-only", !state.editor);
  document.querySelectorAll("[data-prompt]").forEach((el) => { el.readOnly = !state.admin; });
  document.querySelectorAll("[data-close]").forEach((el) => { el.textContent = state.admin ? "Abbrechen" : "Schließen"; });
  document.querySelectorAll("[data-access]").forEach((el) => { el.hidden = state.admin; });
}
