<script setup lang="ts">
import { usePage } from "@inertiajs/vue3";
import { computed } from "vue";
import { _, interpolate } from "../../gettext";
import type { MenuItem, NoteItem, PageProps } from "../../types";
import { formatDate } from "../../utils/format";
import { formatReminder } from "../../utils/notes";
import ExpiryBadge from "../Documents/ExpiryBadge.vue";
import ActionMenu from "../Ui/ActionMenu.vue";
import Icon from "../Ui/Icon.vue";
import SelectBox from "../Ui/SelectBox.vue";

// Tarjeta de una nota: título, primeras líneas y fecha de edición. Todo el recuadro abre la nota para editarla.
// El texto se pinta con {{ }} (escapado) y `whitespace-pre-line`: nunca como HTML.
const props = defineProps<{ note: NoteItem; selecting?: boolean; selected?: boolean }>();
const emit = defineEmits<{ open: []; toggle: [shift: boolean]; trash: [] }>();
// Menú «⋯» como el de los documentos: editar y mover a la papelera
const menu = computed<MenuItem[]>(() => [
  { id: "edit", label: _("Edit"), icon: "edit" },
  { id: "trash", label: _("Move to trash"), icon: "trash", danger: true },
]);
const onMenu = (id: string) => (id === "edit" ? emit("open") : emit("trash"));
const locale = computed(() => usePage<PageProps>().props.locale);
const edited = computed(() => interpolate(_("Edited %s"), [formatDate(props.note.updated_at, locale.value)]));
const reminder = computed(() => (props.note.remind_at ? formatReminder(props.note.remind_at, locale.value) : ""));
</script>

<template>
  <article
    class="relative flex min-h-32 flex-col rounded-xl border bg-surface p-4 transition hover:-translate-x-0.5 hover:-translate-y-0.5 hover:border-edge hover:shadow-hard-lg hover:ring-1 hover:ring-edge motion-reduce:hover:translate-x-0 motion-reduce:hover:translate-y-0"
    :class="selected ? 'border-edge shadow-hard ring-2 ring-edge' : 'border-line'"
    :data-selected="selected ? 'true' : undefined"
    data-testid="note-card"
  >
    <h2 class="flex items-center gap-2.5 font-display text-base font-bold">
      <SelectBox v-if="selecting" :checked="!!selected" />
      <button type="button" class="block w-full min-w-0 truncate text-left after:absolute after:inset-0 after:rounded-xl focus-visible:after:ring-2 focus-visible:after:ring-edge" :title="note.title" :aria-pressed="selecting ? !!selected : undefined" :data-testid="selecting ? 'select-note' : 'note-open'" @click="selecting ? emit('toggle', $event.shiftKey) : emit('open')">{{ note.title }}</button>
    </h2>
    <p v-if="note.content" class="mt-1 line-clamp-3 whitespace-pre-line break-words text-sm text-ink-2">{{ note.content }}</p>
    <div v-if="(note.expiry_status && note.due_date) || reminder" class="mt-3 flex flex-wrap items-center gap-1.5">
      <ExpiryBadge v-if="note.expiry_status && note.due_date" :status="note.expiry_status" :date="note.due_date" />
      <span
        v-if="reminder"
        class="inline-flex items-center gap-1 rounded-full border-[1.5px] px-2 py-0.5 font-display text-xs font-semibold"
        :class="note.reminder_status === 'due' ? 'border-edge bg-pop text-pop-ink' : 'border-line-strong bg-surface text-ink-2'"
        data-testid="note-reminder"
      >
        <Icon name="bell" class="!h-3.5 !w-3.5" /><span class="sr-only">{{ _("Reminder") }}:</span>{{ reminder }}
      </span>
    </div>
    <p class="mt-auto pt-3 text-xs text-ink-3" :class="selecting ? '' : 'pr-11'">{{ edited }}</p>
    <ActionMenu v-if="!selecting" class="absolute bottom-1.5 right-1.5" :items="menu" :label="_('Actions for this note')" @select="onMenu" />
  </article>
</template>
