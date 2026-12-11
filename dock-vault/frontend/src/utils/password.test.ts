import { describe, expect, it } from "vitest";
import { fieldType, passwordChecks, passwordIsStrong } from "./password";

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

describe("passwordChecks", () => {
  const ok = (value: string) => passwordChecks(value).filter((check) => check.ok).map((check) => check.id);
  it("una contraseña vacía no cumple nada", () => {
    expect(ok("")).toEqual([]);
  });
  it("marca cada requisito por separado", () => {
    expect(ok("abc")).toEqual(["lower"]);
    expect(ok("ABC")).toEqual(["upper"]);
    expect(ok("123")).toEqual(["digit"]);
    expect(ok("#!?")).toEqual(["special"]);
    expect(ok("abcdefgh")).toEqual(["length", "lower"]);
  });
  it("una contraseña completa cumple los cinco", () => {
    expect(passwordIsStrong("Blue#Vault47")).toBe(true);
    expect(ok("Blue#Vault47")).toHaveLength(5);
  });
  it("faltando uno solo no es fuerte", () => {
    for (const weak of ["Blue#Vault", "blue#vault47", "BLUE#VAULT47", "BlueVault47x", "Bl#47"]) expect(passwordIsStrong(weak)).toBe(false);
  });
  it("el guion bajo y las letras con acento se tratan bien", () => {
    expect(ok("_")).toEqual(["special"]);
    expect(ok("ñ")).toEqual(["lower"]);
    expect(ok("Ñ")).toEqual(["upper"]);
  });
});
