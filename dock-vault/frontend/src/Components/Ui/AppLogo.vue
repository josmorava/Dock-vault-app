<script setup lang="ts">
// Logo de DocVault: documento con candado. Mismas formas que `src/assets/brand/logo.svg` (el icono de la pestaña);
// va en línea para que escale sin pedir otro archivo y para poder ponerle la sombra dura del estilo de la app.
// Los colores son los de la marca y no cambian con el tema.
</script>

<template>
  <svg viewBox="0 0 32 32" fill="none" aria-hidden="true" class="shrink-0 [filter:drop-shadow(2px_2px_0_rgb(var(--shadow)))]">
    <rect x="1" y="1" width="30" height="30" rx="7" fill="#FFE600" stroke="#181A1B" stroke-width="2" />
    <path d="M9.5 6.5h9l5 5V25.5h-14z" fill="#fff" stroke="#181A1B" stroke-width="2" stroke-linejoin="round" />
    <path d="M18.5 6.5v5h5" stroke="#181A1B" stroke-width="2" stroke-linejoin="round" />
    <path d="M17.2 18.2v-1.7a2.8 2.8 0 0 1 5.6 0v1.7" stroke="#181A1B" stroke-width="2" stroke-linecap="round" />
    <rect x="15.2" y="18.2" width="9.6" height="7.6" rx="1.6" fill="#181A1B" />
  </svg>
</template>
