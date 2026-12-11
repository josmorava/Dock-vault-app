import { describe, expect, it } from "vitest";
import { addTag, normalizeTag, removeTag, suggestionsFor, TAG_COLORS, tagColor } from "./tags";

describe("etiquetas", () => {
  it("normaliza espacios y largo", () => {
    expect(normalizeTag("  Casa   grande ")).toBe("Casa grande");
    expect(normalizeTag("x".repeat(80))).toHaveLength(50);
  });
  it("no repite ignorando mayúsculas ni añade vacías", () => {
    const base = addTag([], "Viaje");
    expect(addTag(base, "viaje")).toBe(base);
    expect(addTag(base, "   ")).toBe(base);
    expect(addTag(base, "Casa")).toEqual(["Viaje", "Casa"]);
  });
  it("respeta el máximo", () => {
    const full = Array.from({ length: 10 }, (_, i) => `t${i}`);
    expect(addTag(full, "otra")).toBe(full);
  });
  it("quita una etiqueta", () => {
    expect(removeTag(["a", "b"], "a")).toEqual(["b"]);
  });
});

describe("sugerencias y colores", () => {
  const all = ["Familia", "Trabajo", "Trámites", "familiar"];
  it("filtra sin tildes ni mayúsculas y pone primero las que empiezan igual", () => {
    expect(suggestionsFor(all, [], "tra")).toEqual(["Trabajo", "Trámites"]);
    expect(suggestionsFor(all, [], "ami")).toEqual(["Familia", "Trámites", "familiar"]); // contiene, aunque no empiece
    expect(suggestionsFor(all, [], "TRAMI")).toEqual(["Trámites"]); // sin tildes ni mayúsculas
  });
  it("no repite las ya elegidas y respeta el límite; sin texto muestra las primeras", () => {
    expect(suggestionsFor(all, ["familia"], "")).toEqual(["Trabajo", "Trámites", "familiar"]);
    expect(suggestionsFor(all, [], "", 2)).toHaveLength(2);
  });
  it("tagColor es estable y sale de la paleta", () => {
    expect(tagColor("Familia")).toBe(tagColor("familia"));
    expect(TAG_COLORS).toContain(tagColor("cualquier cosa"));
  });
});
