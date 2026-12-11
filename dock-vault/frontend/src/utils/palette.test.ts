import { describe, expect, it } from "vitest";
import { type Command, filterCommands, fold, moveIndex } from "./palette";

const commands: Command[] = [
  { id: "home", label: "Inicio", href: "/home/" },
  { id: "docs", label: "Documentos", keywords: "archivos", href: "/documents/" },
  { id: "trash", label: "Papelera", href: "/trash/" },
  { id: "notes", label: "Notas", href: "/notes/" },
];

describe("fold", () => {
  it("quita tildes y mayúsculas", () => {
    expect(fold("  PÁPELERA ")).toBe("papelera");
  });
});

describe("filterCommands", () => {
  it("sin texto devuelve todo", () => {
    expect(filterCommands(commands, "  ")).toHaveLength(4);
  });
  it("filtra por etiqueta, sin tildes", () => {
    expect(filterCommands(commands, "papel").map((c) => c.id)).toEqual(["trash"]);
    expect(filterCommands(commands, "DOCUMENTÓS").map((c) => c.id)).toEqual(["docs"]);
  });
  it("también por palabras clave y exige todas las palabras", () => {
    expect(filterCommands(commands, "archivos").map((c) => c.id)).toEqual(["docs"]);
    expect(filterCommands(commands, "doc archivos")).toHaveLength(1);
    expect(filterCommands(commands, "doc zzz")).toEqual([]);
  });
  it("las que empiezan por lo escrito van primero", () => {
    const list: Command[] = [{ id: "a", label: "Ver notas", href: "/a" }, { id: "b", label: "Notas", href: "/b" }];
    expect(filterCommands(list, "nota").map((c) => c.id)).toEqual(["b", "a"]);
  });
});

describe("moveIndex", () => {
  it("da la vuelta en los extremos", () => {
    expect(moveIndex(0, -1, 3)).toBe(2);
    expect(moveIndex(2, 1, 3)).toBe(0);
    expect(moveIndex(1, 1, 3)).toBe(2);
  });
  it("una lista vacía se queda en 0", () => {
    expect(moveIndex(0, 1, 0)).toBe(0);
  });
});
