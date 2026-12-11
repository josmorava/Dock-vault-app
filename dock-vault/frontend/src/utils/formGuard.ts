/** Aviso al enviar un formulario con campos obligatorios vacíos (o con valores que no pasan sus reglas).
 *
 *  Un único oyente global en la fase de captura revisa el formulario antes de que lo reciba su propio manejador:
 *  cada campo (`AppInput`) escucha el evento `dv-validate`, muestra su aviso, tiembla y marca `detail.invalid`. Si algún
 *  campo falla, el envío se cancela y el foco va al primero. Así todos los formularios se comportan igual sin tocar
 *  cada uno; los que no tienen campos obligatorios no notan nada. */
export const VALIDATE_EVENT = "dv-validate";

export interface ValidateDetail {
  invalid: boolean;
}

/** Pide a cada campo del formulario que se valide; devuelve el primero que falló, o `null` si todo está bien. */
export function validateForm(form: HTMLFormElement): HTMLElement | null {
  let first: HTMLElement | null = null;
  for (const field of Array.from(form.elements)) {
    const detail: ValidateDetail = { invalid: false };
    field.dispatchEvent(new CustomEvent<ValidateDetail>(VALIDATE_EVENT, { detail }));
    if (detail.invalid && !first) first = field as HTMLElement;
  }
  return first;
}

export function installFormGuard(target: Document = document): () => void {
  const onSubmit = (event: Event) => {
    if (!(event.target instanceof HTMLFormElement)) return;
    const first = validateForm(event.target);
    if (!first) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    first.focus();
  };
  target.addEventListener("submit", onSubmit, true);
  return () => target.removeEventListener("submit", onSubmit, true);
}
