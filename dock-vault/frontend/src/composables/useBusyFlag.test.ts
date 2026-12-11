import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { useBusyFlag } from "./useBusyFlag";

describe("useBusyFlag", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("no se enciende si la respuesta llega antes del retraso", () => {
    const { busy, start, stop } = useBusyFlag(150);
    start();
    vi.advanceTimersByTime(100);
    stop();
    vi.advanceTimersByTime(500);
    expect(busy.value).toBe(false);
  });
  it("se enciende pasado el retraso y se apaga al terminar", () => {
    const { busy, start, stop } = useBusyFlag(150);
    start();
    vi.advanceTimersByTime(160);
    expect(busy.value).toBe(true);
    stop();
    expect(busy.value).toBe(false);
  });
});
