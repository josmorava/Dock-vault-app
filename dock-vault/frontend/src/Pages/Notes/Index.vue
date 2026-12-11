<script setup lang="ts">
import { router } from "@inertiajs/vue3";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import BackLink from "../../Components/Ui/BackLink.vue";
import NoteCard from "../../Components/Notes/NoteCard.vue";
import NoteModal from "../../Components/Notes/NoteModal.vue";
import AppButton from "../../Components/Ui/AppButton.vue";
import AppCard from "../../Components/Ui/AppCard.vue";
import EmptyState from "../../Components/Ui/EmptyState.vue";
import ConfirmDialog from "../../Components/Ui/ConfirmDialog.vue";
import ListSkeleton from "../../Components/Ui/ListSkeleton.vue";
import SelectionBar from "../../Components/Ui/SelectionBar.vue";
import Icon from "../../Components/Ui/Icon.vue";
import AppLayout from "../../Layouts/AppLayout.vue";
import { _, interpolate, n_ } from "../../gettext";
import type { NoteFilters, NoteItem, NoteLimits, NoteSort, Pagination } from "../../types";
import { useBusyFlag } from "../../composables/useBusyFlag";
import { allSelected as everySelected, applyToggle, pruned, toggledAll } from "../../utils/selection";
import { buildNotesQuery, DEFAULT_NOTE_FILTERS, hasNoteSearch } from "../../utils/notes";
import { SHORTCUT_EVENT } from "../../utils/shortcuts";
import { loadNoteSort, saveNoteSort } from "../../utils/sortPreference";

const props = defineProps<{ notes: NoteItem[]; pagination: Pagination; filters: NoteFilters; limits: NoteLimits; opened: NoteItem | null }>();

const editing = ref<NoteItem | null>(null); // null = nota nueva
const modalOpen = ref(false);
const loadingMore = ref(false);

const searching = computed(() => hasNoteSearch(props.filters));
// Sin notas y sin búsqueda no hay nada que buscar: la barra solo estorbaría
const showBar = computed(() => props.pagination.total > 0 || searching.value);
const counter = computed(() =>
  searching.value
    ? interpolate(n_("%s result", "%s results", props.pagination.total), [props.pagination.total])
    : interpolate(n_("%s note", "%s notes", props.pagination.total), [props.pagination.total]),
);
const sorts = computed<{ value: NoteSort; label: string }[]>(() => [
  { value: "recent", label: _("Last edited") },
  { value: "title", label: _("Title (A-Z)") },
  { value: "due", label: _("Due date") },
]);

function openNew() {
  editing.value = null;
  modalOpen.value = true;
}

function openNote(note: NoteItem) {
  editing.value = note;
  modalOpen.value = true;
}

