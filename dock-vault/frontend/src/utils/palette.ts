/** Paleta de comandos (⌘K): lista de órdenes y su filtro. Lógica pura, sin Vue. */
export interface Command {
  id: string;
  label: string;
  /** Palabras extra con las que también se encuentra (sin tildes ni mayúsculas). */
  keywords?: string;
  href: string;
  hint?: string;
}

/** Minúsculas y sin tildes, para que «papelera», «Papelera» y «pápelera» coincidan. */
export function fold(text: string): string {
  return text.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim();
}

/** Las órdenes que contienen todas las palabras escritas, las que empiezan por ellas primero. Sin texto, todas. */
export function filterCommands(commands: Command[], query: string): Command[] {
  const words = fold(query).split(/\s+/).filter(Boolean);
  if (!words.length) return commands;
  const matches = commands.filter((command) => {
    const haystack = fold(`${command.label} ${command.keywords ?? ""}`);
    return words.every((word) => haystack.includes(word));
  });
  const first = fold(query);
  return [...matches].sort((a, b) => Number(fold(b.label).startsWith(first)) - Number(fold(a.label).startsWith(first)));
}

/** Mueve la selección con las flechas sin salirse de la lista (da la vuelta). */
export function moveIndex(current: number, delta: number, length: number): number {
  if (length <= 0) return 0;
  return (current + delta + length) % length;
}
