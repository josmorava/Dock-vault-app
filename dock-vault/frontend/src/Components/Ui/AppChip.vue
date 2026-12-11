<script setup lang="ts">
import { _ } from "../../gettext";
import Icon from "./Icon.vue";

// Chip de etiqueta: con `removable` muestra la «x» para quitarla.
defineProps<{ removable?: boolean; color?: string }>();
const emit = defineEmits<{ remove: [] }>();
</script>

<template>
  <span class="inline-flex max-w-full items-center gap-1 rounded-full border border-line-strong bg-sunken py-0.5 pl-2.5 text-xs font-medium text-ink" :class="removable ? 'pr-1' : 'pr-2.5'">
    <span v-if="color" class="h-2.5 w-2.5 shrink-0 rounded-full border border-edge" :style="{ backgroundColor: color }" aria-hidden="true"></span>
    <span class="truncate"><slot /></span>
    <button v-if="removable" type="button" class="rounded-full p-0.5 text-ink-2 before:absolute before:-inset-2 before:content-[''] relative hover:bg-line hover:text-ink" :aria-label="_('Remove')" :title="_('Remove')" @click="emit('remove')">
      <Icon name="close" class="!h-3 !w-3" />
    </button>
  </span>
</template>
