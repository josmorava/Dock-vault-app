import { router } from "@inertiajs/vue3";
import { computed } from "vue";
import { _ } from "../gettext";
import type { DocumentItem, MenuItem } from "../types";

/** Menú «⋯» de un documento en la lista: vista rápida, abrir, favorito, editar y mover a la papelera. `onTrash` lo decide la página
 *  (pide confirmación). Favorito responde con un redirect a la misma lista, así que no se sale de ella. */
export function useDocumentMenu(doc: () => DocumentItem, onTrash: () => void, onPreview?: () => void) {
  const items = computed<MenuItem[]>(() => [
    ...(onPreview ? [{ id: "preview", label: _("Quick preview"), icon: "eye" }] : []),
    { id: "open", label: _("Open"), icon: "external" },
    { id: "favorite", label: doc().is_favorite ? _("Remove from favorites") : _("Add to favorites"), icon: "star" },
    { id: "edit", label: _("Edit"), icon: "edit" },
    { id: "trash", label: _("Move to trash"), icon: "trash", danger: true },
  ]);

  function run(id: string) {
    const url = `/documents/${doc().id}/`;
    if (id === "preview") onPreview?.();
    else if (id === "open") router.visit(url);
    else if (id === "edit") router.visit(`${url}?edit=1`);
    else if (id === "favorite") router.post(`${url}favorite`, {}, { preserveScroll: true, preserveState: true });
    else if (id === "trash") onTrash();
  }
  return { items, run };
}
