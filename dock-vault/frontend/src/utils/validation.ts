/** Validación en línea de campos: reglas pequeñas que devuelven el mensaje o `null`. El servidor sigue
 *  validando todo; esto solo avisa antes de enviar. Los campos vacíos solo los marca `required`. */
import { _, interpolate } from "../gettext";
import { passwordIsStrong } from "./password";

export type Rule = (value: string) => string | null;

export const required = (): Rule => (value) => (value.trim() ? null : _("This field is required."));

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
export const email = (): Rule => (value) => (!value.trim() || EMAIL.test(value.trim()) ? null : _("Enter a valid email address."));

/** Contraseña nueva que cumple todos los requisitos (la lista de checks muestra cuál falta). */
export const strongPassword = (): Rule => (value) =>
  !value || passwordIsStrong(value) ? null : _("The password does not meet all the requirements.");

export const minLength =
  (min: number): Rule =>
  (value) =>
    !value || value.length >= min ? null : interpolate(_("Use at least %s characters."), [min]);

/** El valor debe ser igual al de otro campo (p. ej. confirmar la contraseña). */
export const sameAs =
  (other: () => string): Rule =>
  (value) =>
    !value || value === other() ? null : _("The two values do not match.");

export function firstError(value: string, rules: readonly Rule[]): string | null {
  for (const rule of rules) {
    const message = rule(value);
    if (message) return message;
  }
  return null;
}
