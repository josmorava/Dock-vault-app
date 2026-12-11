import { describe, expect, it } from "vitest";
import { checkFile, clampPercent, faceAngle, extensionOf, nameFromFile, isPhoto, photoLimits, nextFlipAngle, showsBack } from "./upload";

const limits = { max_mb: 25, extensions: [".pdf", ".jpg", ".docx"] };

describe("checkFile", () => {
  it("acepta un archivo permitido y pequeño", () => {
    expect(checkFile({ name: "Pasaporte.PDF", size: 1000 }, limits)).toBeNull();
  });
  it("rechaza extensiones no permitidas o ausentes", () => {
    expect(checkFile({ name: "virus.exe", size: 10 }, limits)).toEqual({ code: "bad_extension", ext: ".exe" });
    expect(checkFile({ name: "sin_extension", size: 10 }, limits)).toEqual({ code: "bad_extension", ext: "(none)" });
  });
  it("rechaza lo que pasa del límite", () => {
    const size = 25 * 1024 * 1024 + 1;
    expect(checkFile({ name: "a.pdf", size }, limits)).toEqual({ code: "too_large", size });
    expect(checkFile({ name: "a.pdf", size: 25 * 1024 * 1024 }, limits)).toBeNull();
  });
});

describe("extensionOf / nameFromFile", () => {
  it("lee la extensión en minúsculas", () => {
    expect(extensionOf("Foto.JPG")).toBe(".jpg");
    expect(extensionOf(".bashrc")).toBe("");
  });
  it("sugiere un nombre legible", () => {
    expect(nameFromFile("cedula_juan_perez.pdf")).toBe("cedula juan perez");
    expect(nameFromFile("Contrato final.v2.docx")).toBe("Contrato final.v2");
    expect(nameFromFile("sin_extension")).toBe("sin extension");
  });
});

describe("reverso", () => {
  it("solo las fotos", () => {
    expect(isPhoto("a.JPG")).toBe(true);
    expect(isPhoto("a.heic")).toBe(true);
    expect(isPhoto("a.pdf")).toBe(false);
    expect(photoLimits({ max_mb: 25, extensions: [".docx", ".jpg", ".pdf", ".png"] })).toEqual({ max_mb: 25, extensions: [".jpg", ".png"] });
  });

  it("gira según el gesto", () => {
    expect(nextFlipAngle(0, null)).toBe(180);
    expect(nextFlipAngle(0, 5)).toBe(180); // toque con un leve movimiento
    expect(nextFlipAngle(0, 120)).toBe(180);
    expect(nextFlipAngle(0, -120)).toBe(-180);
    expect(showsBack(-180)).toBe(true);
    expect(showsBack(360)).toBe(false);
    expect(showsBack(540)).toBe(true);
  });
});

describe("faceAngle", () => {
  it("no gira si ya se ve esa cara y suma media vuelta si no", () => {
    expect(faceAngle(0, false)).toBe(0);
    expect(faceAngle(0, true)).toBe(180);
    expect(faceAngle(180, true)).toBe(180);
    expect(faceAngle(180, false)).toBe(360);
  });
});

describe("clampPercent", () => {
  it("redondea y limita entre 0 y 100", () => {
    expect(clampPercent(41.6)).toBe(42);
    expect(clampPercent(-5)).toBe(0);
    expect(clampPercent(140)).toBe(100);
    expect(clampPercent(Number.NaN)).toBe(0);
  });
});
