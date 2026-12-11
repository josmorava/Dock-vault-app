import { describe, expect, it } from "vitest";
import { clampPage, pageCount, pageSizeFor, pageSlice } from "./pagination";

describe("pageSizeFor", () => {
  it("cabe más en una pantalla alta", () => {
    expect(pageSizeFor(1200)).toBeGreaterThan(pageSizeFor(800));
  });
  it("nunca baja de 5 ni pasa de 12", () => {
    expect(pageSizeFor(300)).toBe(5);
    expect(pageSizeFor(4000)).toBe(12);
    expect(pageSizeFor(Number.NaN)).toBe(5);
  });
});

describe("pageCount y clampPage", () => {
  it("siempre hay al menos una página", () => {
    expect(pageCount(0, 8)).toBe(1);
    expect(pageCount(100, 8)).toBe(13);
    expect(pageCount(16, 8)).toBe(2);
  });
  it("deja la página dentro del rango", () => {
    expect(clampPage(0, 100, 8)).toBe(1);
    expect(clampPage(99, 100, 8)).toBe(13);
    expect(clampPage(Number.NaN, 100, 8)).toBe(1);
  });
});

describe("pageSlice", () => {
  const items = Array.from({ length: 20 }, (_, i) => i + 1);
  it("devuelve la porción de cada página", () => {
    expect(pageSlice(items, 1, 8)).toEqual([1, 2, 3, 4, 5, 6, 7, 8]);
    expect(pageSlice(items, 3, 8)).toEqual([17, 18, 19, 20]);
  });
  it("una página fuera de rango devuelve la última", () => {
    expect(pageSlice(items, 9, 8)).toEqual([17, 18, 19, 20]);
  });
  it("lista vacía", () => {
    expect(pageSlice([], 1, 8)).toEqual([]);
  });
});
