<script setup lang="ts">
import { router, usePage } from "@inertiajs/vue3";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import DocumentCard from "../../Components/Documents/DocumentCard.vue";
import DocumentRow from "../../Components/Documents/DocumentRow.vue";
import FilterBar from "../../Components/Documents/FilterBar.vue";
import IntroSteps from "../../Components/Home/IntroSteps.vue";
import BulkEditModal from "../../Components/Documents/BulkEditModal.vue";
import QuickPreview from "../../Components/Documents/QuickPreview.vue";
import UploadModal from "../../Components/Documents/UploadModal.vue";
import WindowDropZone from "../../Components/Documents/WindowDropZone.vue";
import AppButton from "../../Components/Ui/AppButton.vue";
import AppCard from "../../Components/Ui/AppCard.vue";
import EmptyState from "../../Components/Ui/EmptyState.vue";
import ConfirmDialog from "../../Components/Ui/ConfirmDialog.vue";
import Icon from "../../Components/Ui/Icon.vue";
import ListSkeleton from "../../Components/Ui/ListSkeleton.vue";
import SelectionBar from "../../Components/Ui/SelectionBar.vue";
import AppLayout from "../../Layouts/AppLayout.vue";
import { _, interpolate, n_ } from "../../gettext";
import type { CategoryItem, DocFilters, DocumentItem, Pagination, TagOption, UploadLimits } from "../../types";
import { buildQuery, clearedFilters, hasActiveFilters } from "../../utils/filters";
import { previewTargetId } from "../../utils/quickPreview";
import { saveScroll, takeScroll } from "../../utils/scrollMemory";
import { rememberList } from "../../utils/listMemory";
import { allSelected as everySelected, applyToggle, pruned, toggledAll } from "../../utils/selection";
import { useBusyFlag } from "../../composables/useBusyFlag";
import { SHORTCUT_EVENT } from "../../utils/shortcuts";
import { loadSort, saveSort } from "../../utils/sortPreference";
import { type ListView, loadView, saveView } from "../../utils/viewPreference";

const props = defineProps<{
  documents: DocumentItem[];
  pagination: Pagination;
  filters: DocFilters;
  categories: CategoryItem[];
  tags: TagOption[];
  tag_suggestions: string[];
  upload_limits: UploadLimits;
}>();

// «Volver a Documentos» desde el detalle regresa a esta lista con sus filtros
const page = usePage();
watch(() => page.url, (url) => rememberList(url), { immediate: true });

const uploading = ref(false);
const droppedFile = ref<File | null>(null);
const bulkEditing = ref(false);
function openUpload(file: File | null = null) {
  droppedFile.value = file;
  uploading.value = true;
}

// Atajo «U» y `?upload=1` (paleta de comandos): abren «Subir documento»
function onShortcut(event: Event) {
  if ((event as CustomEvent<string>).detail !== "upload") return;
  event.preventDefault();
  openUpload();
}
// Barra espaciadora sobre una tarjeta o fila (con el foco en su título): vista rápida sin salir de la lista
const previewing = ref<string | null>(null);
function onSpace(event: KeyboardEvent) {
  if (selecting.value || previewing.value || event.defaultPrevented) return;
  const id = previewTargetId(event);
  if (!id) return;
  event.preventDefault();
  previewing.value = id;
}
// Al salir hacia un documento se guarda hasta dónde se había bajado; volviendo con la miga se recupera
const stopTracking = router.on("before", () => saveScroll(page.url, window.scrollY));
onMounted(() => {
  const y = takeScroll(page.url);
  if (y !== null) requestAnimationFrame(() => window.scrollTo(0, y));
  window.addEventListener(SHORTCUT_EVENT, onShortcut);
  window.addEventListener("keydown", onSpace);
  const url = new URL(window.location.href);
  if (url.searchParams.get("upload") === "1") {
    openUpload();
    url.searchParams.delete("upload");
    window.history.replaceState(window.history.state, "", url.pathname + url.search);
  } else if (!url.searchParams.has("sort") && loadSort() !== props.filters.sort) {
    // Sin orden en la URL se usa el último que se eligió en este navegador
    applyFilters({ ...props.filters, sort: loadSort() });
  }
});
onBeforeUnmount(() => {
  stopTracking();
  window.removeEventListener(SHORTCUT_EVENT, onShortcut);
  window.removeEventListener("keydown", onSpace);
});
const loadingMore = ref(false);
const view = ref<ListView>(loadView());
watch(view, (value) => saveView(value));

