<script setup lang="ts">
import { nextTick, ref, watch } from "vue";
import { _ } from "../../gettext";
import Icon from "./Icon.vue";

// Ventana modal sobre el elemento nativo <dialog>: el navegador ya gestiona el foco atrapado, Esc y la capa de fondo.
const props = defineProps<{ modelValue: boolean; title: string; busy?: boolean }>();
const emit = defineEmits<{ "update:modelValue": [open: boolean] }>();
const dialog = ref<HTMLDialogElement | null>(null);

watch(
  () => props.modelValue,
  async (open) => {
    await nextTick();
    const el = dialog.value;
    if (!el) return;
    if (open && !el.open) el.showModal();
    if (!open && el.open) el.close();
  },
  { immediate: true, flush: "post" },
);

function requestClose() {
  if (!props.busy) emit("update:modelValue", false);
}

// Esc: evita cerrar a medias mientras se sube un archivo
function onCancel(event: Event) {
  event.preventDefault();
  requestClose();
}

// Un clic sobre la capa de fondo (el propio <dialog>, no su contenido) cierra la ventana
function onBackdrop(event: MouseEvent) {
  if (event.target === dialog.value) requestClose();
}
</script>

<template>
  <dialog
    ref="dialog"
    class="!m-auto max-h-[92vh] w-[min(34rem,calc(100vw-1.5rem))] overflow-y-auto rounded-xl border-2 border-edge bg-surface p-0 text-ink shadow-hard-xl backdrop:bg-ink/40"
    :aria-label="title"
    @cancel="onCancel"
    @click="onBackdrop"
  >
    <div v-if="modelValue" class="p-5 sm:p-6">
      <div class="mb-5 flex items-start justify-between gap-3">
        <h2 class="font-display text-xl font-bold tracking-tight">{{ title }}</h2>
        <button type="button" class="-mr-1 -mt-1 rounded-lg p-1.5 text-ink-2 hover:bg-sunken hover:text-ink disabled:opacity-50" :disabled="busy" :aria-label="_('Close')" :title="_('Close')" @click="requestClose">
          <Icon name="close" />
        </button>
      </div>
      <slot />
    </div>
  </dialog>
</template>
