import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import { adoptServerTheme, initTheme, resetThemeChoice, setThemeMode, useTheme } from "./useTheme";

// El navegador simulado: `systemIsDark` es su preferencia y `notify` dispara el aviso de que cambió
let systemIsDark = false;
let notify: ((event: { matches: boolean }) => void) | undefined;

const isDarkNow = () => document.documentElement.classList.contains("dark");

beforeAll(() => {
  vi.stubGlobal("matchMedia", (query: string) => ({
    media: query,
    get matches() {
      return systemIsDark;
    },
    addEventListener: (_type: string, listener: (event: { matches: boolean }) => void) => {
      notify = listener;
    },
  }));
});

beforeEach(() => {
  systemIsDark = false;
  resetThemeChoice();
  initTheme();
});

describe("tema por defecto: el del navegador", () => {
  it("con el navegador en claro, la página arranca clara", () => {
    expect(isDarkNow()).toBe(false);
    expect(useTheme().mode.value).toBe("light");
  });

  it("con el navegador en oscuro, la página arranca oscura", () => {
    systemIsDark = true;
    initTheme();
    expect(isDarkNow()).toBe(true);
    expect(useTheme().mode.value).toBe("dark");
  });

  it("sin elección sigue los cambios del navegador", () => {
    notify?.({ matches: true });
    expect(isDarkNow()).toBe(true);
    notify?.({ matches: false });
    expect(isDarkNow()).toBe(false);
  });
});

describe("elección de la persona", () => {
  it("se guarda y manda sobre el navegador", () => {
    systemIsDark = true;
    initTheme();
    setThemeMode("light");
    expect(isDarkNow()).toBe(false);
    expect(localStorage.getItem("docvault-theme")).toBe("light");
    notify?.({ matches: true }); // el navegador cambia, pero ya eligió
    expect(isDarkNow()).toBe(false);
  });

  it("el modo oscuro añade la clase dark y se guarda", () => {
    setThemeMode("dark");
    expect(isDarkNow()).toBe(true);
    expect(localStorage.getItem("docvault-theme")).toBe("dark");
  });

  it("el botón solo alterna entre claro y oscuro (no hay tercer estado)", () => {
    const { mode, toggle } = useTheme();
    const seen: string[] = [mode.value];
    for (let i = 0; i < 5; i++) {
      toggle();
      seen.push(mode.value);
    }
    expect(seen).toEqual(["light", "dark", "light", "dark", "light", "dark"]);
  });

  it("el primer clic parte de lo que se ve (navegador oscuro → claro)", () => {
    systemIsDark = true;
    initTheme();
    const { mode, toggle } = useTheme();
    expect(mode.value).toBe("dark");
    toggle();
    expect(mode.value).toBe("light");
    expect(isDarkNow()).toBe(false);
  });

  it("olvidar la elección vuelve a seguir al navegador", () => {
    systemIsDark = true;
    setThemeMode("light");
    expect(isDarkNow()).toBe(false);
    resetThemeChoice();
    expect(isDarkNow()).toBe(true);
    expect(localStorage.getItem("docvault-theme")).toBeNull();
  });
});

describe("tema del perfil", () => {
  it("se adopta solo si este navegador aún no eligió uno", () => {
    adoptServerTheme("dark");
    expect(isDarkNow()).toBe(true);
    setThemeMode("light");
    adoptServerTheme("dark");
    expect(isDarkNow()).toBe(false);
  });

  it("«system» en el perfil (o un valor raro) significa «sin elegir»: sigue al navegador", () => {
    systemIsDark = true;
    initTheme();
    adoptServerTheme("system");
    adoptServerTheme("rosa");
    adoptServerTheme(undefined);
    expect(isDarkNow()).toBe(true);
  });

  it("un «system» antiguo guardado en el navegador no cuenta como elección", () => {
    localStorage.setItem("docvault-theme", "system");
    adoptServerTheme("dark");
    expect(isDarkNow()).toBe(true);
  });
});
