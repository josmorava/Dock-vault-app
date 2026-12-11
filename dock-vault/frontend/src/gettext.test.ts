import { afterEach, describe, expect, it } from "vitest";
import { _, interpolate, n_ } from "./gettext";

afterEach(() => {
  delete window.gettext;
  delete window.ngettext;
  delete window.interpolate;
});

describe("gettext sin catálogo", () => {
  it("devuelve el texto original", () => {
    expect(_("Documents")).toBe("Documents");
  });

  it("elige singular o plural", () => {
    expect(n_("%s document", "%s documents", 1)).toBe("%s document");
    expect(n_("%s document", "%s documents", 3)).toBe("%s documents");
  });

  it("interpola con %s y %(nombre)s", () => {
    expect(interpolate("%s de %s", ["1", "5"])).toBe("1 de 5");
    expect(interpolate("Hola %(name)s", { name: "Ana" }, true)).toBe("Hola Ana");
  });
});

describe("gettext con catálogo", () => {
  it("usa las funciones globales de Django", () => {
    window.gettext = (m) => (m === "Documents" ? "Documentos" : m);
    window.ngettext = (s, p, n) => (n === 1 ? "1 documento" : `${n} documentos`) + (s ? "" : p);
    expect(_("Documents")).toBe("Documentos");
    expect(_("Unknown")).toBe("Unknown");
    expect(n_("%s document", "%s documents", 2)).toBe("2 documentos");
  });
});
