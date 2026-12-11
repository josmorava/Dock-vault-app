import { describe, expect, it } from "vitest";
import { recalledList, rememberList } from "./listMemory";

const memory = () => {
  const data = new Map<string, string>();
  return { getItem: (k: string) => data.get(k) ?? null, setItem: (k: string, v: string) => void data.set(k, v) };
};

describe("memoria de la lista", () => {
  it("sin nada guardado vuelve a la lista", () => {
    expect(recalledList(memory())).toBe("/documents/");
  });
  it("recuerda la lista con sus filtros", () => {
    const store = memory();
    rememberList("/documents/?q=cedula&favorite=1&sort=name", store);
    expect(recalledList(store)).toBe("/documents/?q=cedula&favorite=1&sort=name");
  });
  it("ignora direcciones que no son de la lista", () => {
    const store = memory();
    rememberList("https://malo.example/documents/", store);
    rememberList("//malo.example/", store);
    rememberList("/settings", store);
    rememberList("/documents/abc/", store);
    expect(recalledList(store)).toBe("/documents/");
  });
  it("un valor corrupto en el almacenamiento no se usa", () => {
    const store = memory();
    store.setItem("docvault.documents.lastList", "javascript:alert(1)");
    expect(recalledList(store)).toBe("/documents/");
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
    expect(recalledList(broken)).toBe("/documents/");
    expect(() => rememberList("/documents/?q=a", broken)).not.toThrow();
    expect(recalledList(undefined)).toBe("/documents/");
  });
});
