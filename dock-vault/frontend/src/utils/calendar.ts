/** Calendario del selector de fechas: todo con fechas «de calendario» (año, mes, día) como texto `AAAA-MM-DD`, sin
 *  horas ni zonas horarias (así «1 de enero» nunca se corre un día). El mes va de 0 (enero) a 11 (diciembre). */

export interface DayCell {
  iso: string;
  day: number;
  inMonth: boolean;
}

const pad = (n: number) => String(n).padStart(2, "0");
export const toISO = (year: number, month: number, day: number): string => `${year}-${pad(month + 1)}-${pad(day)}`;

export function parseISO(value: string): { year: number; month: number; day: number } | null {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
  if (!match) return null;
  const [year, month, day] = [Number(match[1]), Number(match[2]) - 1, Number(match[3])];
  const check = new Date(Date.UTC(year, month, day));
  return check.getUTCFullYear() === year && check.getUTCMonth() === month && check.getUTCDate() === day ? { year, month, day } : null;
}

export function todayISO(now: Date = new Date()): string {
  return toISO(now.getFullYear(), now.getMonth(), now.getDate());
}

/** Mes de 6 semanas (42 días) que empieza en lunes: incluye los últimos días del mes anterior y los primeros del siguiente. */
export function monthGrid(year: number, month: number): DayCell[] {
  const firstWeekday = (new Date(Date.UTC(year, month, 1)).getUTCDay() + 6) % 7; // lunes = 0
  const cells: DayCell[] = [];
  for (let i = 0; i < 42; i++) {
    const date = new Date(Date.UTC(year, month, 1 - firstWeekday + i));
    const [y, m, d] = [date.getUTCFullYear(), date.getUTCMonth(), date.getUTCDate()];
    cells.push({ iso: toISO(y, m, d), day: d, inMonth: m === month });
  }
  return cells;
}

export function shiftMonth(year: number, month: number, delta: number): { year: number; month: number } {
  const total = year * 12 + month + delta;
  return { year: Math.floor(total / 12), month: ((total % 12) + 12) % 12 };
}

export function monthLabel(year: number, month: number, locale: string): string {
  return new Intl.DateTimeFormat(locale, { month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(Date.UTC(year, month, 1)));
}

/** Iniciales de los días, de lunes a domingo, en el idioma de la persona. */
export function weekdayLabels(locale: string): string[] {
  const format = new Intl.DateTimeFormat(locale, { weekday: "short", timeZone: "UTC" });
  return Array.from({ length: 7 }, (_, i) => format.format(new Date(Date.UTC(2024, 0, 1 + i)))); // 1-ene-2024 fue lunes
}

export function formatDisplay(value: string, locale: string): string {
  const parsed = parseISO(value);
  if (!parsed) return "";
  return new Intl.DateTimeFormat(locale, { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }).format(new Date(Date.UTC(parsed.year, parsed.month, parsed.day)));
}
