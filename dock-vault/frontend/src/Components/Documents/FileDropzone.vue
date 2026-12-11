<script setup lang="ts">
import { computed, ref } from "vue";
import { _, interpolate } from "../../gettext";
import type { UploadLimits } from "../../types";
import { devLog } from "../../utils/devlog";
import { formatBytes } from "../../utils/format";
import { checkFile } from "../../utils/upload";
import Icon from "../Ui/Icon.vue";

// Zona para arrastrar y soltar (o elegir) un archivo. Hace las comprobaciones rápidas en el navegador
// (extensión y tamaño); el servidor repite todo y además mira el contenido real. Se usa al subir y al reemplazar.
const props = defineProps<{ file: File | null; limits: UploadLimits; error?: string; logAction: string; locale: string; disabled?: boolean }>();
const emit = defineEmits<{ select: [file: File] }>();

const dragging = ref(false);
const localError = ref("");
const input = ref<HTMLInputElement | null>(null);
const shownError = computed(() => localError.value || props.error);

function open() {
  if (!props.disabled) input.value?.click();
}

function choose(file: File | undefined) {
  if (!file || props.disabled) return;
  localError.value = "";
  const problem = checkFile(file, props.limits);
  if (problem) {
    localError.value =
      problem.code === "bad_extension"
        ? interpolate(_("File type not allowed. Allowed types: %(types)s."), { types: props.limits.extensions.join(", ") }, true)
        : interpolate(_("The file is too large (maximum %(max)s MB)."), { max: props.limits.max_mb }, true);
    devLog("warn", props.logAction, "archivo rechazado en el navegador", { causa: problem.code, archivo: file.name, size: formatBytes(file.size, "en-us"), max: `${props.limits.max_mb} MB` });
    return;
  }
  emit("select", file);
}

function onPick(event: Event) {
  const el = event.target as HTMLInputElement;
  choose(el.files?.[0]);
  el.value = ""; // permite elegir de nuevo el mismo archivo
}

function onDrop(event: DragEvent) {
  dragging.value = false;
  choose(event.dataTransfer?.files?.[0]);
}

defineExpose({
  clear: () => (localError.value = ""),
  setError: (message: string) => (localError.value = message),
});
</script>

<template>
  <div>
    <div
      class="flex cursor-pointer flex-col items-center gap-1 rounded-xl border-2 border-dashed px-4 py-6 text-center transition-colors"
      :class="[
        disabled ? 'cursor-not-allowed border-line bg-sunken opacity-50' : dragging ? 'border-edge bg-brand/30' : 'border-line-strong bg-sunken hover:border-edge',
        shownError ? 'border-danger' : '',
      ]"
      role="button"
      :tabindex="disabled ? -1 : 0"
      :aria-disabled="disabled || undefined"
      :aria-label="_('Choose a file')"
      @click="open"
      @keydown.enter.prevent="open"
      @keydown.space.prevent="open"
      @dragover.prevent="dragging = !disabled"
      @dragleave="dragging = false"
      @drop.prevent="onDrop"
    >
      <template v-if="file">
        <Icon name="file" class="!h-8 !w-8" />
        <p class="max-w-full truncate font-display text-sm font-bold">{{ file.name }}</p>
        <p class="text-xs text-ink-2">{{ formatBytes(file.size, locale) }} · {{ _("Click or drop another file to replace it") }}</p>
      </template>
      <template v-else>
        <Icon name="upload" class="!h-8 !w-8" />
        <p class="font-display text-sm font-bold">{{ _("Drop a file here or click to choose one") }}</p>
        <p class="text-xs text-ink-2">{{ limits.extensions.join(" ") }} · {{ _("Up to") }} {{ limits.max_mb }} MB</p>
      </template>
    </div>
    <input ref="input" type="file" class="hidden" :disabled="disabled" :accept="limits.extensions.join(',')" data-testid="file-input" @change="onPick" />
    <p v-if="shownError" class="mt-1.5 text-sm text-danger" role="alert">{{ shownError }}</p>
  </div>
</template>
