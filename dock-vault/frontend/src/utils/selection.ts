/** Selección múltiple (spec 04): funciones puras sobre un conjunto de ids; siempre devuelven un conjunto nuevo
 *  para que Vue detecte el cambio. */

export function toggled(selected: ReadonlySet<string>, id: string): Set<string> {
  const next = new Set(selected);
  if (next.has(id)) next.delete(id);
  else next.add(id);
  return next;
}

/** Solo los que siguen en la lista (al filtrar o borrar, lo que ya no se ve deja de estar elegido). */
export function pruned(selected: ReadonlySet<string>, visible: readonly string[]): Set<string> {
  const shown = new Set(visible);
  return new Set([...selected].filter((id) => shown.has(id)));
}

export function allSelected(selected: ReadonlySet<string>, visible: readonly string[]): boolean {
  return visible.length > 0 && visible.every((id) => selected.has(id));
}

/** «Seleccionar todos» / «Quitar selección»: si ya están todos, vacía; si no, elige todos los visibles. */
export function toggledAll(selected: ReadonlySet<string>, visible: readonly string[]): Set<string> {
  return allSelected(selected, visible) ? new Set() : new Set(visible);
}

/** Marca o desmarca `id`; con Mayús (`shift`) y un ancla visible marca todo el rango entre el ancla y `id`
 *  (como en un gestor de archivos). Devuelve la selección nueva y el ancla para el siguiente clic. */
export function applyToggle(
  selected: ReadonlySet<string>,
  visible: readonly string[],
  anchor: string | null,
  id: string,
  shift: boolean,
): { selected: Set<string>; anchor: string } {
  const from = anchor === null ? -1 : visible.indexOf(anchor);
  const to = visible.indexOf(id);
  if (shift && from >= 0 && to >= 0) {
    const [start, end] = from < to ? [from, to] : [to, from];
    return { selected: new Set([...selected, ...visible.slice(start, end + 1)]), anchor: id };
  }
  return { selected: toggled(selected, id), anchor: id };
}
