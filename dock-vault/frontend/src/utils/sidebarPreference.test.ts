import { describe, expect, it } from "vitest";
import { loadCollapsed, saveCollapsed } from "./sidebarPreference";

function fakeStorage(initial: Record<string, string> = {}) {
  const data = { ...initial };
  return {
    data,
    getItem: (k: string) => data[k] ?? null,
    setItem: (k: string, v: string) => {
      data[k] = v;
    },
  };
}

describe("sidebarPreference", () => {
  it("por defecto el panel está abierto", () => {
    expect(loadCollapsed(fakeStorage())).toBe(false);
  });

  it("recuerda que se redujo y que se volvió a abrir", () => {
    const storage = fakeStorage();
    saveCollapsed(true, storage);
    expect(loadCollapsed(storage)).toBe(true);
    saveCollapsed(false, storage);
    expect(loadCollapsed(storage)).toBe(false);
  });

  it("sin almacenamiento o si falla, no rompe y deja el panel abierto", () => {
    expect(loadCollapsed(undefined)).toBe(false);
    const broken = {
      getItem: () => {
        throw new Error("bloqueado");
      },
      setItem: () => {
        throw new Error("bloqueado");
      },
    };
    expect(loadCollapsed(broken)).toBe(false);
    expect(() => saveCollapsed(true, broken)).not.toThrow();
  });
});
