import { describe, expect, it } from "vitest";
import { isPageVisit } from "./navigation";

describe("isPageVisit", () => {
  it("un enlace normal cambia de pantalla", () => {
    expect(isPageVisit({ method: "get", only: [], except: [], preserveState: false })).toBe(true);
  });
  it("los envíos no", () => {
    expect(isPageVisit({ method: "post" })).toBe(false);
    expect(isPageVisit({ method: "delete" })).toBe(false);
  });
  it("los filtros y recargas parciales no", () => {
    expect(isPageVisit({ method: "get", only: ["documents"] })).toBe(false);
    expect(isPageVisit({ method: "get", except: ["x"] })).toBe(false);
    expect(isPageVisit({ method: "get", preserveState: true })).toBe(false);
  });
  it("las peticiones en segundo plano no", () => {
    expect(isPageVisit({ method: "get", async: true })).toBe(false);
    expect(isPageVisit({ method: "get", prefetch: true })).toBe(false);
  });
});
