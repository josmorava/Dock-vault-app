/** Vista previa rápida de un documento de la lista (barra espaciadora y flechas). Lógica pura, sin navegador. */

export type PreviewKind = "image" | "pdf" | "thumbnail" | "none";

interface PreviewDoc {
  file_type: string;
  has_thumbnail: boolean;
}

/** Qué se enseña en la vista rápida. La imagen y el PDF salen del archivo; lo demás (Word, Excel, HEIC) usa su miniatura si existe. */
export function previewKind(doc: PreviewDoc): PreviewKind {
  if (doc.file_type === "image/jpeg" || doc.file_type === "image/png") return "image";
  if (doc.file_type === "application/pdf") return "pdf";
  return doc.has_thumbnail ? "thumbnail" : "none";
}

/** Dirección del archivo (o de su miniatura) para la vista rápida. */
export function previewSrc(id: string, kind: PreviewKind): string {
  if (kind === "thumbnail") return `/documents/${id}/thumbnail`;
  if (kind === "pdf") return `/documents/${id}/file#toolbar=0&navpanes=0`;
  return `/documents/${id}/file`;
}

/** El documento al que lleva una flecha. Se queda en el primero o el último en vez de dar la vuelta. */
export function stepIndex(index: number, delta: number, length: number): number {
  if (length <= 0) return -1;
  return Math.min(length - 1, Math.max(0, index + delta));
}

interface SpaceEvent {
  key: string;
  metaKey: boolean;
  ctrlKey: boolean;
  altKey: boolean;
  shiftKey: boolean;
  target: EventTarget | null;
}

/** Id del documento de la tarjeta/fila donde está el foco, si la barra espaciadora debe abrir su vista rápida.
 *  Solo cuando el foco está en el enlace del título (o en la propia tarjeta): en un botón, Espacio lo pulsa. */
export function previewTargetId(event: SpaceEvent): string | null {
  if (event.key !== " " || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return null;
  const el = event.target as HTMLElement | null;
  if (!el || typeof el.closest !== "function") return null;
  const onTitleLink = el.tagName === "A" || el.hasAttribute("data-doc-id");
  if (!onTitleLink) return null;
  return el.closest<HTMLElement>("[data-doc-id]")?.dataset.docId ?? null;
}
