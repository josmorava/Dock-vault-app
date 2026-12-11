<script setup lang="ts">
import { _ } from "../../gettext";
import Icon from "./Icon.vue";

// Junto al botón «Guardar»: avisa de que hay cambios sin guardar (punto de color + texto) y, tras guardar, de que
// quedó guardado. La región «viva» existe siempre para que el lector de pantalla anuncie el cambio.
defineProps<{ dirty: boolean; saved?: boolean }>();
</script>

<template>
  <p class="inline-flex min-h-6 items-center gap-1.5 text-xs font-medium text-ink-2" aria-live="polite" data-testid="dirty-hint">
    <template v-if="dirty">
      <span class="h-2.5 w-2.5 rounded-full border border-edge bg-fav" aria-hidden="true"></span>{{ _("Unsaved changes") }}
    </template>
    <template v-else-if="saved">
      <Icon name="check" class="!h-3.5 !w-3.5 text-ok" />{{ _("Saved") }}
    </template>
  </p>
</template>
