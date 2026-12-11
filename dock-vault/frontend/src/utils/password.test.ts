import { describe, expect, it } from "vitest";
import { fieldType } from "./password";

describe("fieldType", () => {
  it("una contraseña oculta es de tipo password", () => {
    expect(fieldType("password", true, false)).toBe("password");
  });
  it("al mostrarla pasa a texto", () => {
    expect(fieldType("password", true, true)).toBe("text");
  });
  it("sin la opción revelable nunca se muestra", () => {
    expect(fieldType("password", false, true)).toBe("password");
    expect(fieldType("password", undefined, true)).toBe("password");
  });
  it("otros tipos no cambian", () => {
    expect(fieldType("email", true, true)).toBe("email");
    expect(fieldType("number", true, true)).toBe("number");
  });
  it("sin tipo es texto", () => {
    expect(fieldType(undefined, true, true)).toBe("text");
  });
});
