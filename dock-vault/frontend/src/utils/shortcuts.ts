/** Atajos de teclado globales. La lógica es pura (se prueba sin navegador); `AppLayout` solo la conecta. */

export type ShortcutAction = "palette" | "search" | "upload" | "new-note" | "help";

/** ¿Está la persona escribiendo en un campo? Entonces las teclas sueltas no son atajos. */
export function isTypingTarget(target: EventTarget | null): boolean {
  const el = target as HTMLElement | null;
  if (!el || typeof el.tagName !== "string") return false;
  const tag = el.tagName.toLowerCase();
  return tag === "input" || tag === "textarea" || tag === "select" || el.isContentEditable === true;
}

interface KeyLike {
  key: string;
  metaKey: boolean;
  ctrlKey: boolean;
  altKey: boolean;
  target: EventTarget | null;
}

/** La acción que dispara una tecla, o `null`. ⌘/Ctrl+K abre la paleta aunque se esté escribiendo; el resto solo fuera de campos. */
export function shortcutFor(event: KeyLike): ShortcutAction | null {
  const key = event.key.toLowerCase();
  if ((event.metaKey || event.ctrlKey) && key === "k") return "palette";
  if (event.metaKey || event.ctrlKey || event.altKey || isTypingTarget(event.target)) return null;
  if (key === "/") return "search";
  if (key === "u") return "upload";
  if (key === "n") return "new-note";
  if (key === "?") return "help";
  return null;
}

/** Eventos de ventana con los que el atajo llega a la página que sabe qué hacer. */
export const SHORTCUT_EVENT = "dv:shortcut";
