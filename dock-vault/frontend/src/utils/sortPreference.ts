import type { NoteSort, SortKey } from "../types";

/** Orden de la lista de documentos: se recuerda en este navegador. Si no hay almacenamiento, vale solo hasta recargar. */
const KEY = "docvault.documents.sort";
const SORTS: readonly SortKey[] = ["recent", "name", "expiration", "size"];

export function parseSort(value: unknown): SortKey {
  return SORTS.includes(value as SortKey) ? (value as SortKey) : "recent";
}

function safeStorage(): Storage | undefined {
  try {
    return window.localStorage;
  } catch {
    return undefined;
  }
}

export function loadSort(storage: Pick<Storage, "getItem"> | undefined = safeStorage()): SortKey {
  try {
    return parseSort(storage?.getItem(KEY));
  } catch {
    return "recent";
  }
}

export function saveSort(sort: SortKey, storage: Pick<Storage, "setItem"> | undefined = safeStorage()): void {
  try {
    storage?.setItem(KEY, sort);
  } catch {
    /* sin almacenamiento */
  }
}

/** Lo mismo para la lista de notas (su propio orden). */
const NOTES_KEY = "docvault.notes.sort";
const NOTE_SORTS: readonly NoteSort[] = ["recent", "title", "due"];

export function parseNoteSort(value: unknown): NoteSort {
  return NOTE_SORTS.includes(value as NoteSort) ? (value as NoteSort) : "recent";
}

export function loadNoteSort(storage: Pick<Storage, "getItem"> | undefined = safeStorage()): NoteSort {
  try {
    return parseNoteSort(storage?.getItem(NOTES_KEY));
  } catch {
    return "recent";
  }
}

export function saveNoteSort(sort: NoteSort, storage: Pick<Storage, "setItem"> | undefined = safeStorage()): void {
  try {
    storage?.setItem(NOTES_KEY, sort);
  } catch {
    /* sin almacenamiento */
  }
}
