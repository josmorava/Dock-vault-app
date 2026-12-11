import { nextTick } from "vue";

/** Cambia el estado con una View Transition (leve) si el navegador la tiene y la persona no pidió menos
 *  movimiento; si no, solo aplica el cambio. Devuelve cuando el cambio ya está en pantalla. */
export async function withViewTransition(update: () => void | Promise<void>): Promise<void> {
  const start = (document as Document & { startViewTransition?: (cb: () => Promise<void>) => { finished: Promise<void> } })
    .startViewTransition;
  const calm = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  if (!start || calm) {
    await update();
    await nextTick();
    return;
  }
  const transition = start.call(document, async () => {
    await update();
    await nextTick();
  });
  await transition.finished.catch(() => undefined);
}

/** ¿Se puede animar? (hay View Transitions y la persona no pidió menos movimiento). */
export function canAnimateTransitions(): boolean {
  return typeof (document as Document & { startViewTransition?: unknown }).startViewTransition === "function" && !window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
}
