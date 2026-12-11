import { describe, expect, it } from "vitest";
import { allSelected, applyToggle, pruned, toggled, toggledAll } from "./selection";

describe("selection", () => {
  it("toggled añade y quita sin mutar el original", () => {
    const base = new Set(["a"]);
    const added = toggled(base, "b");
    expect([...added].sort()).toEqual(["a", "b"]);
    expect([...base]).toEqual(["a"]);
    expect([...toggled(added, "a")]).toEqual(["b"]);
  });
  it("pruned quita lo que ya no se ve", () => {
    expect([...pruned(new Set(["a", "b", "z"]), ["a", "b", "c"])].sort()).toEqual(["a", "b"]);
  });
  it("allSelected exige lista no vacía y todos elegidos", () => {
    expect(allSelected(new Set(["a", "b"]), ["a", "b"])).toBe(true);
    expect(allSelected(new Set(["a"]), ["a", "b"])).toBe(false);
    expect(allSelected(new Set(), [])).toBe(false);
  });
  it("toggledAll elige todos o vacía si ya estaban", () => {
    expect([...toggledAll(new Set(["a"]), ["a", "b"])].sort()).toEqual(["a", "b"]);
    expect(toggledAll(new Set(["a", "b"]), ["a", "b"]).size).toBe(0);
  });
  it("applyToggle sin Mayús alterna uno y fija el ancla", () => {
    const result = applyToggle(new Set(), ["a", "b", "c"], null, "b", false);
    expect([...result.selected]).toEqual(["b"]);
    expect(result.anchor).toBe("b");
  });
  it("applyToggle con Mayús marca el rango entre el ancla y el clic, en cualquier sentido", () => {
    const visible = ["a", "b", "c", "d", "e"];
    expect([...applyToggle(new Set(["b"]), visible, "b", "d", true).selected].sort()).toEqual(["b", "c", "d"]);
    expect([...applyToggle(new Set(["d"]), visible, "d", "b", true).selected].sort()).toEqual(["b", "c", "d"]);
  });
  it("applyToggle con Mayús pero sin ancla válida actúa como un clic normal", () => {
    expect([...applyToggle(new Set(), ["a", "b"], "z", "b", true).selected]).toEqual(["b"]);
    expect([...applyToggle(new Set(), ["a", "b"], null, "a", true).selected]).toEqual(["a"]);
  });
});
