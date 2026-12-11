import { describe, expect, it } from "vitest";
import { previewKind, previewSrc, previewTargetId, stepIndex } from "./quickPreview";

describe("previewKind", () => {
  it("imágenes y PDF salen del archivo", () => {
    expect(previewKind({ file_type: "image/jpeg", has_thumbnail: true })).toBe("image");
    expect(previewKind({ file_type: "image/png", has_thumbnail: false })).toBe("image");
    expect(previewKind({ file_type: "application/pdf", has_thumbnail: true })).toBe("pdf");
  });
  it("lo demás usa la miniatura si existe", () => {
    expect(previewKind({ file_type: "image/heic", has_thumbnail: true })).toBe("thumbnail");
    expect(previewKind({ file_type: "application/msword", has_thumbnail: false })).toBe("none");
  });
});

describe("previewSrc", () => {
  it("arma cada dirección", () => {
    expect(previewSrc("a1", "image")).toBe("/documents/a1/file");
    expect(previewSrc("a1", "thumbnail")).toBe("/documents/a1/thumbnail");
    expect(previewSrc("a1", "pdf")).toContain("/documents/a1/file#");
  });
});

describe("stepIndex", () => {
  it("avanza y retrocede sin salirse de la lista", () => {
    expect(stepIndex(1, 1, 3)).toBe(2);
    expect(stepIndex(2, 1, 3)).toBe(2);
    expect(stepIndex(0, -1, 3)).toBe(0);
  });
  it("una lista vacía no tiene a dónde ir", () => {
    expect(stepIndex(0, 1, 0)).toBe(-1);
  });
});

describe("previewTargetId", () => {
  const card = (id: string) => {
    const article = document.createElement("article");
    article.dataset.docId = id;
    const link = document.createElement("a");
    const button = document.createElement("button");
    article.append(link, button);
    return { article, link, button };
  };
  const key = (target: EventTarget | null, extra: Partial<{ key: string; ctrlKey: boolean; shiftKey: boolean }> = {}) => ({
    key: " ",
    metaKey: false,
    ctrlKey: false,
    altKey: false,
    shiftKey: false,
    target,
    ...extra,
  });

  it("Espacio sobre el enlace del título abre esa tarjeta", () => {
    const { link } = card("d1");
    expect(previewTargetId(key(link))).toBe("d1");
  });
  it("sobre un botón de la tarjeta no: Espacio lo pulsa", () => {
    const { button } = card("d1");
    expect(previewTargetId(key(button))).toBeNull();
  });
  it("con modificadores o con otra tecla no", () => {
    const { link } = card("d1");
    expect(previewTargetId(key(link, { ctrlKey: true }))).toBeNull();
    expect(previewTargetId(key(link, { shiftKey: true }))).toBeNull();
    expect(previewTargetId(key(link, { key: "Enter" }))).toBeNull();
  });
  it("fuera de una tarjeta no hay nada que abrir", () => {
    expect(previewTargetId(key(document.createElement("a")))).toBeNull();
    expect(previewTargetId(key(null))).toBeNull();
  });
});
