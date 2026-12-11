/** Reglas de las etiquetas (iguales a las del servidor): 1-50 caracteres, sin repetir ignorando mayúsculas, máx. 10. */
export const MAX_TAGS = 10;
export const MAX_TAG_LENGTH = 50;

export function normalizeTag(raw: string): string {
  return raw.split(/\s+/).filter(Boolean).join(" ").slice(0, MAX_TAG_LENGTH);
}

/** Añade una etiqueta si es válida y no está repetida; devuelve la lista nueva (o la misma si no cambia). */
export function addTag(tags: string[], raw: string, max = MAX_TAGS): string[] {
  const tag = normalizeTag(raw);
  if (!tag || tags.length >= max) return tags;
  if (tags.some((t) => t.toLowerCase() === tag.toLowerCase())) return tags;
  return [...tags, tag];
}

export function removeTag(tags: string[], tag: string): string[] {
  return tags.filter((t) => t !== tag);
}

/** Colores pastel de las etiquetas (los mismos de los stickers de categoría). Cada nombre siempre cae en el mismo. */
export const TAG_COLORS = ["#C7CCFF", "#A8EDEA", "#FFC2BF", "#FFE0A3", "#B5F0CD", "#BBD9FF", "#DCCBFF"];

export function tagColor(name: string): string {
  let hash = 0;
  for (const char of name.toLowerCase()) hash = (hash * 31 + char.charCodeAt(0)) >>> 0;
  return TAG_COLORS[hash % TAG_COLORS.length]!;
}

/** Sugerencias de las etiquetas ya usadas: sin las que ya están elegidas, que contengan lo escrito (sin mayúsculas ni
 *  tildes) y primero las que empiezan por ello. */
export function suggestionsFor(all: readonly string[], chosen: readonly string[], draft: string, limit = 6): string[] {
  const fold = (text: string) => text.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase();
  const taken = new Set(chosen.map(fold));
  const needle = fold(draft.trim());
  const matches = all.filter((tag) => !taken.has(fold(tag)) && fold(tag).includes(needle));
  const starts = matches.filter((tag) => fold(tag).startsWith(needle));
  return [...starts, ...matches.filter((tag) => !starts.includes(tag))].slice(0, limit);
}
