/** Filtros de la lista de documentos: de los controles a la URL y de vuelta. El servidor es quien manda
 *  (normaliza lo que llega); aquí solo se arma la petición y se decide qué cuenta como «filtro activo». */
import type { DocFilters } from "../types";

export const DEFAULT_FILTERS: DocFilters = { q: "", category: "", tag: "", favorite: false, expiring: false, sort: "recent" };

/** Parámetros de la URL: solo lo que se aparta del valor por defecto (la URL queda corta y limpia). */
export function buildQuery(filters: DocFilters, page = 1): Record<string, string | number> {
  const query: Record<string, string | number> = {};
  const q = filters.q.trim();
  if (q) query.q = q;
  if (filters.category) query.category = filters.category;
  if (filters.tag) query.tag = filters.tag;
  if (filters.favorite) query.favorite = 1;
  if (filters.expiring) query.expiring = 1;
  if (filters.sort !== DEFAULT_FILTERS.sort) query.sort = filters.sort;
  if (page > 1) query.page = page;
  return query;
}

/** ¿Hay algo que oculte documentos? El orden no cuenta: cambia el orden, no lo que se ve. */
export function hasActiveFilters(filters: DocFilters): boolean {
  return Boolean(filters.q.trim() || filters.category || filters.tag || filters.favorite || filters.expiring);
}

/** Quita todos los filtros pero conserva el orden elegido. */
export function clearedFilters(filters: DocFilters): DocFilters {
  return { ...DEFAULT_FILTERS, sort: filters.sort };
}
