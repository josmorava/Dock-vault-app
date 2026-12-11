<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { _ } from "../../gettext";
import type { CategoryItem, DocFilters, SortKey, TagOption } from "../../types";
import { activeChips, clearedFilters, hasActiveFilters, withoutFilter } from "../../utils/filters";
import { SHORTCUT_EVENT } from "../../utils/shortcuts";
import type { ListView } from "../../utils/viewPreference";
import ChipScroller from "../Ui/ChipScroller.vue";
import Icon from "../Ui/Icon.vue";

// Búsqueda, chips de categoría, favoritos, «por vencer», etiqueta, orden y vista. No hace peticiones: avisa
// con `change` de los filtros nuevos y la página decide cómo recargar la lista.
const props = defineProps<{ filters: DocFilters; categories: CategoryItem[]; tags: TagOption[]; view: ListView }>();
const emit = defineEmits<{ change: [filters: DocFilters]; "update:view": [view: ListView] }>();

const SEARCH_DELAY_MS = 300;
const query = ref(props.filters.q);
let timer: ReturnType<typeof setTimeout> | undefined;

const active = computed(() => hasActiveFilters(props.filters));
const usedTags = computed(() => props.tags.filter((tag) => tag.count > 0));
const sorts = computed<{ value: SortKey; label: string }[]>(() => [
  { value: "recent", label: _("Most recent") },
  { value: "name", label: _("Name (A-Z)") },
  { value: "expiration", label: _("Expiration date") },
  { value: "size", label: _("Size (largest first)") },
]);

// Chips de lo que está filtrando ahora, cada uno con su «×» para quitarlo solo
// (Favoritos y «Por vencer» ya se ven pulsados en sus propios botones: no repiten chip)
const chips = computed(() =>
  activeChips(props.filters, { categories: props.categories, tags: props.tags, favorites: _("Favorites"), expiring: _("Expiring soon") }).filter((item) => item.key !== "favorite" && item.key !== "expiring"),
);
function removeChip(key: Parameters<typeof withoutFilter>[1]) {
  if (key === "q") query.value = "";
  emit("change", withoutFilter(props.filters, key));
}

function apply(change: Partial<DocFilters>) {
  emit("change", { ...props.filters, ...change });
}

// La búsqueda espera 300 ms sin teclear antes de pedir la lista; Enter la pide al instante
function onType() {
  clearTimeout(timer);
  timer = setTimeout(() => {
    timer = undefined;
    if (query.value.trim() !== props.filters.q) apply({ q: query.value.trim() });
  }, SEARCH_DELAY_MS);
}

function searchNow() {
  clearTimeout(timer);
  timer = undefined;
  if (query.value.trim() !== props.filters.q) apply({ q: query.value.trim() });
}

function clearSearch() {
  query.value = "";
  searchNow();
}

function clearAll() {
  clearTimeout(timer);
  timer = undefined;
  query.value = "";
  emit("change", clearedFilters(props.filters));
}

// Si los filtros cambian desde fuera (p. ej. «Limpiar filtros»), el cuadro de búsqueda los sigue,
// salvo que el usuario esté tecleando en ese momento
watch(
  () => props.filters.q,
  (value) => {
    if (timer === undefined && value !== query.value.trim()) query.value = value;
  },
);

// Atajo «/»: lleva el cursor a la búsqueda desde cualquier parte de la página
const searchInput = ref<HTMLInputElement | null>(null);
function onShortcut(event: Event) {
  if ((event as CustomEvent<string>).detail !== "search") return;
  event.preventDefault();
  searchInput.value?.focus();
  searchInput.value?.select();
}
onMounted(() => window.addEventListener(SHORTCUT_EVENT, onShortcut));
onBeforeUnmount(() => {
  clearTimeout(timer);
  window.removeEventListener(SHORTCUT_EVENT, onShortcut);
});

const chip = (on: boolean) => [
  "inline-flex h-9 max-md:h-11 max-md:min-w-11 shrink-0 items-center justify-center gap-1.5 rounded-full px-3 font-display text-xs font-semibold transition-colors",
  on ? "border-2 border-edge bg-pop text-pop-ink shadow-hard-sm" : "border border-line-strong bg-surface text-ink hover:border-edge",
];
const field = "h-9 max-md:h-11 rounded-lg border border-line-strong bg-surface px-2.5 text-sm text-ink focus:border-edge focus:shadow-hard-pop focus:outline-none";
</script>

