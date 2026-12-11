import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { createDismissTimer, TOAST_MS } from "./dismissTimer";

describe("createDismissTimer", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  const timer = (done: () => void) => createDismissTimer(TOAST_MS, done, () => Date.now());

  it("avisa a los 7 segundos", () => {
    const done = vi.fn();
    timer(done).start();
    vi.advanceTimersByTime(TOAST_MS - 1);
    expect(done).not.toHaveBeenCalled();
    vi.advanceTimersByTime(1);
    expect(done).toHaveBeenCalledTimes(1);
  });

  it("al pausar se detiene y al reanudar sigue con el tiempo que quedaba", () => {
    const done = vi.fn();
    const t = timer(done);
    t.start();
    vi.advanceTimersByTime(3000);
    t.pause();
    expect(t.remaining).toBe(4000);
    vi.advanceTimersByTime(60_000); // da igual cuánto tiempo esté pausada
    expect(done).not.toHaveBeenCalled();
    t.resume();
    vi.advanceTimersByTime(3999);
    expect(done).not.toHaveBeenCalled();
    vi.advanceTimersByTime(1);
    expect(done).toHaveBeenCalledTimes(1);
  });

  it("pausar o reanudar dos veces seguidas no cambia nada", () => {
    const done = vi.fn();
    const t = timer(done);
    t.start();
    vi.advanceTimersByTime(1000);
    t.pause();
    t.pause();
    t.resume();
    t.resume();
    vi.advanceTimersByTime(6000);
    expect(done).toHaveBeenCalledTimes(1);
  });

  it("cancelar evita el aviso y empezar de nuevo reinicia los 7 segundos", () => {
    const done = vi.fn();
    const t = timer(done);
    t.start();
    vi.advanceTimersByTime(5000);
    t.start();
    vi.advanceTimersByTime(6999);
    expect(done).not.toHaveBeenCalled();
    t.cancel();
    vi.advanceTimersByTime(10_000);
    expect(done).not.toHaveBeenCalled();
  });

  it("después de terminar, reanudar no vuelve a avisar", () => {
    const done = vi.fn();
    const t = timer(done);
    t.start();
    vi.advanceTimersByTime(TOAST_MS);
    t.resume();
    vi.advanceTimersByTime(TOAST_MS);
    expect(done).toHaveBeenCalledTimes(1);
  });
});
