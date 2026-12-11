/** Registro en la consola del navegador solo en desarrollo, con el mismo formato que los logs del servidor:
 *  «[DocVault] acción :: mensaje :: clave=valor». Sirve para interpretar de un vistazo qué pasó al subir un archivo. */
export type LogLevel = "info" | "warn" | "error";

export function devLog(level: LogLevel, action: string, message: string, fields: Record<string, unknown> = {}): void {
  if (!import.meta.env.DEV) return;
  const tail = Object.entries(fields)
    .filter(([, value]) => value !== undefined && value !== null && value !== "")
    .map(([key, value]) => `${key}=${value}`)
    .join(" ");
  console[level](`[DocVault] ${action} :: ${message}${tail ? ` :: ${tail}` : ""}`);
}

/** Registro con cronómetro para una operación (editar, reemplazar, eliminar…): `ok` y `error` añaden los
 *  milisegundos desde que se creó. Mismos campos y formato que `devLog`. */
export function timedLog(action: string, fields: Record<string, unknown> = {}) {
  const started = performance.now();
  const ms = () => Math.round(performance.now() - started);
  return {
    ok: (message: string, extra: Record<string, unknown> = {}) => devLog("info", action, message, { ...fields, ...extra, ms: ms() }),
    error: (message: string, extra: Record<string, unknown> = {}) => devLog("error", action, message, { ...fields, ...extra, ms: ms() }),
  };
}
