<script setup lang="ts">
// Etiqueta de categoría: píldora pastel con borde; el texto siempre lleva el nombre (el color no basta).
defineProps<{ color?: string }>();
</script>

<template>
  <span
    class="inline-flex items-center rounded-full border-[1.5px] border-edge px-2.5 py-0.5 font-display text-xs font-semibold text-sticker-ink"
    :style="{ backgroundColor: color || '#DADDE0' }"
  >
    <slot />
  </span>
</template>
