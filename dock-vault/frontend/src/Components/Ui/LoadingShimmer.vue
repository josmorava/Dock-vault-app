<script setup lang="ts">
import { _ } from "../../gettext";

// Estado de carga de un archivo: fondo con destello suave, anillo y texto. Va encima del contenedor (absolute).
defineProps<{ label?: string }>();
</script>

<template>
  <div class="dv-shimmer absolute inset-0 z-10 flex flex-col items-center justify-center gap-3 bg-thumb" role="status" data-testid="loading-preview">
    <span class="dv-ring h-9 w-9 rounded-full border-[3px] border-line-strong border-t-edge" aria-hidden="true"></span>
    <span class="text-sm font-medium text-ink-2">{{ label ?? _("Loading document…") }}</span>
  </div>
</template>
