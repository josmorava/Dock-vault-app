import { describe, expect, it } from "vitest";
import { cleanMessage, MAX_REPORTS, ReportBudget } from "./errorReport";

describe("cleanMessage", () => {
  it("junta los espacios y corta lo largo", () => {
    expect(cleanMessage("a \n  b")).toBe("a b");
    expect(cleanMessage("x".repeat(500))).toHaveLength(300);
  });
  it("entiende los errores y los valores raros", () => {
    expect(cleanMessage(new TypeError("no es función"))).toBe("TypeError: no es función");
    expect(cleanMessage(undefined)).toBe("");
  });
});

describe("ReportBudget", () => {
  it("no repite un mensaje", () => {
    const budget = new ReportBudget();
    expect(budget.take("a")).toBe(true);
    expect(budget.take("a")).toBe(false);
  });
  it("tiene un tope por carga de página", () => {
    const budget = new ReportBudget();
    for (let i = 0; i < MAX_REPORTS; i++) expect(budget.take(`m${i}`)).toBe(true);
    expect(budget.take("otro")).toBe(false);
  });
});
