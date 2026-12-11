/** Comprobaciones rápidas de un archivo en el navegador, antes de enviarlo. El servidor repite todas
 *  (y además mira el contenido real), así que esto solo ahorra una subida inútil. */
import type { UploadLimits } from "../types";

export type FileProblem = { code: "bad_extension"; ext: string } | { code: "too_large"; size: number };

export function extensionOf(filename: string): string {
  const dot = filename.lastIndexOf(".");
  return dot > 0 ? filename.slice(dot).toLowerCase() : "";
}

export function checkFile(file: { name: string; size: number }, limits: UploadLimits): FileProblem | null {
  const ext = extensionOf(file.name);
  if (!limits.extensions.includes(ext)) return { code: "bad_extension", ext: ext || "(none)" };
  if (file.size > limits.max_mb * 1024 * 1024) return { code: "too_large", size: file.size };
  return null;
}

/** Nombre sugerido para el documento: el del archivo sin extensión y con espacios en lugar de guiones bajos. */
export function nameFromFile(filename: string): string {
  const dot = filename.lastIndexOf(".");
  const base = dot > 0 ? filename.slice(0, dot) : filename;
  return base.replace(/_+/g, " ").replace(/\s+/g, " ").trim();
}

/** Solo una foto puede tener reverso, y el reverso también tiene que ser una foto (spec 02, paso 2.10). */
export const PHOTO_EXTENSIONS = [".heic", ".jpeg", ".jpg", ".png"];

export function isPhoto(filename: string): boolean {
  return PHOTO_EXTENSIONS.includes(extensionOf(filename));
}

/** Los mismos límites de subida, pero solo con las extensiones de foto (para el reverso). */
export function photoLimits(limits: UploadLimits): UploadLimits {
  return { ...limits, extensions: limits.extensions.filter((ext) => PHOTO_EXTENSIONS.includes(ext)) };
}

/** Giro de la tarjeta frente/reverso: deslizar a la derecha gira hacia la derecha, a la izquierda al revés, y un
 *  toque (o Enter/Espacio) gira hacia la derecha. Devuelve el ángulo nuevo, o el mismo si el gesto no cuenta. */
export const SWIPE_MIN_PX = 40;
export function nextFlipAngle(angle: number, dx: number | null): number {
  if (dx === null) return angle + 180; // toque o teclado
  if (Math.abs(dx) < SWIPE_MIN_PX) return angle + 180; // un toque con algo de movimiento
  return angle + (dx > 0 ? 180 : -180);
}

export const showsBack = (angle: number) => Math.abs(Math.round(angle / 180)) % 2 === 1;

/** Ángulo al que hay que girar para ver el frente (`wantBack` falso) o el reverso, sin dar vueltas de más. */
export function faceAngle(angle: number, wantBack: boolean): number {
  return showsBack(angle) === wantBack ? angle : angle + 180;
}

/** Porcentaje entero entre 0 y 100 (el navegador a veces informa fracciones o pasa de 100). */
export function clampPercent(value: number): number {
  if (!Number.isFinite(value)) return 0;
  return Math.min(100, Math.max(0, Math.round(value)));
}
