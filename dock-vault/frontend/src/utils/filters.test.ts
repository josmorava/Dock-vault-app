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

describe("activeChips y withoutFilter", async () => {
  const { activeChips, withoutFilter, DEFAULT_FILTERS } = await import("./filters");
  const names = { categories: [{ id: "c1", name: "Salud" }], tags: [{ id: "t1", name: "viaje" }], favorites: "Favoritos", expiring: "Por vencer" };

  it("sin filtros no hay chips", () => {
    expect(activeChips(DEFAULT_FILTERS, names)).toEqual([]);
  });
  it("un chip por filtro activo, con su nombre", () => {
    const chips = activeChips({ ...DEFAULT_FILTERS, q: " pasaporte ", category: "c1", tag: "t1", favorite: true, expiring: true }, names);
    expect(chips.map((c) => c.key)).toEqual(["q", "category", "tag", "favorite", "expiring"]);
    expect(chips.map((c) => c.label)).toEqual(["“pasaporte”", "Salud", "#viaje", "Favoritos", "Por vencer"]);
  });
  it("un id que ya no existe no genera chip", () => {
    expect(activeChips({ ...DEFAULT_FILTERS, category: "zzz" }, names)).toEqual([]);
  });
  it("quitar un chip deja los demás y el orden", () => {
    const filters = { ...DEFAULT_FILTERS, q: "a", favorite: true, sort: "name" as const };
    expect(withoutFilter(filters, "favorite")).toEqual({ ...DEFAULT_FILTERS, q: "a", sort: "name" });
  });
});
