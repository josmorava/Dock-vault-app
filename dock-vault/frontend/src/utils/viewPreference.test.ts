import { describe, expect, it } from "vitest";
import { loadView, saveView } from "./viewPreference";

const memory = () => {
  const data = new Map<string, string>();
  return { getItem: (k: string) => data.get(k) ?? null, setItem: (k: string, v: string) => void data.set(k, v) };
};

describe("preferencia de vista", () => {
  it("por defecto es la cuadrícula", () => {
    expect(loadView(memory())).toBe("grid");
  });
  it("recuerda la lista", () => {
    const store = memory();
    saveView("list", store);
    expect(loadView(store)).toBe("list");
    saveView("grid", store);
    expect(loadView(store)).toBe("grid");
  });
  it("ignora valores raros", () => {
    const store = memory();
    store.setItem("docvault.documents.view", "tabla");
    expect(loadView(store)).toBe("grid");
  });
  it("si el almacenamiento falla, no rompe", () => {
    const broken = {
      getItem: () => {
        throw new Error("bloqueado");
      },
      setItem: () => {
        throw new Error("bloqueado");
      },
    };
    expect(loadView(broken)).toBe("grid");
    expect(() => saveView("list", broken)).not.toThrow();
  });
  it("sin almacenamiento tampoco", () => {
    expect(loadView(undefined)).toBe("grid");
    expect(() => saveView("list", undefined)).not.toThrow();
  });
});
