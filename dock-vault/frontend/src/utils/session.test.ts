import { describe, expect, it } from "vitest";
import { lostSession } from "./session";

describe("lostSession", () => {
  it("reconoce el login (con o sin parámetros ni barra final)", () => {
    expect(lostSession("/login")).toBe(true);
    expect(lostSession("/login/")).toBe(true);
    expect(lostSession("/login?next=/documents/")).toBe(true);
  });
  it("no confunde otras páginas", () => {
    expect(lostSession("/documents/")).toBe(false);
    expect(lostSession("/documents/abc/?q=login")).toBe(false);
    expect(lostSession("/settings")).toBe(false);
    expect(lostSession("/loginx")).toBe(false);
  });
});