const filtered = computed(() => hasActiveFilters(props.filters));
// Sin documentos y sin filtros no hay nada que filtrar: la barra solo estorbaría
const showBar = computed(() => props.pagination.total > 0 || filtered.value);
const counter = computed(() =>
  filtered.value
    ? interpolate(n_("%s result", "%s results", props.pagination.total), [props.pagination.total])
    : interpolate(n_("%s document", "%s documents", props.pagination.total), [props.pagination.total]),
);

// ── Selección múltiple: «Seleccionar» activa el modo; tocar una tarjeta o fila la elige ──
const selecting = ref(false);
const selected = ref<Set<string>>(new Set());
let anchor: string | null = null; // último elegido: punto de partida de Mayús + clic
const confirmingTrash = ref(false);
const trashing = ref(false);
const trashOne = ref<DocumentItem | null>(null); // «Mover a la papelera» del menú «⋯» de una tarjeta
function confirmTrashOne() {
  const doc = trashOne.value;
  if (!doc) return;
  trashing.value = true;
  router.delete(`/documents/${doc.id}/`, { preserveScroll: true, only: CHANGE_PROPS, reset: ["documents"], onFinish: () => { trashing.value = false; trashOne.value = null; } });
}
const visibleIds = computed(() => props.documents.map((d) => d.id));
const allChosen = computed(() => everySelected(selected.value, visibleIds.value));
// Al filtrar o cambiar de página, lo que ya no se ve deja de estar elegido
watch(visibleIds, (ids) => (selected.value = pruned(selected.value, ids)));

function toggleSelecting() {
  selecting.value = !selecting.value;
  selected.value = new Set();
  anchor = null;
}
function toggle(id: string, shift = false) {
  const next = applyToggle(selected.value, visibleIds.value, anchor, id, shift);
  selected.value = next.selected;
  anchor = next.anchor;
}
function trashSelected() {
  trashing.value = true;
  router.post(
    "/documents/bulk-trash",
    { ids: [...selected.value] },
    {
      preserveScroll: true,
      // la lista usa «merge»: sin `reset` los borrados se quedarían en pantalla
      only: CHANGE_PROPS,
      reset: ["documents"],
      onSuccess: () => {
        selected.value = new Set();
        selecting.value = false;
      },
      onFinish: () => {
        trashing.value = false;
        confirmingTrash.value = false;
      },
    },
  );
}

const LIST_PROPS = ["documents", "pagination", "filters"];
// Tras borrar/restaurar: la lista (con `reset`) más el aviso, los contadores y los errores (si no, `reset` pide solo `documents`)
const CHANGE_PROPS = [...LIST_PROPS, "tags", "categories", "reminders_count", "flash", "errors"];

// Cambiar búsqueda, filtros u orden pide la lista desde cero: `reset` hace que el navegador REEMPLACE
// lo que ya tenía en lugar de añadirle los resultados nuevos (así funciona «Cargar más»)
const { busy: filtering, start: startFiltering, stop: stopFiltering } = useBusyFlag();
function applyFilters(next: DocFilters) {
  saveSort(next.sort);
  router.get("/documents/", buildQuery(next), {
    onStart: startFiltering,
    onFinish: stopFiltering,
    only: LIST_PROPS,
    reset: ["documents"],
    preserveState: true,
    preserveScroll: true,
    replace: true,
  });
}

// «Cargar más»: pide solo la página siguiente CON los mismos filtros; el servidor la añade (merge) a la lista
// y la URL pasa a `?page=N`
function loadMore() {
  loadingMore.value = true;
  router.get("/documents/", buildQuery(props.filters, props.pagination.page + 1), {
    only: LIST_PROPS,
    preserveState: true,
    preserveScroll: true,
    replace: true, // la URL guarda `?page=N`: recargar o volver a la lista trae lo ya cargado
    onFinish: () => (loadingMore.value = false),
  });
}
</script>

