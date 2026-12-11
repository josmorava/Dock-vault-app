<script setup lang="ts">
// Estado vacío con ilustración propia (trazo `edge`, rellenos de la paleta: sirve en claro y oscuro). El botón de
// acción, si lo hay, va en el slot.
defineProps<{ kind: "documents" | "notes" | "trash" | "activity" | "search"; title: string; text?: string }>();
</script>

<template>
  <div class="flex flex-col items-center px-4 py-12 text-center" data-testid="empty-state" :data-kind="kind">
    <svg viewBox="0 0 160 120" class="h-28 w-40 text-edge" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <ellipse cx="80" cy="108" rx="46" ry="6" class="fill-sunken stroke-none" />
      <template v-if="kind === 'documents'">
        <path d="M52 20h40l20 20v62H52z" class="fill-surface" />
        <path d="M92 20v20h20" class="fill-brand" />
        <path d="M62 56h40M62 68h40M62 80h26" />
        <circle cx="116" cy="88" r="14" class="fill-pop stroke-edge" />
        <path d="M110 88l4 4 8-8" class="stroke-pop-ink" />
      </template>
      <template v-else-if="kind === 'notes'">
        <path d="M44 24h64v66H44z" class="fill-brand" transform="rotate(-4 76 57)" />
        <path d="M54 44h40M54 56h40M54 68h24" transform="rotate(-4 76 57)" />
        <path d="M104 96l-6-6 22-34 6 6z" class="fill-pop" />
        <path d="M98 90l-2 8 8-2" class="fill-surface" />
      </template>
      <template v-else-if="kind === 'trash'">
        <path d="M46 40h68l-6 62H52z" class="fill-surface" />
        <path d="M40 40h80M64 40v-8h32v8M68 54v36M80 54v36M92 54v36" />
        <path d="M118 22l8 8M126 22l-8 8" class="stroke-pop" />
      </template>
      <template v-else-if="kind === 'activity'">
        <circle cx="80" cy="58" r="34" class="fill-surface" />
        <path d="M80 36v22l14 9" />
        <circle cx="80" cy="58" r="3" class="fill-brand" />
        <path d="M120 30l6-6M128 44h8" class="stroke-pop" />
      </template>
      <template v-else>
        <circle cx="72" cy="52" r="26" class="fill-surface" />
        <path d="M91 71l22 22" stroke-width="6" />
        <path d="M60 52h24M72 40v24" class="stroke-pop" transform="rotate(45 72 52)" />
      </template>
    </svg>
    <p class="mt-3 font-display text-lg font-semibold">{{ title }}</p>
    <p v-if="text" class="mt-1 max-w-sm text-sm text-ink-2">{{ text }}</p>
    <div v-if="$slots.default" class="mt-5"><slot /></div>
  </div>
</template>
