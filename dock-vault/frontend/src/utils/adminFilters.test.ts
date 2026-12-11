import { describe, expect, it } from "vitest";
import { activeFilters, toQuery } from "./adminFilters";

const empty = { user: "", action: "", status: "", from: "", to: "", q: "" };

describe("adminFilters", () => {
  it("sin filtros no hay consulta", () => {
    expect(activeFilters(empty)).toBe(0);
    expect(toQuery(empty)).toBe("");
  });
  it("solo incluye los que tienen valor y recorta espacios", () => {
    const filters = { ...empty, status: "failed", q: "  ana " };
    expect(activeFilters(filters)).toBe(2);
    expect(toQuery(filters)).toBe("status=failed&q=ana");
  });
  it("escapa los caracteres especiales", () => {
    expect(toQuery({ ...empty, q: "a&b=c" })).toBe("q=a%26b%3Dc");
  });
});
