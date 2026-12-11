import { beforeEach, describe, expect, it } from "vitest";
import { initAppearance, parseContrast, parseDensity, parseFont, parseMotion, useAppearance } from "./useAppearance";

describe("useAppearance", () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.className = "";
    delete document.documentElement.dataset.font;
    initAppearance();
  });

  it("los valores desconocidos caen al predeterminado", () => {
    expect(parseFont("enorme")).toBe("normal");
    expect(parseContrast(null)).toBe("normal");
    expect(parseMotion("quizá")).toBe("on");
    expect(parseDensity("enorme")).toBe("comfortable");
  });
  it("por defecto no cambia nada", () => {
    expect(document.documentElement.dataset.font).toBe("normal");
    expect(document.documentElement.classList.contains("hc")).toBe(false);
    expect(document.documentElement.classList.contains("no-motion")).toBe(false);
  });
  it("aplica y recuerda el tamaño de letra, el contraste y las animaciones", () => {
    const appearance = useAppearance();
    appearance.setFont("xlarge");
    appearance.setContrast("high");
    appearance.setMotion("off");
    const root = document.documentElement;
    expect(root.dataset.font).toBe("xlarge");
    expect(root.classList.contains("hc")).toBe(true);
    expect(root.classList.contains("no-motion")).toBe(true);
    // al «recargar», lo guardado se vuelve a aplicar
    root.className = "";
    delete root.dataset.font;
    initAppearance();
    expect(root.dataset.font).toBe("xlarge");
    expect(root.classList.contains("hc")).toBe(true);
  });

  it("la densidad se aplica y se recuerda", () => {
    useAppearance().setDensity("compact");
    expect(document.documentElement.dataset.density).toBe("compact");
    expect(localStorage.getItem("docvault-density")).toBe("compact");
    initAppearance();
    expect(document.documentElement.dataset.density).toBe("compact");
  });
});
