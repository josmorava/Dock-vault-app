/** Recuerda la última URL de la lista de documentos (con sus filtros) para que «Volver a Documentos» desde
 *  el detalle no pierda la búsqueda. Vive en `sessionStorage` (solo esta pestaña); si falta o falla, se vuelve
 *  a la lista sin filtros. Solo se aceptan rutas de la propia lista. */
const KEY = "docvault.documents.lastList";
const DEFAULT_URL = "/documents/";
const VALID = /^\/documents\/(\?[^#\s]*)?$/;

type Reader = Pick<Storage, "getItem">;
type Writer = Pick<Storage, "setItem">;

export function rememberList(url: string, storage: Writer | undefined = safeStorage()): void {
  if (!VALID.test(url)) return;
  try {
    storage?.setItem(KEY, url);
  } catch {
    /* sin almacenamiento: se vuelve a la lista sin filtros */
  }
}

export function recalledList(storage: Reader | undefined = safeStorage()): string {
  try {
    const url = storage?.getItem(KEY) ?? "";
    return VALID.test(url) ? url : DEFAULT_URL;
  } catch {
    return DEFAULT_URL;
  }
}

function safeStorage(): Storage | undefined {
  try {
    return window.sessionStorage;
  } catch {
    return undefined;
  }
}
