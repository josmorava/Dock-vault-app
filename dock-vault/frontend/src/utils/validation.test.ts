import { describe, expect, it } from "vitest";
import { email, firstError, minLength, required, sameAs, strongPassword } from "./validation";

describe("validation", () => {
  it("required marca vacío y solo espacios", () => {
    expect(required()("")).not.toBeNull();
    expect(required()("   ")).not.toBeNull();
    expect(required()("a")).toBeNull();
  });
  it("email acepta direcciones válidas y deja pasar el vacío", () => {
    expect(email()("")).toBeNull();
    expect(email()("a@b.co")).toBeNull();
    expect(email()("a@b")).not.toBeNull();
    expect(email()("sin arroba")).not.toBeNull();
  });
  it("minLength ignora el vacío y exige el mínimo", () => {
    expect(minLength(8)("")).toBeNull();
    expect(minLength(8)("1234567")).toContain("8");
    expect(minLength(8)("12345678")).toBeNull();
  });
  it("sameAs compara con el otro campo", () => {
    expect(sameAs(() => "abc")("abd")).not.toBeNull();
    expect(sameAs(() => "abc")("abc")).toBeNull();
    expect(sameAs(() => "abc")("")).toBeNull();
  });
  it("firstError devuelve la primera regla que falla", () => {
    expect(firstError("", [required(), email()])).toBe(required()(""));
    expect(firstError("a@b.co", [required(), email()])).toBeNull();
  });
});

describe("strongPassword", () => {
  it("acepta vacío (lo marca `required`) y una contraseña completa", () => {
    expect(strongPassword()("")).toBeNull();
    expect(strongPassword()("Blue#Vault47")).toBeNull();
  });
  it("rechaza si falta algún requisito", () => {
    expect(strongPassword()("bluevault")).not.toBeNull();
  });
});
