/** Guarda el «token» de cancelación de la subida en curso (Inertia lo entrega en `onCancelToken`) para poder
 *  cancelarla desde un botón. Cancelar corta la petición: el servidor no guarda nada. */
export function useCancelUpload() {
  let token: { cancel: () => void } | null = null;
  return {
    onCancelToken: (next: { cancel: () => void }) => (token = next),
    cancel: () => token?.cancel(),
  };
}
