import { beforeEach, describe, expect, it } from "vitest";
import { markReturn, saveScroll, takeScroll } from "./scrollMemory";

function memory() {
  const data = new Map<string, string>();
  return {
    getItem: (key: string) => data.get(key) ?? null,
    setItem: (key: string, value: string) => void data.set(key, value),
    removeItem: (key: string) => void data.delete(key),
    size: () => data.size,
  };
}

let store: ReturnType<typeof memory>;
beforeEach(() => (store = memory()));

describe("scrollMemory", () => {
  it("devuelve la posición solo si se volvió con la miga", () => {
    saveScroll("/documents/?q=a", 640, store);
    expect(takeScroll("/documents/?q=a", store)).toBeNull(); // entrada normal: arriba
    saveScroll("/documents/?q=a", 640, store);
    markReturn(store);
    expect(takeScroll("/documents/?q=a", store)).toBe(640);
  });
  it("se gasta al leerla", () => {
    saveScroll("/documents/", 300, store);
    markReturn(store);
    takeScroll("/documents/", store);
    expect(takeScroll("/documents/", store)).toBeNull();
    expect(store.size()).toBe(0);
  });
  it("no vale para otra lista", () => {
    saveScroll("/documents/?q=a", 300, store);
    markReturn(store);
    expect(takeScroll("/documents/?q=b", store)).toBeNull();
  });
  it("solo recuerda listas de la propia app", () => {
    saveScroll("/settings", 300, store);
    saveScroll("https://evil.example/documents/", 300, store);
    expect(store.size()).toBe(0);
  });
  it("redondea y no admite negativos", () => {
    saveScroll("/notes/", -5.4, store);
    markReturn(store);
    expect(takeScroll("/notes/", store)).toBe(0);
  });
  it("datos rotos no dan error", () => {
    store.setItem("docvault.scroll", "{no es json");
    expect(takeScroll("/documents/", store)).toBeNull();
    expect(() => markReturn(store)).not.toThrow();
  });
});
