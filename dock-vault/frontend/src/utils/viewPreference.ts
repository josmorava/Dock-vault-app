/** Vista de la lista (cuadrícula o lista): preferencia de este navegador. `localStorage` puede faltar o fallar
 *  (ventana privada, datos bloqueados), así que todo va en try/catch y la cuadrícula es el valor seguro. */
export type ListView = "grid" | "list";
const KEY = "docvault.documents.view";

export function loadView(storage: Pick<Storage, "getItem"> | undefined = safeStorage()): ListView {
  try {
    return storage?.getItem(KEY) === "list" ? "list" : "grid";
  } catch {
    return "grid";
  }
}

export function saveView(view: ListView, storage: Pick<Storage, "setItem"> | undefined = safeStorage()): void {
  try {
    storage?.setItem(KEY, view);
  } catch {
    /* sin almacenamiento: la preferencia vale solo hasta recargar */
  }
}

function safeStorage(): Storage | undefined {
  try {
    return window.localStorage;
  } catch {
    return undefined;
  }
}
