/** Filtros del registro de actividad global ↔ parámetros de la URL. */
export interface ActivityFilters {
  user: string;
  action: string;
  status: string;
  from: string;
  to: string;
  q: string;
}

/** Cuántos filtros tienen valor. */
export function activeFilters(filters: ActivityFilters): number {
  return Object.values(filters).filter((value) => value.trim() !== "").length;
}

/** Los filtros con valor como cadena de consulta (sin `?`); vacía si no hay ninguno. */
export function toQuery(filters: ActivityFilters): string {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) if (value.trim() !== "") params.set(key, value.trim());
  return params.toString();
}
