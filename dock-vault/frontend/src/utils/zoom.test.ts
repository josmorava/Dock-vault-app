import { describe, expect, it } from "vitest";
import { clampPan, clampScale, distance, doubleTap, fitForRotation, INITIAL_VIEW, MAX_SCALE, nextRotation, zoomAt } from "./zoom";

const viewport = { width: 400, height: 800 };

describe("zoom", () => {
  it("clampScale limita entre 1 y el máximo", () => {
    expect(clampScale(0.2)).toBe(1);
    expect(clampScale(99)).toBe(MAX_SCALE);
    expect(clampScale(2)).toBe(2);
  });
  it("fitForRotation solo reduce cuando está de lado", () => {
    expect(fitForRotation(0, viewport)).toBe(1);
    expect(fitForRotation(180, viewport)).toBe(1);
    expect(fitForRotation(90, viewport)).toBeCloseTo(0.5);
    expect(fitForRotation(270, { width: 500, height: 500 })).toBe(1);
  });
  it("clampPan no deja arrastrar más allá de los bordes y centra a escala 1", () => {
    expect(clampPan({ ...INITIAL_VIEW, x: 50, y: 50 }, viewport)).toMatchObject({ x: 0, y: 0 });
    const zoomed = clampPan({ ...INITIAL_VIEW, scale: 2, x: 999, y: -999 }, viewport);
    expect(zoomed.x).toBe(200);
    expect(zoomed.y).toBe(-400);
  });
  it("zoomAt mantiene quieto el punto bajo el dedo", () => {
    const view = zoomAt(INITIAL_VIEW, 2, 100, 0, viewport);
    // el punto a 100 px del centro sigue en 100 px: x' = cx - (cx - x) * ratio = 100 - 100 * 2 = -100
    expect(view.scale).toBe(2);
    expect(view.x).toBe(-100);
  });
  it("doubleTap amplía y, si ya estaba ampliada, vuelve a ajustar", () => {
    const zoomed = doubleTap(INITIAL_VIEW, 0, 0, viewport);
    expect(zoomed.scale).toBeGreaterThan(1);
    expect(doubleTap(zoomed, 0, 0, viewport)).toMatchObject({ scale: 1, x: 0, y: 0 });
  });
  it("distance y nextRotation", () => {
    expect(distance({ x: 0, y: 0 }, { x: 3, y: 4 })).toBe(5);
    expect(nextRotation(0)).toBe(90);
    expect(nextRotation(270)).toBe(0);
  });
});
