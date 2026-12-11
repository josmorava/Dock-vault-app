import { onBeforeUnmount, ref } from "vue";

/** Bandera «cargando» con retraso: si la respuesta llega rápido (menos de `delay` ms) nunca se enciende, así los
 *  esqueletos no parpadean en cada tecla de la búsqueda. */
export function useBusyFlag(delay = 150) {
  const busy = ref(false);
  let timer: ReturnType<typeof setTimeout> | undefined;

  function start() {
    clearTimeout(timer);
    timer = setTimeout(() => (busy.value = true), delay);
  }
  function stop() {
    clearTimeout(timer);
    timer = undefined;
    busy.value = false;
  }
  onBeforeUnmount(() => clearTimeout(timer));
  return { busy, start, stop };
}
