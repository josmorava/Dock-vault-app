<script setup lang="ts">
import { router, usePage } from "@inertiajs/vue3";
import { computed, ref, watch } from "vue";
import BackLink from "../../Components/Ui/BackLink.vue";
import AppButton from "../../Components/Ui/AppButton.vue";
import AppCard from "../../Components/Ui/AppCard.vue";
import ConfirmDialog from "../../Components/Ui/ConfirmDialog.vue";
import Icon from "../../Components/Ui/Icon.vue";
import EmptyState from "../../Components/Ui/EmptyState.vue";
import SelectBox from "../../Components/Ui/SelectBox.vue";
import SelectionBar from "../../Components/Ui/SelectionBar.vue";
import { _, interpolate, n_ } from "../../gettext";
import AppLayout from "../../Layouts/AppLayout.vue";
import type { PageProps, TrashItem } from "../../types";
import { formatDate } from "../../utils/format";
import { allSelected as everySelected, applyToggle, pruned, toggledAll } from "../../utils/selection";

// Papelera (spec 04): lo borrado se guarda `retention_days` días; se puede restaurar o eliminar para siempre.
const props = defineProps<{ items: TrashItem[]; retention_days: number }>();

const locale = computed(() => usePage<PageProps>().props.locale);
const busy = ref(false);
const purging = ref<TrashItem | null>(null);
const confirmingEmpty = ref(false);

// ── Selección múltiple (spec 04): casillas siempre visibles; con alguna elegida aparece la barra de acciones ──
const keyOf = (item: TrashItem) => `${item.kind}:${item.id}`;
const selected = ref<Set<string>>(new Set());
let anchor: string | null = null;
function toggleItem(item: TrashItem, shift: boolean) {
  const next = applyToggle(selected.value, keys.value, anchor, keyOf(item), shift);
  selected.value = next.selected;
  anchor = next.anchor;
}
const keys = computed(() => props.items.map(keyOf));
const allChosen = computed(() => everySelected(selected.value, keys.value));
const confirmingSelected = ref(false);
watch(keys, (list) => (selected.value = pruned(selected.value, list)));

function bulk(action: "restore" | "delete") {
  const chosen = props.items.filter((item) => selected.value.has(keyOf(item))).map((item) => ({ kind: item.kind, id: item.id }));
  busy.value = true;
  router.post(
    "/trash/bulk",
    { action, items: chosen },
    {
      preserveScroll: true,
      onSuccess: () => (selected.value = new Set()),
      onFinish: () => {
        busy.value = false;
        confirmingSelected.value = false;
      },
    },
  );
}

const kindLabel = (item: TrashItem) => (item.kind === "note" ? _("Note") : _("Document"));
const daysLeft = (item: TrashItem) =>
  item.days_left < 1
    ? _("Deleted for good today")
    : interpolate(n_("Deleted for good in %(days)s day", "Deleted for good in %(days)s days", item.days_left), { days: item.days_left }, true);

function restore(item: TrashItem) {
  busy.value = true;
  router.post(`/trash/${item.kind}/${item.id}/restore`, {}, { preserveScroll: true, onFinish: () => (busy.value = false) });
}

function deleteForever() {
  const item = purging.value;
  if (!item) return;
  busy.value = true;
  router.delete(`/trash/${item.kind}/${item.id}`, {
    preserveScroll: true,
    onFinish: () => {
      busy.value = false;
      purging.value = null;
    },
  });
}

function emptyTrash() {
  busy.value = true;
  router.delete("/trash/", {
    preserveScroll: true,
    onFinish: () => {
      busy.value = false;
      confirmingEmpty.value = false;
    },
  });
}
</script>

