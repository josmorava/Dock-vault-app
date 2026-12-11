import { describe, expect, it } from "vitest";
import { hasFiles } from "./dragFiles";

describe("hasFiles", () => {
  it("detecta archivos", () => {
    expect(hasFiles({ types: ["text/plain", "Files"] })).toBe(true);
  });
  it("texto, enlaces o nada no cuentan", () => {
    expect(hasFiles({ types: ["text/uri-list"] })).toBe(false);
    expect(hasFiles({ types: [] })).toBe(false);
    expect(hasFiles(null)).toBe(false);
  });
});