<template>
  <section :aria-label="_('Search and filters')" class="mb-5 space-y-3">
    <form role="search" class="relative" @submit.prevent="searchNow">
      <Icon name="search" class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-3" />
      <input
        ref="searchInput"
        v-model="query"
        type="search"
        :placeholder="_('Search documents…')"
        :aria-label="_('Search documents')"
        autocomplete="off"
        class="h-11 w-full rounded-lg border border-line-strong bg-surface pl-10 pr-10 text-sm text-ink placeholder:text-ink-3 focus:border-2 focus:border-edge focus:pl-[39px] focus:shadow-hard-pop focus:outline-none [&::-webkit-search-cancel-button]:hidden"
        data-testid="search"
        @input="onType"
      />
      <button v-if="query" type="button" class="absolute right-2 top-1/2 -translate-y-1/2 rounded-md p-1 text-ink-2 hover:bg-sunken hover:text-ink" :aria-label="_('Clear search')" :title="_('Clear search')" @click="clearSearch">
        <Icon name="close" class="!h-4 !w-4" />
      </button>
    </form>

    <ChipScroller :label="_('Category')">
      <button type="button" data-all :class="chip(!filters.category)" :aria-pressed="!filters.category" @click="apply({ category: '' })">{{ _("All") }}</button>
      <button v-for="category in categories" :key="category.id" type="button" :class="chip(filters.category === category.id)" :aria-pressed="filters.category === category.id" @click="apply({ category: filters.category === category.id ? '' : category.id })">
        <span class="h-2.5 w-2.5 rounded-full border border-edge" :style="{ backgroundColor: category.color }" aria-hidden="true" />
        {{ category.name }}
      </button>
    </ChipScroller>

    <ChipScroller v-if="usedTags.length" :label="_('Tags')" data-testid="tag-filters">
      <button v-for="tag in usedTags" :key="tag.id" type="button" :class="chip(filters.tag === tag.id)" :aria-pressed="filters.tag === tag.id" data-testid="filter-tag" @click="apply({ tag: filters.tag === tag.id ? '' : tag.id })">
        <Icon name="tag" class="!h-3.5 !w-3.5" />{{ tag.name }}<span class="opacity-70">{{ tag.count }}</span>
      </button>
    </ChipScroller>

    <ul v-if="chips.length" class="flex flex-wrap items-center gap-2" :aria-label="_('Active filters')" data-testid="active-chips">
      <li v-for="item in chips" :key="item.key">
        <button type="button" class="inline-flex min-h-9 items-center gap-1.5 rounded-full border-2 border-edge bg-pop px-3 font-display text-xs font-semibold text-pop-ink max-md:min-h-11" :aria-label="`${_('Remove filter')}: ${item.label}`" :data-testid="`chip-${item.key}`" @click="removeChip(item.key)">
          <span class="max-w-[12rem] truncate">{{ item.label }}</span><Icon name="close" class="!h-3.5 !w-3.5" />
        </button>
      </li>
    </ul>

    <div class="flex flex-wrap items-center gap-2">
      <button type="button" :class="chip(filters.favorite)" :aria-pressed="filters.favorite" data-testid="filter-favorite" @click="apply({ favorite: !filters.favorite })">
        <Icon name="star" class="!h-4 !w-4" :class="filters.favorite ? 'fill-current' : ''" />{{ _("Favorites") }}
      </button>
      <button type="button" :class="chip(filters.expiring)" :aria-pressed="filters.expiring" data-testid="filter-expiring" @click="apply({ expiring: !filters.expiring })">
        <Icon name="alert" class="!h-4 !w-4" />{{ _("Expiring soon") }}
      </button>
      <button v-if="active" type="button" class="h-9 max-md:h-11 rounded-lg px-2 text-sm font-medium text-ink-2 underline underline-offset-2 hover:text-ink" data-testid="clear-filters" @click="clearAll">{{ _("Clear filters") }}</button>

      <div class="ml-auto flex items-center gap-2">
        <select :class="field" :value="filters.sort" :aria-label="_('Sort by')" data-testid="sort" @change="apply({ sort: ($event.target as HTMLSelectElement).value as SortKey })">
          <option v-for="sort in sorts" :key="sort.value" :value="sort.value">{{ sort.label }}</option>
        </select>
        <div class="flex gap-1" role="group" :aria-label="_('View')">
          <button type="button" :class="chip(view === 'grid')" class="!w-9 max-md:!w-11 !justify-center !px-0" :aria-pressed="view === 'grid'" :aria-label="_('Grid view')" :title="_('Grid view')" data-testid="view-grid" @click="emit('update:view', 'grid')"><Icon name="grid" class="!h-4 !w-4" /></button>
          <button type="button" :class="chip(view === 'list')" class="!w-9 max-md:!w-11 !justify-center !px-0" :aria-pressed="view === 'list'" :aria-label="_('List view')" :title="_('List view')" data-testid="view-list" @click="emit('update:view', 'list')"><Icon name="list" class="!h-4 !w-4" /></button>
        </div>
      </div>
    </div>
  </section>
</template>
