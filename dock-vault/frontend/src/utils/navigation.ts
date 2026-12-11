/** ¿Esta petición de Inertia cambia de pantalla? Solo entonces se muestra el esqueleto de carga: los filtros, páginas de
 *  una lista, búsquedas y envíos de formularios se quedan en la misma pantalla y tienen su propio aviso. */
export interface VisitLike {
  method: string;
  only?: readonly string[];
  except?: readonly string[];
  preserveState?: boolean | string | ((...args: never[]) => boolean);
  async?: boolean;
  prefetch?: boolean;
}

export function isPageVisit(visit: VisitLike): boolean {
  if (visit.method !== "get") return false;
  if (visit.async || visit.prefetch) return false;
  if (visit.only?.length || visit.except?.length) return false;
  return visit.preserveState !== true;
}

/** Espera antes de enseñar el esqueleto: si la página llega rápido, no parpadea. */
export const SKELETON_DELAY_MS = 250;
