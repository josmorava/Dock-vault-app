/** Panel lateral (abierto o reducido a iconos): preferencia de este navegador. `localStorage` puede faltar o fallar
 *  (ventana privada, datos bloqueados), así que todo va en try/catch y el panel abierto es el valor seguro. */
const KEY = "docvault.sidebar.collapsed";

export function loadCollapsed(storage: Pick<Storage, "getItem"> | undefined = safeStorage()): boolean {
  try {
    return storage?.getItem(KEY) === "1";
  } catch {
    return false;
  }
}

export function saveCollapsed(collapsed: boolean, storage: Pick<Storage, "setItem"> | undefined = safeStorage()): void {
  try {
    storage?.setItem(KEY, collapsed ? "1" : "0");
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
