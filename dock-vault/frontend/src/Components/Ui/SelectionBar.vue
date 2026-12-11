<script setup lang="ts">
import { computed } from "vue";
import { _, interpolate, n_ } from "../../gettext";
import AppButton from "./AppButton.vue";

// Barra de acciones de la selección múltiple: fija abajo (sobre la barra del móvil), con el número elegido,
// «Seleccionar todos» y «Cancelar»; las acciones propias de cada pantalla van en el slot.
const props = defineProps<{ count: number; allSelected: boolean }>();
const emit = defineEmits<{ "toggle-all": []; cancel: [] }>();

const label = computed(() => interpolate(n_("%s selected", "%s selected", props.count), [props.count]));
</script>

<template>
  <div
    class="fixed inset-x-3 bottom-[calc(4.75rem+env(safe-area-inset-bottom))] z-30 flex flex-wrap items-center gap-x-3 gap-y-2 rounded-xl border-2 border-edge bg-surface p-3 shadow-hard-lg md:inset-x-auto md:bottom-6 md:left-[17rem] md:right-8"
    role="region"
    :aria-label="_('Selection')"
    data-testid="selection-bar"
  >
    <p class="mr-auto font-display text-sm font-bold" aria-live="polite" data-testid="selection-count">{{ label }}</p>
    <button type="button" class="text-sm font-semibold text-ink-2 underline-offset-2 hover:text-ink hover:underline" data-testid="select-all" @click="emit('toggle-all')">
      {{ allSelected ? _("Clear selection") : _("Select all") }}
    </button>
    <div class="flex w-full flex-wrap gap-2 sm:w-auto">
      <AppButton class="flex-1 sm:flex-none" data-testid="selection-cancel" @click="emit('cancel')">{{ _("Cancel") }}</AppButton>
      <slot />
    </div>
  </div>
</template>
