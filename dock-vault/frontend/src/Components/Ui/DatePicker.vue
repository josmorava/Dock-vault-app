<script setup lang="ts">
import { usePage } from "@inertiajs/vue3";
import { computed, nextTick, onBeforeUnmount, ref, useId } from "vue";
import { useFieldError } from "../../composables/useFieldError";
import { _ } from "../../gettext";
import type { PageProps } from "../../types";
import { formatDisplay, monthGrid, monthLabel, parseISO, shiftMonth, todayISO, weekdayLabels } from "../../utils/calendar";
import Icon from "./Icon.vue";

// Selector de fechas propio (en lugar del nativo): el campo muestra la fecha en el idioma de la persona y abre un
// calendario con «Hoy» y «Borrar». El valor es `AAAA-MM-DD` (o vacío), igual que el `<input type="date">`.
const props = defineProps<{ modelValue: string; label: string; error?: string }>();
const emit = defineEmits<{ "update:modelValue": [value: string] }>();
const { shownError, touched } = useFieldError(() => props.error);

const id = useId();
const locale = computed(() => usePage<PageProps>().props.locale);
const open = ref(false);
const trigger = ref<HTMLButtonElement | null>(null);
const panel = ref<HTMLElement | null>(null);
const style = ref<Record<string, string>>({});
// Dentro de una ventana (<dialog> en la «capa superior») el calendario tiene que vivir dentro de ella; si no, quedaría detrás
const host = ref<HTMLElement | "body">("body");

const start = parseISO(props.modelValue) ?? parseISO(todayISO())!;
const shown = ref({ year: start.year, month: start.month });
const grid = computed(() => monthGrid(shown.value.year, shown.value.month));
const title = computed(() => monthLabel(shown.value.year, shown.value.month, locale.value));
const weekdays = computed(() => weekdayLabels(locale.value));
const today = computed(() => todayISO());
const display = computed(() => formatDisplay(props.modelValue, locale.value));

function place() {
  const rect = trigger.value!.getBoundingClientRect();
  const width = Math.min(320, window.innerWidth - 16);
  const left = Math.max(8, Math.min(rect.left, window.innerWidth - width - 8));
  style.value =
    rect.bottom + 430 > window.innerHeight && rect.top > 430
      ? { bottom: `${window.innerHeight - rect.top + 6}px`, left: `${left}px`, width: `${width}px` }
      : { top: `${rect.bottom + 6}px`, left: `${left}px`, width: `${width}px` };
}

function onOutside(event: Event) {
  const target = event.target as Node;
  if (!panel.value?.contains(target) && !trigger.value?.contains(target)) close();
}
function onKey(event: KeyboardEvent) {
  if (event.key === "Escape") {
    event.stopPropagation(); // cierra el calendario, no la ventana que lo contiene
    close();
    trigger.value?.focus();
  }
}

async function toggle() {
  if (open.value) return close();
  const current = parseISO(props.modelValue);
  if (current) shown.value = { year: current.year, month: current.month };
  host.value = (trigger.value!.closest("dialog") as HTMLElement | null) ?? "body";
  place();
  open.value = true;
  document.addEventListener("pointerdown", onOutside, true);
  document.addEventListener("keydown", onKey, true);
  window.addEventListener("resize", place); // un cambio de tamaño (barra del navegador móvil) recoloca, no cierra
  await nextTick();
  panel.value?.querySelector<HTMLButtonElement>("[data-selected=true], [data-today=true], [data-day]")?.focus();
}
function close() {
  open.value = false;
  document.removeEventListener("pointerdown", onOutside, true);
  document.removeEventListener("keydown", onKey, true);
  window.removeEventListener("resize", place);
}
function pick(iso: string) {
  touched();
  emit("update:modelValue", iso);
  close();
  trigger.value?.focus();
}
function clear() {
  pick("");
}
function go(delta: number) {
  shown.value = shiftMonth(shown.value.year, shown.value.month, delta);
}
onBeforeUnmount(close);
</script>

