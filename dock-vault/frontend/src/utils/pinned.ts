/** Atajos fijados en el menú lateral: a dónde llevan y cuándo están activos. */

import type { PinnedShortcut } from "../types";

/** La lista de documentos ya filtrada por esa categoría o etiqueta. */
export function shortcutHref(item: PinnedShortcut): string {
  return `/documents/?${item.kind}=${item.id}`;
}

/** ¿Es la lista que se está viendo? Solo si el único filtro es ese atajo (con otros, ya es otra búsqueda). */
export function shortcutActive(item: PinnedShortcut, url: string): boolean {
  const [path, query = ""] = url.split("?");
  if (path !== "/documents/") return false;
  const params = new URLSearchParams(query);
  const filters = ["q", "category", "tag", "favorite", "expiring"].filter((key) => params.has(key));
  return filters.length === 1 && params.get(item.kind) === item.id;
}