// ── Selección múltiple: igual que en Documentos ──
const selecting = ref(false);
const selected = ref<Set<string>>(new Set());
let anchor: string | null = null;
const confirmingTrash = ref(false);
const trashing = ref(false);
const trashOne = ref<NoteItem | null>(null); // «Mover a la papelera» del menú «⋯» de una tarjeta
const visibleIds = computed(() => props.notes.map((n) => n.id));
const allChosen = computed(() => everySelected(selected.value, visibleIds.value));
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
function confirmTrashOne() {
  const note = trashOne.value;
  if (!note) return;
  trashing.value = true;
  router.delete(`/notes/${note.id}/`, {
    preserveScroll: true,
    only: CHANGE_PROPS,
    reset: ["notes"],
    onFinish: () => {
      trashing.value = false;
      trashOne.value = null;
    },
  });
}
function trashSelected() {
  trashing.value = true;
  router.post(
    "/notes/bulk-trash",
    { ids: [...selected.value] },
    {
      preserveScroll: true,
      only: CHANGE_PROPS,
      reset: ["notes"],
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

const LIST_PROPS = ["notes", "pagination", "filters"];
// Tras borrar: la lista (con `reset`) más el aviso, el contador y los errores (con `reset` solo, Inertia pide únicamente `notes`)
const CHANGE_PROPS = [...LIST_PROPS, "reminders_count", "flash", "errors"];

// Cambiar la búsqueda o el orden pide la lista desde cero: `reset` hace que el navegador REEMPLACE lo que ya
// tenía en lugar de añadirle los resultados nuevos (así funciona «Cargar más»)
const { busy: filtering, start: startFiltering, stop: stopFiltering } = useBusyFlag();
function applyFilters(next: NoteFilters) {
  saveNoteSort(next.sort);
  router.get("/notes/", buildNotesQuery(next), { onStart: startFiltering, onFinish: stopFiltering, only: LIST_PROPS, reset: ["notes"], preserveState: true, preserveScroll: true, replace: true });
}

// «Cargar más»: pide solo la página siguiente CON los mismos filtros; el servidor la añade (merge) a la lista
// y la URL pasa a `?page=N`
function loadMore() {
  loadingMore.value = true;
  router.get("/notes/", buildNotesQuery(props.filters, props.pagination.page + 1), {
    only: LIST_PROPS,
    preserveState: true,
    preserveScroll: true,
    replace: true, // la URL guarda `?page=N`: recargar o volver a la lista trae lo ya cargado
    onFinish: () => (loadingMore.value = false),
  });
}

// --- búsqueda: espera 300 ms sin teclear; Enter la pide al instante; «/» lleva el cursor aquí ---
const SEARCH_DELAY_MS = 300;
const query = ref(props.filters.q);
const searchInput = ref<HTMLInputElement | null>(null);
let timer: ReturnType<typeof setTimeout> | undefined;

function searchNow() {
  clearTimeout(timer);
  timer = undefined;
  if (query.value.trim() !== props.filters.q) applyFilters({ ...props.filters, q: query.value.trim() });
}

function onType() {
  clearTimeout(timer);
  timer = setTimeout(searchNow, SEARCH_DELAY_MS);
}

function clearSearch() {
  query.value = "";
  searchNow();
}

// Si la búsqueda cambia desde fuera («Limpiar búsqueda»), el cuadro la sigue, salvo que se esté tecleando
watch(
  () => props.filters.q,
  (value) => {
    if (timer === undefined && value !== query.value.trim()) query.value = value;
  },
);

function onShortcut(event: Event) {
  const action = (event as CustomEvent<string>).detail;
  if (action === "search") {
    event.preventDefault();
    searchInput.value?.focus();
    searchInput.value?.select();
  } else if (action === "new-note") {
    event.preventDefault();
    openNew();
  }
}
onMounted(() => {
  window.addEventListener(SHORTCUT_EVENT, onShortcut);
  // Sin orden en la URL se usa el último que se eligió en este navegador (como en Documentos)
  const params = new URLSearchParams(window.location.search);
  if (!params.has("sort") && !params.has("open") && !params.has("new") && loadNoteSort() !== props.filters.sort) {
    applyFilters({ ...props.filters, sort: loadNoteSort() });
  }
  // /notes/?new=1 (paleta de comandos): abre la ventana de nota nueva y deja la URL limpia
  if (new URLSearchParams(window.location.search).get("new") === "1") {
    openNew();
    const url = new URL(window.location.href);
    url.searchParams.delete("new");
    window.history.replaceState(window.history.state, "", url.pathname + url.search);
  }
  // /notes/?open=<id> (desde la página de avisos): abre esa nota y deja la URL limpia
  if (props.opened) {
    openNote(props.opened);
    const url = new URL(window.location.href);
    url.searchParams.delete("open");
    window.history.replaceState(window.history.state, "", url.pathname + url.search);
  }
});
onBeforeUnmount(() => {
  clearTimeout(timer);
  window.removeEventListener(SHORTCUT_EVENT, onShortcut);
});

const field = "h-9 rounded-lg border border-line-strong bg-surface px-2.5 text-sm text-ink focus:border-edge focus:shadow-hard-pop focus:outline-none";
</script>

<template>
  <AppLayout>
    <BackLink />
    <div class="mb-5 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="font-display text-3xl font-bold tracking-tight md:text-4xl">{{ _("Notes") }}</h1>
        <p v-if="pagination.total" class="mt-1 text-sm text-ink-2" aria-live="polite">{{ counter }}</p>
      </div>
      <div class="flex flex-wrap gap-2">
        <AppButton v-if="notes.length" :aria-pressed="selecting" data-testid="toggle-select" @click="toggleSelecting"><Icon :name="selecting ? 'close' : 'check'" />{{ selecting ? _("Cancel") : _("Select") }}</AppButton>
        <AppButton variant="primary" data-testid="new-note" @click="openNew"><Icon name="plus" />{{ _("New note") }}</AppButton>
      </div>
    </div>

    <section v-if="showBar" :aria-label="_('Search and sort notes')" class="mb-5 flex flex-wrap items-center gap-2">
      <form role="search" class="relative min-w-0 flex-1 basis-64" @submit.prevent="searchNow">
        <Icon name="search" class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-3" />
        <input
          ref="searchInput"
          v-model="query"
          type="search"
          :placeholder="_('Search notes…')"
          :aria-label="_('Search notes')"
          autocomplete="off"
          class="h-11 w-full rounded-lg border border-line-strong bg-surface pl-10 pr-10 text-sm text-ink placeholder:text-ink-3 focus:border-2 focus:border-edge focus:pl-[39px] focus:shadow-hard-pop focus:outline-none [&::-webkit-search-cancel-button]:hidden"
          data-testid="notes-search"
          @input="onType"
        />
        <button v-if="query" type="button" class="absolute right-2 top-1/2 -translate-y-1/2 rounded-md p-1 text-ink-2 hover:bg-sunken hover:text-ink" :aria-label="_('Clear search')" :title="_('Clear search')" @click="clearSearch">
          <Icon name="close" class="!h-4 !w-4" />
        </button>
      </form>
      <select :class="field" class="!h-11 w-full sm:w-auto" :value="filters.sort" :aria-label="_('Sort by')" data-testid="notes-sort" @change="applyFilters({ ...filters, sort: ($event.target as HTMLSelectElement).value as NoteSort })">
        <option v-for="sort in sorts" :key="sort.value" :value="sort.value">{{ sort.label }}</option>
      </select>
    </section>

    <AppCard v-if="notes.length === 0 && searching" data-testid="no-results">
      <EmptyState kind="search" :title="_('We found no notes with that search.')" :text="_('Try different words or clear the search.')">
        <AppButton @click="applyFilters({ ...DEFAULT_NOTE_FILTERS, sort: filters.sort })">{{ _("Clear search") }}</AppButton>
      </EmptyState>
    </AppCard>

    <AppCard v-else-if="notes.length === 0">
      <EmptyState kind="notes" :title="_('You do not have any notes yet.')" :text="_('Write down reminders, numbers and anything you want at hand.')">
        <AppButton variant="primary" @click="openNew"><Icon name="plus" />{{ _("New note") }}</AppButton>
      </EmptyState>
    </AppCard>

    <template v-else>
      <ListSkeleton v-if="filtering" view="notes" />
      <div v-else class="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <NoteCard v-for="(note, index) in notes" :key="note.id" class="dv-rise" :style="{ '--i': Math.min(index, 12) }" :note="note" :selecting="selecting" :selected="selected.has(note.id)" @open="openNote(note)" @toggle="toggle(note.id, $event)" @trash="trashOne = note" />
      </div>
      <div v-if="pagination.has_next" class="mt-6 flex justify-center">
        <AppButton :loading="loadingMore" @click="loadMore">{{ loadingMore ? _("Loading…") : _("Load more") }}</AppButton>
      </div>
      <p v-else-if="pagination.total > pagination.page_size" class="mt-6 text-center text-sm text-ink-2">{{ _("That is everything.") }}</p>
    </template>

    <div v-if="selecting" class="h-24" aria-hidden="true"></div>
    <SelectionBar v-if="selecting" :count="selected.size" :all-selected="allChosen" @toggle-all="selected = toggledAll(selected, visibleIds)" @cancel="toggleSelecting">
      <AppButton class="flex-1 sm:flex-none" variant="danger" :disabled="!selected.size" data-testid="selection-trash" @click="confirmingTrash = true"><Icon name="trash" /><span class="sm:hidden">{{ _("Trash") }}</span><span class="hidden sm:inline">{{ _("Move to trash") }}</span></AppButton>
    </SelectionBar>
    <ConfirmDialog
      v-model="confirmingTrash"
      :title="_('Move to the trash?')"
      :message="interpolate(n_('%s note will go to the trash. You can restore it for 30 days.', '%s notes will go to the trash. You can restore them for 30 days.', selected.size), [selected.size])"
      :confirm-label="_('Move to trash')"
      :busy="trashing"
      @confirm="trashSelected"
    />

    <ConfirmDialog
      :model-value="trashOne !== null"
      :title="_('Move to the trash?')"
      :message="_('The note will go to the trash. You can restore it for 30 days.')"
      :confirm-label="_('Move to trash')"
      :busy="trashing"
      @update:model-value="trashOne = null"
      @confirm="confirmTrashOne"
    />

    <NoteModal v-model="modalOpen" :note="editing" :limits="limits" />
  </AppLayout>
</template>
