// Anmelden und Abmelden
import { $, showError } from "./dom.js";
import { api } from "./api.js";
import { state } from "./state.js";

const form = $("login");

/** Nur noch das Anmeldeformular zeigen und geladene Daten verwerfen. */
export function showLogin() {
  if (!$("view-login").hidden) return;
  Object.assign(state, { tenders: [], users: [], fields: [], departments: [], selectedId: null, userId: null });
  ["view-tenders", "view-admin", "nav", "account", "user-switch"].forEach((id) => { $(id).hidden = true; });
  $("rows").innerHTML = $("field-rows").innerHTML = $("user-rows").innerHTML = "";
  $("view-login").hidden = false;
  form.elements.name.focus();
}

export function initLogin(onSuccess) {
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const button = form.querySelector("button");
    button.disabled = true;
    try {
      await api.login(form.elements.name.value, form.elements.password.value);
      $("login-msg").textContent = "";
      form.reset();
      await onSuccess();
    } catch (err) {
      form.elements.password.value = "";
      showError("login-msg", err);
    } finally { button.disabled = false; }
  });
  $("logout").addEventListener("click", async () => {
    try {
      await api.logout();
      showLogin();
    } catch (err) { showError("list-msg", err); }
  });
}
