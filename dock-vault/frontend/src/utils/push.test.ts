import { describe, expect, it } from "vitest";
import { keyToBytes, pushSupport } from "./push";

const desktop = { hasWorker: true, hasPush: true, userAgent: "Mozilla/5.0 (Macintosh) Chrome/140", standalone: false };
const iphone = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Safari/604.1";

describe("pushSupport", () => {
  it("funciona en un navegador con service worker y Push API", () => {
    expect(pushSupport(desktop)).toBe("ok");
  });
  it("sin Push API no es compatible", () => {
    expect(pushSupport({ ...desktop, hasPush: false })).toBe("unsupported");
    expect(pushSupport({ ...desktop, hasWorker: false })).toBe("unsupported");
  });
  it("en iPhone pide añadir la app a la pantalla de inicio", () => {
    expect(pushSupport({ hasWorker: true, hasPush: false, userAgent: iphone, standalone: false })).toBe("ios-install");
    expect(pushSupport({ hasWorker: true, hasPush: true, userAgent: iphone, standalone: true })).toBe("ok");
  });
});

describe("keyToBytes", () => {
  it("convierte base64url (sin relleno) a bytes", () => {
    expect(Array.from(keyToBytes("AQID"))).toEqual([1, 2, 3]);
    expect(Array.from(keyToBytes("-_8"))).toEqual([251, 255]);
  });
  it("una clave VAPID de 87 caracteres da 65 bytes (punto sin comprimir)", () => {
    const key = "B" + "A".repeat(86);
    expect(keyToBytes(key).length).toBe(65);
  });
});
