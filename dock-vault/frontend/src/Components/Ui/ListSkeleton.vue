<script setup lang="ts">
import { _ } from "../../gettext";

// Esqueleto de la lista mientras llegan los resultados de un filtro o una búsqueda (con destello suave).
withDefaults(defineProps<{ view?: "grid" | "list" | "notes"; count?: number }>(), { view: "grid", count: 6 });
</script>

<template>
  <div role="status" aria-busy="true" data-testid="list-skeleton">
    <span class="sr-only">{{ _("Loading…") }}</span>
    <div v-if="view !== 'list'" class="grid gap-4 sm:grid-cols-2 xl:grid-cols-3" aria-hidden="true">
      <div v-for="n in count" :key="n" class="dv-shimmer overflow-hidden rounded-xl border border-line bg-surface">
        <div v-if="view === 'grid'" class="aspect-[4/3] bg-sunken"></div>
        <div class="space-y-2.5 p-4" :class="view === 'notes' ? 'min-h-32' : ''">
          <div class="h-4 w-2/3 rounded bg-sunken"></div>
          <div class="h-3 w-1/3 rounded bg-sunken"></div>
          <div v-if="view === 'notes'" class="h-3 w-5/6 rounded bg-sunken"></div>
        </div>
      </div>
    </div>
    <div v-else class="space-y-2.5" aria-hidden="true">
      <div v-for="n in count" :key="n" class="dv-shimmer flex items-center gap-3 rounded-xl border border-line bg-surface p-2.5">
        <div class="h-14 w-14 shrink-0 rounded-lg bg-sunken"></div>
        <div class="flex-1 space-y-2"><div class="h-4 w-1/2 rounded bg-sunken"></div><div class="h-3 w-1/4 rounded bg-sunken"></div></div>
      </div>
    </div>
  </div>
</template>
