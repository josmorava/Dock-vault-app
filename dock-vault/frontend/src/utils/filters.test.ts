import { describe, expect, it } from "vitest";
import type { DocFilters } from "../types";
import { buildQuery, clearedFilters, DEFAULT_FILTERS, hasActiveFilters } from "./filters";

const base: DocFilters = { ...DEFAULT_FILTERS };

describe("buildQuery", () => {
  it("sin filtros no manda nada", () => {
    expect(buildQuery(base)).toEqual({});
  });
  it("manda solo lo que se aparta del valor por defecto", () => {
    expect(buildQuery({ ...base, q: "  cédula ", favorite: true, sort: "name" })).toEqual({ q: "cédula", favorite: 1, sort: "name" });
    expect(buildQuery({ ...base, category: "c1", tag: "t1", expiring: true })).toEqual({ category: "c1", tag: "t1", expiring: 1 });
  });
  it("una búsqueda de solo espacios no cuenta", () => {
    expect(buildQuery({ ...base, q: "   " })).toEqual({});
  });
  it("la página solo viaja desde la 2", () => {
    expect(buildQuery(base, 1)).toEqual({});
    expect(buildQuery({ ...base, q: "a" }, 3)).toEqual({ q: "a", page: 3 });
  });
});

describe("hasActiveFilters / clearedFilters", () => {
  it("el orden no es un filtro", () => {
    expect(hasActiveFilters({ ...base, sort: "expiration" })).toBe(false);
  });
  it("detecta cada filtro", () => {
    expect(hasActiveFilters({ ...base, q: "x" })).toBe(true);
    expect(hasActiveFilters({ ...base, category: "c" })).toBe(true);
    expect(hasActiveFilters({ ...base, tag: "t" })).toBe(true);
    expect(hasActiveFilters({ ...base, favorite: true })).toBe(true);
    expect(hasActiveFilters({ ...base, expiring: true })).toBe(true);
    expect(hasActiveFilters({ ...base, q: "   " })).toBe(false);
  });
  it("limpiar conserva el orden", () => {
    expect(clearedFilters({ ...base, q: "x", favorite: true, sort: "name" })).toEqual({ ...DEFAULT_FILTERS, sort: "name" });
  });
});
