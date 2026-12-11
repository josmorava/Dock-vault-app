/** Tipo del `<input>`: un campo de contraseña «revelable» pasa a ser de texto mientras el usuario lo muestra. */
export function fieldType(type: string | undefined, revealable: boolean | undefined, visible: boolean): string {
  const base = type || "text";
  return base === "password" && revealable && visible ? "text" : base;
}
