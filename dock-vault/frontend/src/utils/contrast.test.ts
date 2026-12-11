import { describe, expect, it } from "vitest";
import { contrastRatio, readTokens } from "./contrast";

// El CSS se lee del disco (vitest vacía los .css importados); el especificador va en una variable para que tsc no pida los tipos de Node
const nodeFs = "node:fs";
const { readFileSync } = (await import(/* @vite-ignore */ nodeFs)) as { readFileSync: (path: string, encoding: string) => string };
const cwd = (globalThis as unknown as { process: { cwd: () => string } }).process.cwd();
const css = readFileSync(`${cwd}/src/main.css`, "utf-8");
const themes = { claro: readTokens(css, ":root"), oscuro: readTokens(css, ".dark") };

// Texto: mínimo 4,5:1. Bordes de controles (campos, casillas): mínimo 3:1.
const TEXT: [string, string][] = [
  ["ink", "canvas"], ["ink", "surface"], ["ink-2", "surface"], ["ink-2", "sunken"], ["ink-2", "canvas"],
  ["ink-3", "surface"], ["ink-3", "sunken"], ["ink-3", "canvas"], ["on-brand", "brand"], ["on-pop", "pop"],
  ["danger", "surface"], ["danger", "sunken"], ["pop", "surface"],
];
const CONTROL: [string, string][] = [["ctrl", "surface"], ["ctrl", "canvas"]];

describe("contraste de los temas", () => {
  for (const [name, tokens] of Object.entries(themes)) {
    it(`${name}: encuentra los tokens`, () => {
      expect(Object.keys(tokens).length).toBeGreaterThan(15);
    });
    it.each(TEXT)(`${name}: el texto %s sobre %s llega a 4,5:1`, (fg, bg) => {
      expect(contrastRatio(tokens[fg], tokens[bg])).toBeGreaterThanOrEqual(4.5);
    });
    it.each(CONTROL)(`${name}: el borde de control %s sobre %s llega a 3:1`, (fg, bg) => {
      expect(contrastRatio(tokens[fg], tokens[bg])).toBeGreaterThanOrEqual(3);
    });
  }
  it("calcula bien los extremos", () => {
    expect(contrastRatio([0, 0, 0], [255, 255, 255])).toBeCloseTo(21, 0);
    expect(contrastRatio([10, 10, 10], [10, 10, 10])).toBe(1);
  });
});
