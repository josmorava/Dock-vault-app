import { describe, expect, it } from "vitest";
import { isTypingTarget, shortcutFor } from "./shortcuts";

const key = (k: string, extra: Partial<{ metaKey: boolean; ctrlKey: boolean; altKey: boolean; target: EventTarget | null }> = {}) => ({
  key: k,
  metaKey: false,
  ctrlKey: false,
  altKey: false,
  target: null,
  ...extra,
});
const field = (tagName: string, isContentEditable = false) => ({ tagName, isContentEditable }) as unknown as EventTarget;

describe("isTypingTarget", () => {
  it("reconoce los campos de texto", () => {
    expect(isTypingTarget(field("INPUT"))).toBe(true);
    expect(isTypingTarget(field("TEXTAREA"))).toBe(true);
    expect(isTypingTarget(field("SELECT"))).toBe(true);
    expect(isTypingTarget(field("DIV", true))).toBe(true);
  });
  it("lo demás no", () => {
    expect(isTypingTarget(field("BUTTON"))).toBe(false);
    expect(isTypingTarget(null)).toBe(false);
  });
});

describe("shortcutFor", () => {
  it("⌘K y Ctrl+K abren la paleta, también dentro de un campo", () => {
    expect(shortcutFor(key("k", { metaKey: true }))).toBe("palette");
    expect(shortcutFor(key("K", { ctrlKey: true, target: field("INPUT") }))).toBe("palette");
  });
  it("las teclas sueltas funcionan fuera de los campos", () => {
    expect(shortcutFor(key("/"))).toBe("search");
    expect(shortcutFor(key("u"))).toBe("upload");
    expect(shortcutFor(key("n"))).toBe("new-note");
    expect(shortcutFor(key("?"))).toBe("help");
  });
  it("dentro de un campo no son atajos", () => {
    expect(shortcutFor(key("n", { target: field("TEXTAREA") }))).toBeNull();
    expect(shortcutFor(key("/", { target: field("INPUT") }))).toBeNull();
  });
  it("con Ctrl, ⌘ o Alt no se confunden con otros atajos del navegador", () => {
    expect(shortcutFor(key("u", { ctrlKey: true }))).toBeNull();
    expect(shortcutFor(key("n", { metaKey: true }))).toBeNull();
    expect(shortcutFor(key("/", { altKey: true }))).toBeNull();
  });
  it("otras teclas no hacen nada", () => {
    expect(shortcutFor(key("a"))).toBeNull();
  });
});
