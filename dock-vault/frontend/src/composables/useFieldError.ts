import { usePage } from "@inertiajs/vue3";
import { computed, ref, watch } from "vue";

/**
 * Error de un campo que desaparece en cuanto la persona lo corrige (spec 03 R1).
 *
 * El error se oculta con la primera edición del usuario (no con un `reset()` del código) y vuelve a mostrarse
 * con la siguiente respuesta del servidor: cada respuesta trae un objeto `errors` nuevo, aunque el texto del
 * error sea el mismo. Así vale igual para `form.errors` que para `page.props.errors`.
 */
export function useFieldError(error: () => string | undefined) {
  const page = usePage();
  const edited = ref(false);
  watch([error, () => page.props.errors], () => (edited.value = false));
  return {
    shownError: computed(() => (edited.value ? undefined : error())),
    touched: () => (edited.value = true),
  };
}

/** Formulario de Inertia, solo lo que usa `clearErrorsOnEdit`. */
interface EditableForm {
  data(): object;
  errors: object;
  clearErrors: (...fields: never[]) => void;
}

const same = (a: unknown, b: unknown) =>
  a === b || (a instanceof Blob || b instanceof Blob ? false : JSON.stringify(a) === JSON.stringify(b));

/** Claves de error que corresponden a un campo: `title`, `upload.name`, `edit.tags.0`… */
export function errorKeysOf(errors: Record<string, string>, field: string): string[] {
  return Object.keys(errors).filter((key) => key.split(".").includes(field));
}

/**
 * Borra el error de cada campo que la persona edita (spec 03 R1), para que el aviso del formulario
 * («Corrige los errores indicados abajo») también se vaya cuando ya no queda ningún error a la vista.
 */
export function clearErrorsOnEdit(form: EditableForm) {
  const values = () => ({ ...form.data() }) as Record<string, unknown>;
  let before = values();
  watch(
    values,
    (now) => {
      const changed = Object.keys(now).filter((field) => !same(now[field], before[field]));
      before = now;
      const keys = changed.flatMap((field) => errorKeysOf(form.errors as Record<string, string>, field));
      if (keys.length) form.clearErrors(...(keys as never[]));
    },
    { deep: true },
  );
}
