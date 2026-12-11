<script setup lang="ts">
import { computed } from "vue";
import { _, interpolate } from "../../gettext";
import { clampPercent } from "../../utils/upload";
import AppButton from "./AppButton.vue";

// Progreso de una subida: barra, porcentaje y «Cancelar». Al llegar al 100 % el servidor todavía valida el archivo y
// crea la miniatura, así que el texto pasa a «Procesando…».
const props = defineProps<{ percentage: number }>();
const emit = defineEmits<{ cancel: [] }>();
const pct = computed(() => clampPercent(props.percentage));
const label = computed(() => (pct.value >= 100 ? _("Processing…") : interpolate(_("Uploading… %s%"), [pct.value])));
</script>

<template>
  <div class="space-y-1.5" data-testid="upload-progress">
    <div class="flex items-center justify-between gap-3 text-sm">
      <span class="font-display font-semibold" aria-live="polite">{{ label }}</span>
      <AppButton v-if="pct < 100" class="!h-8 !px-2.5 !text-xs" data-testid="upload-cancel" @click="emit('cancel')">{{ _("Cancel upload") }}</AppButton>
    </div>
    <div class="h-2.5 overflow-hidden rounded-full border border-edge bg-sunken" role="progressbar" :aria-valuenow="pct" aria-valuemin="0" aria-valuemax="100" :aria-label="label">
      <div class="h-full bg-brand transition-all duration-200 motion-reduce:transition-none" :class="pct >= 100 ? 'dv-pulse' : ''" :style="{ width: `${pct}%` }" />
    </div>
  </div>
</template>
