/** Lógica pura de la pantalla de Notas: de los controles a la URL, y qué cuenta como «cambios sin guardar». */
import type { NoteFilters } from "../types";

export const DEFAULT_NOTE_FILTERS: NoteFilters = { q: "", sort: "recent" };

/** Parámetros de la URL: solo lo que se aparta del valor por defecto (la URL queda corta y limpia). */
export function buildNotesQuery(filters: NoteFilters, page = 1): Record<string, string | number> {
  const query: Record<string, string | number> = {};
  const q = filters.q.trim();
  if (q) query.q = q;
  if (filters.sort !== DEFAULT_NOTE_FILTERS.sort) query.sort = filters.sort;
  if (page > 1) query.page = page;
  return query;
}

/** ¿Hay una búsqueda activa? El orden no cuenta: cambia el orden, no lo que se ve. */
export function hasNoteSearch(filters: NoteFilters): boolean {
  return filters.q.trim() !== "";
}

export interface NoteDraft {
  title: string;
  content: string;
  due_date: string;
  remind_at: string;
}

/** ¿Lo escrito se aparta de lo que había al abrir el formulario? (compara tal cual: un espacio también es un cambio) */
export function isDirty(initial: NoteDraft, current: NoteDraft): boolean {
  return (Object.keys(initial) as (keyof NoteDraft)[]).some((key) => initial[key] !== current[key]);
}

/** «2026-12-10T09:00» → «10 dic 2026, 9:00» sin que la zona horaria del navegador mueva la hora. */
export function formatReminder(local: string, locale = "es"): string {
  const [day, time] = local.split("T");
  const [y, m, d] = day.split("-").map(Number);
  const [hh, mm] = (time ?? "00:00").split(":").map(Number);
  return new Intl.DateTimeFormat(locale, { dateStyle: "medium", timeStyle: "short" }).format(new Date(y, m - 1, d, hh, mm));
}

/** Valor mínimo para el campo datetime-local: ahora mismo, al minuto («AAAA-MM-DDTHH:MM»). */
export function nowForInput(now: Date = new Date()): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}T${pad(now.getHours())}:${pad(now.getMinutes())}`;
}

/** «1.234 / 20.000» con el separador del idioma. */
export function formatCount(used: number, max: number, locale = "es"): string {
  const number = new Intl.NumberFormat(locale);
  return `${number.format(used)} / ${number.format(max)}`;
}

/** Cerca del tope (≥ 90 %) el contador avisa. */
export function nearLimit(used: number, max: number): boolean {
  return used >= max * 0.9;
}
