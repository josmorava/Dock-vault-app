import { describe, expect, it } from "vitest";
import { centeredScroll, scrollEdges, scrollStep } from "./scroll";

describe("scrollEdges", () => {
  it("al principio solo hay flecha a la derecha", () => {
    expect(scrollEdges(0, 300, 900)).toEqual({ left: false, right: true });
  });
  it("en medio hay las dos", () => {
    expect(scrollEdges(200, 300, 900)).toEqual({ left: true, right: true });
  });
  it("al final solo hay flecha a la izquierda (con margen de redondeo)", () => {
    expect(scrollEdges(599, 300, 900)).toEqual({ left: true, right: false });
  });
  it("si todo cabe no hay ninguna", () => {
    expect(scrollEdges(0, 300, 300)).toEqual({ left: false, right: false });
  });
});

describe("scrollStep", () => {
  it("avanza el 70 % del ancho visible, con un mínimo", () => {
    expect(scrollStep(400)).toBe(280);
    expect(scrollStep(100)).toBe(120);
  });
});

describe("centeredScroll", () => {
  it("centra el elemento", () => {
    expect(centeredScroll(500, 100, 300, 1200)).toBe(400);
  });
  it("no se sale por los extremos", () => {
    expect(centeredScroll(10, 80, 300, 1200)).toBe(0);
    expect(centeredScroll(1150, 80, 300, 1200)).toBe(900);
  });
});
