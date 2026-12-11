/** Paginación en el cliente de listas cortas (p. ej. el historial de actividad, que llega con 100 entradas). */

/** Alto aproximado de una fila del historial (dos líneas de texto con su espacio) y lo que ocupa todo lo demás:
 *  cabecera, pestañas, título de la tarjeta, texto de ayuda y el propio paginador. */
const ROW_HEIGHT = 58;
const CHROME_HEIGHT = 430;

/** Cuántas filas caben en pantalla sin que la página tenga que desplazarse; entre 5 y 12. */
export function pageSizeFor(viewportHeight: number, rowHeight = ROW_HEIGHT, chromeHeight = CHROME_HEIGHT): number {
  const fit = Math.floor((viewportHeight - chromeHeight) / rowHeight);
  return Math.min(12, Math.max(5, Number.isFinite(fit) ? fit : 5));
}

export const pageCount = (total: number, size: number): number => Math.max(1, Math.ceil(total / Math.max(1, size)));

/** Deja `page` (empezando en 1) dentro del rango válido. */
export const clampPage = (page: number, total: number, size: number): number => Math.min(Math.max(1, Math.trunc(page) || 1), pageCount(total, size));

export function pageSlice<T>(items: readonly T[], page: number, size: number): T[] {
  const current = clampPage(page, items.length, size);
  return items.slice((current - 1) * size, current * size);
}
