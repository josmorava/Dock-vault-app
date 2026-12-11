import { describe, expect, it } from "vitest";
import { buildNotesQuery, DEFAULT_NOTE_FILTERS, formatCount, formatReminder, hasNoteSearch, isDirty, nearLimit, nowForInput } from "./notes";

describe("buildNotesQuery", () => {
  it("sin nada que cambiar la URL queda vacía", () => {
    expect(buildNotesQuery(DEFAULT_NOTE_FILTERS)).toEqual({});
  });
  it("incluye la búsqueda sin espacios sobrantes, el orden distinto del defecto y la página", () => {
    expect(buildNotesQuery({ q: "  luz ", sort: "title" }, 3)).toEqual({ q: "luz", sort: "title", page: 3 });
  });
  it("la página 1 no se escribe", () => {
    expect(buildNotesQuery({ q: "", sort: "recent" }, 1)).toEqual({});
  });
});

describe("hasNoteSearch", () => {
  it("solo cuenta la búsqueda con texto, no el orden", () => {
    expect(hasNoteSearch({ q: "   ", sort: "title" })).toBe(false);
    expect(hasNoteSearch({ q: "luz", sort: "recent" })).toBe(true);
  });
});

describe("isDirty", () => {
  const initial = { title: "Luz", content: "pagar", due_date: "", remind_at: "" };
  it("igual → sin cambios", () => {
    expect(isDirty(initial, { ...initial })).toBe(false);
  });
  it("cualquier diferencia, incluso un espacio, es un cambio", () => {
    expect(isDirty(initial, { ...initial, title: "Luz " })).toBe(true);
    expect(isDirty(initial, { ...initial, content: "" })).toBe(true);
  });
  it("las fechas también cuentan", () => {
    expect(isDirty(initial, { ...initial, due_date: "2027-01-01" })).toBe(true);
    expect(isDirty(initial, { ...initial, remind_at: "2027-01-01T09:00" })).toBe(true);
  });
});

describe("contador", () => {
  it("formatea con el separador del idioma", () => {
    expect(formatCount(1234, 20000, "en-US")).toBe("1,234 / 20,000");
  });
  it("avisa al llegar al 90 %", () => {
    expect(nearLimit(17999, 20000)).toBe(false);
    expect(nearLimit(18000, 20000)).toBe(true);
  });
});

describe("fechas del recordatorio", () => {
  it("formatea sin mover la hora", () => {
    expect(formatReminder("2026-12-10T09:05", "en-US")).toBe("Dec 10, 2026, 9:05 AM");
  });
  it("el mínimo del campo es ahora, al minuto", () => {
    expect(nowForInput(new Date(2026, 0, 2, 3, 4, 59))).toBe("2026-01-02T03:04");
  });
});
