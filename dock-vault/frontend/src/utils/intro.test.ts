import { describe, expect, it } from "vitest";
import { dismissIntro, isIntroDismissed } from "./intro";

describe("intro", () => {
  it("empieza visible y al cerrarla se recuerda", () => {
    let value: string | null = null;
    const store = { getItem: () => value, setItem: (_k: string, v: string) => void (value = v) };
    expect(isIntroDismissed(store)).toBe(false);
    dismissIntro(store);
    expect(isIntroDismissed(store)).toBe(true);
  });
  it("si el almacenamiento falla, no rompe", () => {
    expect(isIntroDismissed({ getItem: () => { throw new Error("no"); } })).toBe(false);
    expect(() => dismissIntro({ setItem: () => { throw new Error("no"); } })).not.toThrow();
    expect(isIntroDismissed(undefined)).toBe(false);
  });
});
