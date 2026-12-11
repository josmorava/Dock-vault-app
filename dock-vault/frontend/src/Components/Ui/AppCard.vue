<script setup lang="ts">
// Tarjeta en reposo: borde fino. Con `interactive`, al pasar el cursor se levanta con sombra dura.
defineProps<{ interactive?: boolean }>();
</script>

<template>
  <div
    class="dv-card rounded-xl border border-line bg-surface p-4"
    :class="interactive ? 'transition hover:-translate-x-0.5 hover:-translate-y-0.5 hover:border-edge hover:shadow-hard-lg hover:ring-1 hover:ring-edge motion-reduce:hover:translate-x-0 motion-reduce:hover:translate-y-0' : ''"
  >
    <slot />
  </div>
</template>
