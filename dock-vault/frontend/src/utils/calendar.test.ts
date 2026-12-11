import { describe, expect, it } from "vitest";
import { formatDisplay, monthGrid, monthLabel, parseISO, shiftMonth, toISO, todayISO, weekdayLabels } from "./calendar";

describe("calendar", () => {
  it("toISO y parseISO son inversas y rechazan fechas imposibles", () => {
    expect(toISO(2026, 0, 5)).toBe("2026-01-05");
    expect(parseISO("2026-02-28")).toEqual({ year: 2026, month: 1, day: 28 });
    expect(parseISO("2026-02-30")).toBeNull();
    expect(parseISO("26-1-1")).toBeNull();
    expect(parseISO("")).toBeNull();
  });
  it("todayISO usa la fecha local", () => {
    expect(todayISO(new Date(2026, 11, 9, 23, 59))).toBe("2026-12-09");
  });
  it("monthGrid devuelve 42 días que empiezan en lunes", () => {
    const grid = monthGrid(2026, 11); // diciembre 2026: el 1 es martes
    expect(grid).toHaveLength(42);
    expect(grid[0]).toMatchObject({ iso: "2026-11-30", inMonth: false });
    expect(grid[1]).toMatchObject({ iso: "2026-12-01", day: 1, inMonth: true });
    expect(grid.filter((c) => c.inMonth)).toHaveLength(31);
  });
  it("shiftMonth cruza años en los dos sentidos", () => {
    expect(shiftMonth(2026, 11, 1)).toEqual({ year: 2027, month: 0 });
    expect(shiftMonth(2026, 0, -1)).toEqual({ year: 2025, month: 11 });
    expect(shiftMonth(2026, 5, -18)).toEqual({ year: 2024, month: 11 });
  });
  it("etiquetas en español e inglés", () => {
    expect(monthLabel(2026, 11, "es").toLowerCase()).toContain("diciembre");
    expect(monthLabel(2026, 11, "en")).toContain("December");
    expect(weekdayLabels("en")[0]).toMatch(/^Mon/);
    expect(weekdayLabels("es")).toHaveLength(7);
    expect(formatDisplay("2026-12-09", "en")).toContain("2026");
    expect(formatDisplay("basura", "en")).toBe("");
  });
});