<template>
  <AppLayout>
    <BackLink />
    <div class="mb-5 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="font-display text-3xl font-bold tracking-tight md:text-4xl">{{ _("Trash") }}</h1>
        <p class="mt-1 text-sm text-ink-2">
          {{ interpolate(_("Deleted documents and notes stay here for %(days)s days. After that they are deleted for good."), { days: retention_days }, true) }}
        </p>
      </div>
      <AppButton v-if="props.items.length" variant="danger" :disabled="busy" data-testid="trash-empty" @click="confirmingEmpty = true">
        <Icon name="trash" />{{ _("Empty trash") }}
      </AppButton>
    </div>

    <AppCard v-if="!props.items.length" data-testid="trash-empty-state">
      <EmptyState kind="trash" :title="_('The trash is empty.')" :text="_('What you delete comes here first, so you can still get it back.')" />
    </AppCard>

    <template v-else>
    <button type="button" class="mb-2 flex items-center gap-2 text-sm font-semibold text-ink-2 hover:text-ink" :aria-pressed="allChosen" data-testid="trash-select-all" @click="selected = toggledAll(selected, keys)">
      <SelectBox :checked="allChosen" />{{ allChosen ? _("Clear selection") : _("Select all") }}
    </button>
    <ul class="space-y-2">
      <li
        v-for="item in props.items"
        :key="`${item.kind}-${item.id}`"
        class="flex flex-wrap items-center gap-x-3 gap-y-2 rounded-xl border bg-surface p-3 sm:flex-nowrap"
        :class="selected.has(keyOf(item)) ? 'border-edge shadow-hard-sm ring-2 ring-edge' : 'border-line'"
        :data-selected="selected.has(keyOf(item)) ? 'true' : undefined"
        data-testid="trash-item"
      >
        <button type="button" class="shrink-0" :aria-pressed="selected.has(keyOf(item))" :aria-label="interpolate(_('Select “%(name)s”'), { name: item.title }, true)" data-testid="trash-select" @click="toggleItem(item, $event.shiftKey)">
          <SelectBox :checked="selected.has(keyOf(item))" />
        </button>
        <Icon :name="item.kind === 'note' ? 'notes' : 'documents'" class="shrink-0 text-ink-3" />
        <div class="min-w-0 flex-1 basis-48">
          <p class="truncate font-display font-semibold" :title="item.title">{{ item.title }}</p>
          <p class="truncate text-sm text-ink-2">
            {{ kindLabel(item) }}<template v-if="item.detail"> · {{ item.detail }}</template>
          </p>
          <p class="text-xs text-ink-3">
            <span :title="formatDate(item.deleted_at, locale)">{{ interpolate(_("In the trash since %(date)s"), { date: formatDate(item.deleted_at, locale) }, true) }}</span>
            · <span :class="item.days_left <= 3 ? 'font-semibold text-danger' : ''">{{ daysLeft(item) }}</span>
          </p>
        </div>
        <div class="flex w-full gap-2 sm:w-auto">
          <AppButton class="flex-1 sm:flex-none" :disabled="busy" data-testid="trash-restore" @click="restore(item)"><Icon name="restore" />{{ _("Restore") }}</AppButton>
          <AppButton class="flex-1 sm:flex-none" variant="danger" :disabled="busy" :aria-label="interpolate(_('Delete “%(name)s” for good'), { name: item.title }, true)" data-testid="trash-delete" @click="purging = item">
            <Icon name="trash" /><span class="sm:hidden">{{ _("Delete") }}</span><span class="hidden md:inline">{{ _("Delete for good") }}</span>
          </AppButton>
        </div>
      </li>
    </ul>
    </template>

    <div v-if="selected.size" class="h-24" aria-hidden="true"></div>
    <SelectionBar v-if="selected.size" :count="selected.size" :all-selected="allChosen" @toggle-all="selected = toggledAll(selected, keys)" @cancel="selected = new Set()">
      <AppButton class="flex-1 sm:flex-none" :disabled="busy" :loading="busy" data-testid="selection-restore" @click="bulk('restore')"><Icon name="restore" />{{ _("Restore") }}</AppButton>
      <AppButton class="flex-1 sm:flex-none" variant="danger" :disabled="busy" data-testid="selection-delete" @click="confirmingSelected = true"><Icon name="trash" />{{ _("Delete") }}</AppButton>
    </SelectionBar>
    <ConfirmDialog
      v-model="confirmingSelected"
      :title="_('Delete for good?')"
      :message="interpolate(n_('%s item will be deleted for good, with its files. This cannot be undone.', '%s items will be deleted for good, with their files. This cannot be undone.', selected.size), [selected.size])"
      :confirm-label="_('Delete for good')"
      :busy="busy"
      @confirm="bulk('delete')"
    />
    <ConfirmDialog
      :model-value="purging !== null"
      :title="_('Delete for good?')"
      :message="interpolate(_('“%(name)s” will be deleted for good, with its files. This cannot be undone.'), { name: purging?.title ?? '' }, true)"
      :confirm-label="_('Delete for good')"
      :busy="busy"
      @update:model-value="!$event && (purging = null)"
      @confirm="deleteForever"
    />
    <ConfirmDialog
      v-model="confirmingEmpty"
      :title="_('Empty the trash?')"
      :message="interpolate(n_('%(count)s item will be deleted for good. This cannot be undone.', '%(count)s items will be deleted for good. This cannot be undone.', props.items.length), { count: props.items.length }, true)"
      :confirm-label="_('Empty trash')"
      :busy="busy"
      @confirm="emptyTrash"
    />
  </AppLayout>
</template>
