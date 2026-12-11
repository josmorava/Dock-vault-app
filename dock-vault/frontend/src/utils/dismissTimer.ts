// Cuenta atrás de una notificación: se puede pausar (ratón encima, foco en el botón) y reanudar sin perder
// el tiempo que ya había pasado. Es lógica pura (sin Vue) para poder probarla con temporizadores falsos.

export const TOAST_MS = 7000;

export interface DismissTimer {
  start(): void;
  pause(): void;
  resume(): void;
  cancel(): void;
  readonly remaining: number;
}

export function createDismissTimer(duration: number, onDone: () => void, now: () => number = Date.now): DismissTimer {
  let remaining = duration;
  let startedAt = 0;
  let handle: ReturnType<typeof setTimeout> | undefined;

  function run() {
    startedAt = now();
    handle = setTimeout(() => {
      handle = undefined;
      remaining = 0;
      onDone();
    }, remaining);
  }

  return {
    start() {
      this.cancel();
      remaining = duration;
      run();
    },
    pause() {
      if (handle === undefined) return;
      clearTimeout(handle);
      handle = undefined;
      remaining = Math.max(0, remaining - (now() - startedAt));
    },
    resume() {
      if (handle !== undefined || remaining <= 0) return;
      run();
    },
    cancel() {
      if (handle !== undefined) clearTimeout(handle);
      handle = undefined;
    },
    get remaining() {
      return remaining;
    },
  };
}