<template>
  <AppLayout>
    <div class="mb-5 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="font-display text-3xl font-bold tracking-tight md:text-4xl">{{ _("Documents") }}</h1>
        <p v-if="pagination.total" class="mt-1 text-sm text-ink-2" aria-live="polite">{{ counter }}</p>
      </div>
      <div class="flex flex-wrap gap-2">
        <AppButton v-if="documents.length" :aria-pressed="selecting" data-testid="toggle-select" @click="toggleSelecting"><Icon :name="selecting ? 'close' : 'check'" />{{ selecting ? _("Cancel") : _("Select") }}</AppButton>
        <AppButton variant="primary" data-testid="open-upload" @click="openUpload()"><Icon name="plus" />{{ _("Upload document") }}</AppButton>
      </div>
    </div>

    <FilterBar v-if="showBar" v-model:view="view" :filters="filters" :categories="categories" :tags="tags" @change="applyFilters" />

    <AppCard v-if="documents.length === 0 && filtered" data-testid="no-results">
      <EmptyState kind="search" :title="_('We found no documents with those filters.')" :text="_('Try a different search or clear the filters.')">
        <AppButton @click="applyFilters(clearedFilters(filters))">{{ _("Clear filters") }}</AppButton>
      </EmptyState>
    </AppCard>

    <template v-else-if="documents.length === 0">
      <IntroSteps class="mb-4" @upload="openUpload()" />
      <AppCard>
      <EmptyState kind="documents" :title="_('You do not have any documents yet.')" :text="_('Upload your first one to keep it safe and easy to find. You can also drag a file anywhere on this window.')">
        <AppButton variant="primary" @click="openUpload()"><Icon name="plus" />{{ _("Upload document") }}</AppButton>
      </EmptyState>
      </AppCard>
    </template>

    <template v-else>
      <ListSkeleton v-if="filtering" :view="view" />
      <div v-else-if="view === 'grid'" class="dv-grid grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <DocumentCard v-for="(doc, index) in documents" :key="doc.id" class="dv-rise" :style="{ '--i': Math.min(index, 12) }" :doc="doc" :selecting="selecting" :selected="selected.has(doc.id)" @toggle="toggle(doc.id, $event)" @trash="trashOne = doc" @preview="previewing = doc.id" />
      </div>
      <div v-else class="dv-list space-y-2.5">
        <DocumentRow v-for="(doc, index) in documents" :key="doc.id" class="dv-rise" :style="{ '--i': Math.min(index, 12) }" :doc="doc" :selecting="selecting" :selected="selected.has(doc.id)" @toggle="toggle(doc.id, $event)" @trash="trashOne = doc" @preview="previewing = doc.id" />
      </div>
      <div v-if="pagination.has_next" class="mt-6 flex justify-center">
        <AppButton :loading="loadingMore" @click="loadMore">{{ loadingMore ? _("Loading…") : _("Load more") }}</AppButton>
      </div>
      <p v-else-if="pagination.total > pagination.page_size" class="mt-6 text-center text-sm text-ink-2">{{ _("That is everything.") }}</p>
    </template>

    <div v-if="selecting" class="h-24" aria-hidden="true"></div>
    <SelectionBar v-if="selecting" :count="selected.size" :all-selected="allChosen" @toggle-all="selected = toggledAll(selected, visibleIds)" @cancel="toggleSelecting">
      <AppButton class="flex-1 sm:flex-none" :disabled="!selected.size" data-testid="selection-edit" @click="bulkEditing = true"><Icon name="edit" />{{ _("Edit") }}</AppButton>
      <AppButton class="flex-1 sm:flex-none" variant="danger" :disabled="!selected.size" data-testid="selection-trash" @click="confirmingTrash = true"><Icon name="trash" /><span class="sm:hidden">{{ _("Trash") }}</span><span class="hidden sm:inline">{{ _("Move to trash") }}</span></AppButton>
    </SelectionBar>
    <ConfirmDialog
      v-model="confirmingTrash"
      :title="_('Move to the trash?')"
      :message="interpolate(n_('%s document will go to the trash. You can restore it for 30 days.', '%s documents will go to the trash. You can restore them for 30 days.', selected.size), [selected.size])"
      :confirm-label="_('Move to trash')"
      :busy="trashing"
      @confirm="trashSelected"
    />

    <ConfirmDialog
      :model-value="trashOne !== null"
      :title="_('Move to the trash?')"
      :message="interpolate(_('“%(name)s” will go to the trash. You can restore it for 30 days.'), { name: trashOne?.name ?? '' }, true)"
      :confirm-label="_('Move to trash')"
      :busy="trashing"
      @update:model-value="trashOne = null"
      @confirm="confirmTrashOne"
    />

    <UploadModal v-model="uploading" :categories="categories" :tag-suggestions="tag_suggestions" :limits="upload_limits" :initial-file="droppedFile" />
    <QuickPreview v-model="previewing" :docs="documents" />
    <BulkEditModal v-model="bulkEditing" :ids="[...selected]" :categories="categories" :tag-suggestions="tag_suggestions" @done="toggleSelecting" />
    <WindowDropZone @drop="openUpload" />
  </AppLayout>
</template>
