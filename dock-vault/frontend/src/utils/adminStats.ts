/** Cálculos del panel de administración. */

/** Porcentaje usado de un total (0–100, entero; nunca pasa de 100 aunque se exceda). */
export function percentUsed(used: number, total: number): number {
  if (!total || total <= 0) return 0;
  return Math.min(100, Math.round((used / total) * 100));
}

/** Alto (%) de una barra de un gráfico: proporcional al máximo, con un mínimo visible si hay algo. */
export function barHeight(value: number, max: number): number {
  if (value <= 0 || max <= 0) return 2;
  return Math.max(8, Math.round((value / max) * 100));
}
