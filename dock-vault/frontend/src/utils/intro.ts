/** La guía de tres pasos de Inicio se puede cerrar; se recuerda en este navegador. */
const KEY = "docvault.intro.dismissed";

function safeStorage(): Storage | undefined {
  try {
    return window.localStorage;
  } catch {
    return undefined;
  }
}

export function isIntroDismissed(storage: Pick<Storage, "getItem"> | undefined = safeStorage()): boolean {
  try {
    return storage?.getItem(KEY) === "1";
  } catch {
    return false;
  }
}

export function dismissIntro(storage: Pick<Storage, "setItem"> | undefined = safeStorage()): void {
  try {
    storage?.setItem(KEY, "1");
  } catch {
    /* sin almacenamiento: vuelve a salir al recargar */
  }
}
