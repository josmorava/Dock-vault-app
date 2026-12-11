<script setup lang="ts">
import Icon from "./Icon.vue";

// Casilla visual de la selección múltiple (decorativa: el control accesible es el botón o la etiqueta que la contiene).
// Al aparecer (se activó la selección) hace un «pop»; al marcarse, el check rebota y el recuadro se agranda un poco.
defineProps<{ checked: boolean }>();
</script>

<template>
  <span
    class="dv-pop-in flex h-6 w-6 shrink-0 items-center justify-center rounded-md border-2 border-edge transition-[background-color,transform,box-shadow] duration-150"
    :class="checked ? 'scale-110 bg-brand text-brand-ink shadow-hard-sm' : 'bg-surface'"
    aria-hidden="true"
    data-testid="select-box"
  >
    <Icon v-if="checked" name="check" class="dv-check-bounce !h-4 !w-4" />
  </span>
</template>
