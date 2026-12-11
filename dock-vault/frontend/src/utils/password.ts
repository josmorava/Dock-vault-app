import { _ } from "../gettext";

/** Tipo del `<input>`: un campo de contraseña «revelable» pasa a ser de texto mientras el usuario lo muestra. */
export function fieldType(type: string | undefined, revealable: boolean | undefined, visible: boolean): string {
  const base = type || "text";
  return base === "password" && revealable && visible ? "text" : base;
}

export interface PasswordCheck {
  id: "length" | "digit" | "upper" | "lower" | "special";
  label: string;
  ok: boolean;
}

/** Requisitos de una contraseña nueva, con el estado de cada uno. Son los mismos que valida el servidor. */
export function passwordChecks(value: string): PasswordCheck[] {
  return [
    { id: "length", label: _("At least 8 characters"), ok: value.length >= 8 },
    { id: "digit", label: _("A number"), ok: /\p{Nd}/u.test(value) },
    { id: "upper", label: _("An uppercase letter"), ok: /\p{Lu}/u.test(value) },
    { id: "lower", label: _("A lowercase letter"), ok: /\p{Ll}/u.test(value) },
    { id: "special", label: _("A special character"), ok: /[^\p{L}\p{N}\s]|_/u.test(value) },
  ];
}

export const passwordIsStrong = (value: string): boolean => passwordChecks(value).every((check) => check.ok);
