/** Matemática del visor de imágenes (zoom, arrastre y giro). Funciones puras: el componente solo reparte los eventos. */

export interface ViewState {
  scale: number;
  x: number;
  y: number;
  rotation: 0 | 90 | 180 | 270;
}

export interface Size {
  width: number;
  height: number;
}

export const MIN_SCALE = 1;
export const MAX_SCALE = 5;
export const DOUBLE_TAP_SCALE = 2.5;
export const INITIAL_VIEW: ViewState = { scale: 1, x: 0, y: 0, rotation: 0 };

export const clampScale = (scale: number): number => Math.min(MAX_SCALE, Math.max(MIN_SCALE, scale));

/** Al girar 90° o 270° la imagen se ve «de lado»: se reduce lo justo para que siga cabiendo en la pantalla. */
export function fitForRotation(rotation: ViewState["rotation"], viewport: Size): number {
  if (rotation % 180 === 0) return 1;
  return Math.min(viewport.width / viewport.height, viewport.height / viewport.width);
}

/** Limita el desplazamiento: la imagen ampliada no se puede arrastrar más allá de sus bordes. */
export function clampPan(view: ViewState, viewport: Size): ViewState {
  if (view.scale <= MIN_SCALE) return { ...view, x: 0, y: 0 };
  const limitX = ((view.scale - 1) * viewport.width) / 2;
  const limitY = ((view.scale - 1) * viewport.height) / 2;
  return { ...view, x: Math.min(limitX, Math.max(-limitX, view.x)), y: Math.min(limitY, Math.max(-limitY, view.y)) };
}

/** Cambia el zoom manteniendo quieto el punto (`cx`, `cy`, relativo al centro de la pantalla): el dedo o el ratón
 *  se quedan sobre lo mismo que estaban viendo. */
export function zoomAt(view: ViewState, nextScale: number, cx: number, cy: number, viewport: Size): ViewState {
  const scale = clampScale(nextScale);
  const ratio = scale / view.scale;
  return clampPan({ ...view, scale, x: cx - (cx - view.x) * ratio, y: cy - (cy - view.y) * ratio }, viewport);
}

/** Doble toque: de «ajustada» pasa a ampliar; si ya estaba ampliada, vuelve a ajustarse. */
export function doubleTap(view: ViewState, cx: number, cy: number, viewport: Size): ViewState {
  return view.scale > MIN_SCALE ? { ...view, scale: 1, x: 0, y: 0 } : zoomAt(view, DOUBLE_TAP_SCALE, cx, cy, viewport);
}

export const distance = (a: { x: number; y: number }, b: { x: number; y: number }): number => Math.hypot(a.x - b.x, a.y - b.y);

export const nextRotation = (rotation: ViewState["rotation"]): ViewState["rotation"] => ((rotation + 90) % 360) as ViewState["rotation"];
