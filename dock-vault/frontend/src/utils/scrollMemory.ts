/** Recordar hasta dónde se había bajado en una lista para volver al mismo punto desde el detalle (miga «Documentos»).
 *  Vive en `sessionStorage` (solo esta pestaña) y solo se usa si se vuelve con la miga: entrar desde el menú
 *  lateral empieza arriba. */
const KEY = "docvault.scroll";
const VALID = /^\/(documents|notes)\/(\?[^#\s]*)?$/;

interface Saved {
  url: string;
  y: number;
  back: boolean;
}

type Store = Pick<Storage, "getItem" | "setItem" | "removeItem">;

function safeStorage(): Store | undefined {
  try {
    return window.sessionStorage;
  } catch {
    return undefined;
  }
}

function read(storage: Store | undefined): Saved | null {
  try {
    const data = JSON.parse(storage?.getItem(KEY) ?? "null") as Saved | null;
    return data && typeof data.url === "string" && Number.isFinite(data.y) ? data : null;
  } catch {
    return null;
  }
}

function write(data: Saved | null, storage: Store | undefined): void {
  try {
    if (data) storage?.setItem(KEY, JSON.stringify(data));
    else storage?.removeItem(KEY);
  } catch {
    /* sin almacenamiento: se vuelve arriba */
  }
}

/** Guarda la posición de una lista (al salir de ella). */
export function saveScroll(url: string, y: number, storage: Store | undefined = safeStorage()): void {
  if (!VALID.test(url)) return;
  write({ url, y: Math.max(0, Math.round(y)), back: false }, storage);
}

/** Marca que la siguiente visita a la lista es una vuelta (se llama al pulsar la miga). */
export function markReturn(storage: Store | undefined = safeStorage()): void {
  const saved = read(storage);
  if (saved) write({ ...saved, back: true }, storage);
}

/** La posición que toca recuperar en esta lista, o `null`. Se gasta al leerla. */
export function takeScroll(url: string, storage: Store | undefined = safeStorage()): number | null {
  const saved = read(storage);
  if (!saved) return null;
  write(null, storage);
  return saved.back && saved.url === url && VALID.test(url) ? saved.y : null;
}
