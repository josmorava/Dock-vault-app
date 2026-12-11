export interface UndoPayload {
  items: { kind: "document" | "note"; id: string }[];
}

export interface MenuItem {
  id: string;
  label: string;
  icon?: string;
  danger?: boolean;
}

export interface AuthUser {
  email: string;
  name: string;
  is_admin: boolean;
  language: string;
  theme: "system" | "light" | "dark";
  session_timeout_minutes: number;
}

/** Props que el backend comparte con TODAS las páginas (ver apps/core/middleware.py). */
export interface PageProps {
  [key: string]: unknown;
  locale: string;
  languages: { code: string; name: string }[];
  auth: { user: AuthUser | null };
  /** `undo`: lo que el botón «Deshacer» del aviso debe restaurar de la papelera (o `false`). */
  flash: { success: string | false; error: string | false; undo?: UndoPayload | false };
  errors: Record<string, string>;
  /** Avisos pendientes (recordatorios que llegaron + notas y documentos vencidos o por vencer): la campana */
  reminders_count: number;
}

export interface CategoryItem {
  id: string;
  name: string;
  color: string;
  locked: boolean;
}

export interface DocumentItem {
  id: string;
  name: string;
  original_filename: string;
  extension: string;
  file_type: string;
  file_size: number;
  category: { id: string; name: string; color: string };
  tags: { id: string; name: string }[];
  note: string;
  expiration_date: string | null;
  expiry_status: "expired" | "soon" | null;
  is_favorite: boolean;
  has_thumbnail: boolean;
  has_back: boolean;
  created_at: string;
}

/** Lo de la tarjeta más lo que solo muestra el detalle. `preview`: qué se puede ver en línea. */
export interface DocumentDetail extends DocumentItem {
  sha256: string;
  preview: "image" | "pdf" | null;
  can_have_back: boolean;
  updated_at: string;
}

export interface Pagination {
  page: number;
  page_size: number;
  total: number;
  has_next: boolean;
}

export interface UploadLimits {
  max_mb: number;
  extensions: string[];
}

export type SortKey = "recent" | "name" | "expiration";

/** Filtros de la lista tal como los normaliza el servidor (ver `parse_filters` en apps/documents/views.py). */
export interface DocFilters {
  q: string;
  category: string;
  tag: string;
  favorite: boolean;
  expiring: boolean;
  sort: SortKey;
}

export interface TagOption {
  id: string;
  name: string;
  count: number;
}

/** Categoría o etiqueta de Ajustes → Organización, con el número de documentos que la usan. */
export interface OrgCategory {
  id: string;
  name: string;
  color: string;
  /** Candado cerrado: no se puede eliminar. */
  locked: boolean;
  /** Viene de las 8 categorías base. */
  is_base: boolean;
  count: number;
}

/** Categoría base que la persona eliminó y puede volver a añadir. */
export interface OrgMissingCategory {
  code: string;
  name: string;
  color: string;
}

export interface OrgTag {
  id: string;
  name: string;
  count: number;
}

export interface NoteItem {
  id: string;
  title: string;
  content: string;
  /** «AAAA-MM-DD» */
  due_date: string | null;
  expiry_status: "expired" | "soon" | null;
  /** «AAAA-MM-DDTHH:MM» en la hora de la app (lo que muestra y edita el campo datetime-local) */
  remind_at: string | null;
  /** 'due' = ya llegó y no se marcó «Entendido»; 'scheduled' = por llegar */
  reminder_status: "due" | "scheduled" | null;
  created_at: string;
  updated_at: string;
}

export type NoteSort = "recent" | "title" | "due";

/** Filtros de la lista de notas tal como los normaliza el servidor (ver `parse_filters` en apps/notes/views.py). */
export interface NoteFilters {
  q: string;
  sort: NoteSort;
}

export interface NoteLimits {
  title: number;
  content: number;
}

/** Un aviso de la página `/reminders/` (spec 03 §11). */
export interface ReminderItem {
  kind: "note" | "document";
  id: string;
  title: string;
  url: string;
  /** Vencimiento «AAAA-MM-DD» (secciones vencidos y por vencer) */
  date?: string;
  /** Recordatorio «AAAA-MM-DDTHH:MM» en la hora de la app (secciones recordatorios y próximos) */
  remind_at?: string;
}

/** Un elemento de la papelera (spec 04). */
export interface TrashItem {
  kind: "document" | "note";
  id: string;
  title: string;
  /** «PNG · Identidad» o la primera línea de la nota */
  detail: string;
  deleted_at: string;
  purge_at: string;
  days_left: number;
}

/** Un dispositivo con la sesión abierta (Ajustes → Actividad). */
export interface DeviceItem {
  id: number;
  name: string;
  ip: string;
  since: string;
  last_seen: string;
  current: boolean;
}

/** Una entrada del historial de actividad. */
export interface ActivityItem {
  id: number;
  action: string;
  label: string;
  target: string;
  kind: string;
  url: string | null;
  device: string;
  ip: string;
  at: string;
}
