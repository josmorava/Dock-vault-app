import { describe, expect, it } from "vitest";
import { readTab, tabUrl } from "./settingsTab";

describe("readTab", () => {
  it("lee la pestaña de la URL", () => {
    expect(readTab("?tab=security")).toBe("security");
    expect(readTab("?x=1&tab=notifications")).toBe("notifications");
    expect(readTab("?tab=activity")).toBe("activity");
  });
  it("sin pestaña o con una desconocida, Perfil", () => {
    expect(readTab("")).toBe("profile");
    expect(readTab("?tab=hack")).toBe("profile");
  });
});

describe("tabUrl", () => {
  it("escribe la pestaña y quita la de entrada", () => {
    expect(tabUrl("http://localhost:8010/settings", "organization")).toBe("/settings?tab=organization");
    expect(tabUrl("http://localhost:8010/settings?tab=security", "profile")).toBe("/settings");
  });
});
