import { describe, expect, it } from "vitest";
import { loadNoteSort, loadSort, parseNoteSort, parseSort, saveNoteSort, saveSort } from "./sortPreference";

function memory(initial?: string) {
  let value = initial ?? null;
  return { getItem: () => value, setItem: (_k: string, v: string) => void (value = v) };
}

describe("sortPreference", () => {
  it("un valor desconocido vuelve a «recientes»", () => {
    expect(parseSort("hack")).toBe("recent");
    expect(parseSort(null)).toBe("recent");
    expect(parseSort("name")).toBe("name");
    expect(parseSort("size")).toBe("size");
  });
  it("guarda y lee", () => {
    const store = memory();
    saveSort("expiration", store);
    expect(loadSort(store)).toBe("expiration");
  });
  it("sin almacenamiento o si falla, «recientes»", () => {
    expect(loadSort(undefined)).toBe("recent");
    expect(loadSort({ getItem: () => { throw new Error("no"); } })).toBe("recent");
    expect(() => saveSort("name", { setItem: () => { throw new Error("no"); } })).not.toThrow();
  });
});

describe("orden de las notas", () => {
  it("solo acepta sus tres órdenes", () => {
    expect(parseNoteSort("title")).toBe("title");
    expect(parseNoteSort("due")).toBe("due");
    expect(parseNoteSort("size")).toBe("recent");
    expect(parseNoteSort(undefined)).toBe("recent");
  });
  it("guarda y lee, y sin almacenamiento no falla", () => {
    const store = memory();
    saveNoteSort("due", store);
    expect(loadNoteSort(store)).toBe("due");
    expect(loadNoteSort(undefined)).toBe("recent");
    expect(() => saveNoteSort("title", { setItem: () => { throw new Error("no"); } })).not.toThrow();
  });
});
