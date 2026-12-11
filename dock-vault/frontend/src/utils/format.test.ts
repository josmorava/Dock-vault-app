import { describe, expect, it } from "vitest";
import { daysUntil, formatBytes, formatDateTime, formatDay } from "./format";

describe("formatBytes", () => {
  it("usa B, KB, MB y GB", () => {
    expect(formatBytes(512, "en-us")).toBe("512 B");
    expect(formatBytes(2048, "en-us")).toBe("2 KB");
    expect(formatBytes(2.4 * 1024 * 1024, "en-us")).toBe("2.4 MB");
    expect(formatBytes(3 * 1024 ** 3, "en-us")).toBe("3 GB");
  });
  it("respeta el separador decimal del idioma", () => {
    expect(formatBytes(2.4 * 1024 * 1024, "es")).toBe("2,4 MB");
  });
});

describe("daysUntil", () => {
  const today = new Date(2026, 10, 24, 15, 30); // 24 nov 2026, por la tarde
  it("cuenta días completos", () => {
    expect(daysUntil("2026-11-24", today)).toBe(0);
    expect(daysUntil("2026-11-25", today)).toBe(1);
    expect(daysUntil("2026-12-24", today)).toBe(30);
  });
  it("es negativo si ya venció", () => {
    expect(daysUntil("2026-11-14", today)).toBe(-10);
  });
});

describe("formatDay", () => {
  it("no cambia de día por la zona horaria", () => {
    expect(formatDay("2026-11-24", "en-us")).toContain("24");
  });
});

describe("formatDateTime", () => {
  it("incluye fecha y hora", () => {
    const text = formatDateTime(new Date(2026, 10, 24, 15, 30).toISOString(), "en-us");
    expect(text).toContain("2026");
    expect(text).toMatch(/3:30/);
  });
});
