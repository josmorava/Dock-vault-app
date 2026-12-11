<script setup lang="ts">
import { computed } from "vue";
import { _ } from "../../gettext";
import AppModal from "./AppModal.vue";

// Lista de atajos de teclado (tecla «?»).
const open = defineModel<boolean>({ required: true });
const rows = computed(() => [
  { keys: ["⌘/Ctrl", "K"], text: _("Open the command palette") },
  { keys: ["/"], text: _("Search") },
  { keys: ["U"], text: _("Upload a document") },
  { keys: ["N"], text: _("New note") },
  { keys: ["Space"], text: _("Quick preview of the document in focus") },
  { keys: ["←", "→"], text: _("Previous or next document in the quick preview") },
  { keys: ["?"], text: _("Show this list") },
  { keys: ["Esc"], text: _("Close a window") },
]);
</script>

<template>
  <AppModal v-model="open" :title="_('Keyboard shortcuts')">
    <ul class="divide-y divide-line" data-testid="shortcuts-help">
      <li v-for="row in rows" :key="row.text" class="flex items-center justify-between gap-4 py-2.5 text-sm">
        <span>{{ row.text }}</span>
        <span class="flex shrink-0 gap-1"><kbd v-for="key in row.keys" :key="key" class="rounded-md border-2 border-edge bg-sunken px-1.5 py-0.5 font-display text-xs font-bold">{{ key }}</kbd></span>
      </li>
    </ul>
    <p class="mt-3 text-xs text-ink-3">{{ _("Single keys only work when you are not typing in a field.") }}</p>
  </AppModal>
</template>
