import { afterEach, describe, expect, it, vi } from "vitest";
import { devLog, timedLog } from "./devlog";

afterEach(() => vi.restoreAllMocks());

describe("devLog", () => {
  it("escribe el formato del servidor y omite campos vacíos", () => {
    const info = vi.spyOn(console, "info").mockImplementation(() => {});
    devLog("info", "upload", "ok", { archivo: "a.pdf", ms: 12, nota: "", nada: null });
    expect(info).toHaveBeenCalledWith("[DocVault] upload :: ok :: archivo=a.pdf ms=12");
  });
  it("usa el nivel pedido", () => {
    const error = vi.spyOn(console, "error").mockImplementation(() => {});
    devLog("error", "upload", "rechazado", { causa: "too_large" });
    expect(error).toHaveBeenCalledWith("[DocVault] upload :: rechazado :: causa=too_large");
  });
  it("sin campos no deja «::» colgando", () => {
    const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
    devLog("warn", "upload", "aviso");
    expect(warn).toHaveBeenCalledWith("[DocVault] upload :: aviso");
  });
});

describe("timedLog", () => {
  it("añade los milisegundos y mantiene los campos fijos", () => {
    const info = vi.spyOn(console, "info").mockImplementation(() => {});
    const error = vi.spyOn(console, "error").mockImplementation(() => {});
    const log = timedLog("replace", { doc: "abc" });
    log.ok("archivo reemplazado", { size: "2 KB" });
    log.error("rechazado", { causa: "same_file" });
    expect(info.mock.calls[0][0]).toMatch(/^\[DocVault\] replace :: archivo reemplazado :: doc=abc size=2 KB ms=\d+$/);
    expect(error.mock.calls[0][0]).toMatch(/^\[DocVault\] replace :: rechazado :: doc=abc causa=same_file ms=\d+$/);
  });
});