<template>
  <div class="space-y-1.5">
    <label :for="id" class="block font-display text-sm font-semibold">{{ label }}</label>
    <button
      :id="id"
      ref="trigger"
      type="button"
      class="flex h-11 w-full items-center justify-between gap-2 rounded-lg border border-line-strong bg-surface px-3 text-left text-sm focus-visible:border-2 focus-visible:border-edge focus-visible:shadow-hard-pop"
      :class="[shownError ? 'border-danger' : '', display ? 'text-ink' : 'text-ink-3']"
      aria-haspopup="dialog"
      :aria-expanded="open"
      :aria-invalid="!!shownError"
      data-testid="date-trigger"
      @click="toggle"
    >
      <span class="truncate">{{ display || _("Choose a date") }}</span>
      <Icon name="calendar" class="text-ink-2" />
    </button>
    <p v-if="shownError" class="text-sm text-danger" role="alert">{{ shownError }}</p>

    <Teleport :to="host">
      <Transition enter-active-class="transition duration-150 ease-out motion-reduce:transition-none" enter-from-class="scale-95 opacity-0" leave-active-class="transition duration-100 motion-reduce:transition-none" leave-to-class="opacity-0">
        <div v-if="open" ref="panel" role="dialog" :aria-label="label" class="fixed z-[80] origin-top rounded-xl border-2 border-edge bg-surface p-3 shadow-hard-lg" :style="style" data-testid="date-panel">
          <div class="mb-2 flex items-center justify-between gap-2">
            <button type="button" class="inline-flex h-11 w-11 items-center justify-center rounded-lg border-2 border-transparent hover:border-edge md:h-9 md:w-9" :aria-label="_('Previous month')" :title="_('Previous month')" data-testid="date-prev" @click="go(-1)"><Icon name="chevron-left" /></button>
            <p class="font-display text-sm font-bold capitalize" aria-live="polite">{{ title }}</p>
            <button type="button" class="inline-flex h-11 w-11 items-center justify-center rounded-lg border-2 border-transparent hover:border-edge md:h-9 md:w-9" :aria-label="_('Next month')" :title="_('Next month')" data-testid="date-next" @click="go(1)"><Icon name="chevron-right" /></button>
          </div>
          <div class="grid grid-cols-7 gap-1 text-center text-[11px] font-semibold uppercase text-ink-3" aria-hidden="true">
            <span v-for="day in weekdays" :key="day">{{ day.slice(0, 2) }}</span>
          </div>
          <div class="mt-1 grid grid-cols-7 gap-1" role="grid">
            <button
              v-for="cell in grid"
              :key="cell.iso"
              type="button"
              class="inline-flex h-10 items-center justify-center rounded-lg border-2 text-sm font-medium transition-colors md:h-9"
              :class="[
                cell.iso === modelValue ? 'border-edge bg-brand font-bold text-brand-ink shadow-hard-sm' : 'border-transparent hover:bg-sunken',
                !cell.inMonth ? 'text-ink-3' : 'text-ink',
                cell.iso === today && cell.iso !== modelValue ? '!border-pop' : '',
              ]"
              :aria-label="formatDisplay(cell.iso, locale)"
              :aria-pressed="cell.iso === modelValue"
              :data-day="cell.iso"
              :data-selected="cell.iso === modelValue"
              :data-today="cell.iso === today"
              @click="pick(cell.iso)"
            >
              {{ cell.day }}
            </button>
          </div>
          <div class="mt-3 flex justify-between gap-2 border-t border-line pt-2">
            <button type="button" class="h-10 rounded-lg px-3 text-sm font-semibold text-ink-2 hover:bg-sunken hover:text-ink" data-testid="date-clear" @click="clear">{{ _("Clear") }}</button>
            <button type="button" class="h-10 rounded-lg px-3 text-sm font-semibold text-pop hover:bg-sunken" data-testid="date-today" @click="pick(today)">{{ _("Today") }}</button>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>
