<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from "vue";
import { _ } from "../../gettext";
import { hasFiles } from "../../utils/dragFiles";
import Icon from "../Ui/Icon.vue";

// Soltar un archivo en cualquier parte de la ventana abre «Subir documento» con él ya elegido. Si ya hay una ventana
// abierta, se deja a su propia zona de soltar.
const emit = defineEmits<{ drop: [file: File] }>();
const over = ref(false);
let depth = 0; // dragenter/dragleave se disparan también en los hijos: se cuenta para saber cuándo se sale de verdad

const blocked = () => document.querySelector("dialog[open]") !== null;

function enter(event: DragEvent) {
  if (!hasFiles(event.dataTransfer) || blocked()) return;
  depth += 1;
  over.value = true;
}
function leave() {
  depth = Math.max(0, depth - 1);
  if (depth === 0) over.value = false;
}
function overEvent(event: DragEvent) {
  if (hasFiles(event.dataTransfer) && !blocked()) event.preventDefault();
}
function drop(event: DragEvent) {
  const file = event.dataTransfer?.files?.[0];
  depth = 0;
  over.value = false;
  if (!file || blocked() || !hasFiles(event.dataTransfer)) return;
  event.preventDefault();
  emit("drop", file);
}

onMounted(() => {
  window.addEventListener("dragenter", enter);
  window.addEventListener("dragleave", leave);
  window.addEventListener("dragover", overEvent);
  window.addEventListener("drop", drop);
});
onBeforeUnmount(() => {
  window.removeEventListener("dragenter", enter);
  window.removeEventListener("dragleave", leave);
  window.removeEventListener("dragover", overEvent);
  window.removeEventListener("drop", drop);
});
</script>

<template>
  <div v-if="over" class="pointer-events-none fixed inset-0 z-40 flex items-center justify-center bg-ink/40 p-6" aria-hidden="true" data-testid="window-drop">
    <div class="flex max-w-sm flex-col items-center gap-2 rounded-2xl border-2 border-dashed border-edge bg-surface px-8 py-10 text-center shadow-hard-xl">
      <Icon name="upload" class="!h-10 !w-10" />
      <p class="font-display text-lg font-bold">{{ _("Drop the file to upload it") }}</p>
    </div>
  </div>
</template>
