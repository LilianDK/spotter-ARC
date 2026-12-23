// Management-Bericht einer Ausschreibung: Daten zusammenstellen, öffnen und ablegen
import { api } from "./api.js";
import { clauses } from "./clauses.js";

/** Betrag aus dem Formular, leer = null. */
export const amount = (value) => (value === "" || value == null ? null : Number(value));

/** Angaben für den Server. Titel, Auftraggeber, Frist und Volumen kommen aus dem geprüften Formular. */
export function reportData(t) {
  const e = t.entry || {};
  return { title: e.title || t.name, client: e.client || "", verdict: t.result?.verdict || "", deadline: e.deadline || null,
    volume_eur: amount(e.volume_eur), content: t.analysis?.content || {}, contract: t.analysis?.contract || {}, clauses: clauses(t), passages: t.passages };
}

/** Bericht in einem neuen Tab zeigen. Das Fenster öffnet sofort, sonst hält der Browser es für Werbung. */
export async function openReport(t) {
  const tab = window.open("", "_blank");
  try {
    const url = URL.createObjectURL(await api.previewReport(reportData(t)));
    if (tab) tab.location = url;
    setTimeout(() => URL.revokeObjectURL(url), 60000);
    if (!tab) throw new Error("Der Browser hat das neue Fenster blockiert.");
  } catch (err) {
    if (tab && tab.location.href === "about:blank") tab.close();
    throw err;
  }
}

/** Bericht auf dem Server ablegen und seine Adresse liefern. */
export async function publishReport(t) {
  const { path, url } = await api.saveReport(reportData(t));
  return url || new URL(`../api/analyse/${path}`, document.baseURI).href;
}
