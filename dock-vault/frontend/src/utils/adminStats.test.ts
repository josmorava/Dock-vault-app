import { describe, expect, it } from "vitest";
import { barHeight, percentUsed } from "./adminStats";

describe("percentUsed", () => {
  it("calcula el porcentaje y lo limita a 100", () => {
    expect(percentUsed(5, 10)).toBe(50);
    expect(percentUsed(20, 10)).toBe(100);
    expect(percentUsed(0, 10)).toBe(0);
  });
  it("sin total no hay porcentaje", () => {
    expect(percentUsed(5, 0)).toBe(0);
  });
});

describe("barHeight", () => {
  it("una barra con valor es proporcional y visible", () => {
    expect(barHeight(10, 10)).toBe(100);
    expect(barHeight(1, 100)).toBe(8);
  });
  it("sin valor deja una raya mínima", () => {
    expect(barHeight(0, 10)).toBe(2);
    expect(barHeight(3, 0)).toBe(2);
  });
});
