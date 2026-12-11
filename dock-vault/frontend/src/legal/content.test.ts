import { describe, expect, it } from "vitest";
import { LEGAL, legalDoc } from "./content";

describe("legal content", () => {
  it("español e inglés tienen las mismas secciones, en el mismo orden", () => {
    for (const kind of ["terms", "privacy"] as const) {
      expect(LEGAL.es[kind].sections).toHaveLength(LEGAL.en[kind].sections.length);
      LEGAL.es[kind].sections.forEach((section, i) => expect(section.body).toHaveLength(LEGAL.en[kind].sections[i].body.length));
    }
  });
  it("elige el idioma por el prefijo y cae en español", () => {
    expect(legalDoc("terms", "en-us").title).toBe("Terms of use");
    expect(legalDoc("privacy", "es").title).toBe("Política de privacidad");
    expect(legalDoc("terms", "fr").title).toBe("Términos de uso");
  });
  it("ninguna sección está vacía", () => {
    for (const lang of Object.values(LEGAL)) for (const doc of Object.values(lang)) for (const s of doc.sections) {
      expect(s.heading).not.toBe("");
      expect(s.body.every((p) => p.length > 10)).toBe(true);
    }
  });
});
