/** Formatos de tamaño y fecha según el idioma activo (es / en-us). */

export function formatBytes(bytes: number, locale = "es"): string {
  if (bytes < 1024) return `${bytes} B`;
  const units = ["KB", "MB", "GB"];
  let value = bytes / 1024;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  const number = new Intl.NumberFormat(locale, { maximumFractionDigits: 1 }).format(value);
  return `${number} ${units[unit]}`;
}

export function formatDate(iso: string, locale = "es"): string {
  return new Intl.DateTimeFormat(locale, { dateStyle: "medium" }).format(new Date(iso));
}

export function formatDateTime(iso: string, locale = "es"): string {
  return new Intl.DateTimeFormat(locale, { dateStyle: "medium", timeStyle: "short" }).format(new Date(iso));
}

/** Días hasta una fecha «AAAA-MM-DD» (negativo si ya pasó), contando desde hoy a las 00:00 locales. */
export function daysUntil(dateIso: string, today: Date = new Date()): number {
  const [y, m, d] = dateIso.split("-").map(Number);
  const target = new Date(y, m - 1, d).getTime();
  const start = new Date(today.getFullYear(), today.getMonth(), today.getDate()).getTime();
  return Math.round((target - start) / 86_400_000);
}

/** Una fecha «AAAA-MM-DD» (sin hora) en formato legible, sin que la zona horaria la mueva de día. */
export function formatDay(dateIso: string, locale = "es"): string {
  const [y, m, d] = dateIso.split("-").map(Number);
  return new Intl.DateTimeFormat(locale, { dateStyle: "medium" }).format(new Date(y, m - 1, d));
}
