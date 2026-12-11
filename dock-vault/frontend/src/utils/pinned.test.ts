import { describe, expect, it } from "vitest";
import type { PinnedShortcut } from "../types";
import { shortcutActive, shortcutHref } from "./pinned";

const category: PinnedShortcut = { kind: "category", id: "c1", name: "Salud", color: "#ccc" };
const tag: PinnedShortcut = { kind: "tag", id: "t1", name: "viaje", color: "" };

describe("shortcutHref", () => {
  it("lleva a la lista filtrada", () => {
    expect(shortcutHref(category)).toBe("/documents/?category=c1");
    expect(shortcutHref(tag)).toBe("/documents/?tag=t1");
  });
});

describe("shortcutActive", () => {
  it("está activo con ese único filtro", () => {
    expect(shortcutActive(category, "/documents/?category=c1")).toBe(true);
    expect(shortcutActive(tag, "/documents/?tag=t1&sort=name")).toBe(true);
  });
  it("no lo está con otro filtro, otra búsqueda o en otra página", () => {
    expect(shortcutActive(category, "/documents/?category=c2")).toBe(false);
    expect(shortcutActive(category, "/documents/?category=c1&tag=t1")).toBe(false);
    expect(shortcutActive(category, "/documents/")).toBe(false);
    expect(shortcutActive(category, "/notes/?category=c1")).toBe(false);
  });
});
