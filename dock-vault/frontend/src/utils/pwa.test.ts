import { describe, expect, it } from "vitest";
import { installState } from "./pwa";

const CHROME = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0 Safari/537.36";
const IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 Version/18.1 Mobile/15E148 Safari/604.1";
const IPAD_DESKTOP = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Version/18.1 Mobile/15E148 Safari/604.1";

describe("installState", () => {
  it("abierta como app: ya está instalada", () => {
    expect(installState({ userAgent: IPHONE, standalone: true, canPrompt: false })).toBe("installed");
  });
  it("con el aviso del navegador: botón Instalar", () => {
    expect(installState({ userAgent: CHROME, standalone: false, canPrompt: true })).toBe("prompt");
  });
  it("en iPhone y iPad (también el iPad que dice ser Mac): pasos de Compartir", () => {
    expect(installState({ userAgent: IPHONE, standalone: false, canPrompt: false })).toBe("ios");
    expect(installState({ userAgent: IPAD_DESKTOP, standalone: false, canPrompt: false })).toBe("ios");
  });
  it("sin aviso (Firefox, Safari de Mac): desde el menú del navegador", () => {
    expect(installState({ userAgent: CHROME, standalone: false, canPrompt: false })).toBe("manual");
  });
});
