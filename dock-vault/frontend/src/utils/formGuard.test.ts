// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from "vitest";
import { installFormGuard, validateForm, VALIDATE_EVENT, type ValidateDetail } from "./formGuard";

/** Formulario con un campo que se declara inválido cuando está vacío, como hace `AppInput`. */
function makeForm(values: string[]) {
  const form = document.createElement("form");
  const inputs = values.map((value) => {
    const input = document.createElement("input");
    input.value = value;
    input.addEventListener(VALIDATE_EVENT, (event) => {
      if (!input.value) (event as CustomEvent<ValidateDetail>).detail.invalid = true;
    });
    form.appendChild(input);
    return input;
  });
  document.body.appendChild(form);
  return { form, inputs };
}

let uninstall: (() => void) | undefined;
afterEach(() => {
  uninstall?.();
  document.body.innerHTML = "";
});

describe("validateForm", () => {
  it("devuelve el primer campo que falla", () => {
    const { form, inputs } = makeForm(["a", "", ""]);
    expect(validateForm(form)).toBe(inputs[1]);
  });
  it("devuelve null si todo está bien", () => {
    expect(validateForm(makeForm(["a", "b"]).form)).toBeNull();
  });
});

describe("installFormGuard", () => {
  it("cancela el envío y enfoca el primer campo vacío", () => {
    uninstall = installFormGuard();
    const { form, inputs } = makeForm(["a", ""]);
    const onSubmit = vi.fn((event: Event) => event.preventDefault());
    form.addEventListener("submit", onSubmit);
    form.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
    expect(onSubmit).not.toHaveBeenCalled();
    expect(document.activeElement).toBe(inputs[1]);
  });
  it("deja pasar el envío si todos los campos están bien", () => {
    uninstall = installFormGuard();
    const { form } = makeForm(["a", "b"]);
    const onSubmit = vi.fn((event: Event) => event.preventDefault());
    form.addEventListener("submit", onSubmit);
    form.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
    expect(onSubmit).toHaveBeenCalledOnce();
  });
  it("tras desinstalarlo ya no interviene", () => {
    installFormGuard()();
    const { form } = makeForm([""]);
    const onSubmit = vi.fn((event: Event) => event.preventDefault());
    form.addEventListener("submit", onSubmit);
    form.dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
    expect(onSubmit).toHaveBeenCalledOnce();
  });
});

describe("todos los formularios de la app", () => {
  const sources = import.meta.glob<string>("../**/*.vue", { query: "?raw", import: "default", eager: true });
  it("llevan `novalidate` (el aviso con temblor sustituye al globo del navegador), salvo las búsquedas", () => {
    const missing = Object.entries(sources).flatMap(([file, source]) =>
      (source.match(/<form\b[^>]*>/g) ?? []).filter((tag) => !tag.includes("novalidate") && !tag.includes('role="search"')).map((tag) => `${file}: ${tag}`),
    );
    expect(Object.keys(sources).length).toBeGreaterThan(10);
    expect(missing).toEqual([]);
  });
});
