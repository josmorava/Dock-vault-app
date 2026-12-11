<script setup lang="ts">
import { computed, ref } from "vue";
import { _ } from "../../gettext";
import { nextFlipAngle, showsBack } from "../../utils/upload";

// Foto con reverso (spec 02, paso 2.10): un toque, Enter/Espacio o deslizar a un lado la voltean como una tarjeta.
// El ángulo se comparte con la pantalla completa (v-model), así las dos muestran la misma cara.
// `interactive` falso: no reacciona a toques ni teclas (el visor de pantalla completa maneja sus propios gestos)
const props = withDefaults(defineProps<{ front: string; back: string; alt: string; imgClass?: string; hint?: boolean; interactive?: boolean }>(), { interactive: true });
const angle = defineModel<number>("angle", { default: 0 });
const emit = defineEmits<{ loaded: [] }>();

const flipped = computed(() => showsBack(angle.value));
const startX = ref<number | null>(null);

function turn(dx: number | null) {
  if (!props.interactive) return;
  angle.value = nextFlipAngle(angle.value, dx);
}

function onDown(event: PointerEvent) {
  if (props.interactive && event.button === 0) startX.value = event.clientX;
}

function onUp(event: PointerEvent) {
  if (startX.value === null) return;
  const dx = event.clientX - startX.value;
  startX.value = null;
  turn(dx);
}
</script>

<template>
  <div>
    <div
      class="flip select-none outline-none focus-visible:ring-2 focus-visible:ring-edge"
      :class="interactive ? 'cursor-pointer' : ''"
      :role="interactive ? 'button' : undefined"
      :tabindex="interactive ? 0 : undefined"
      :aria-pressed="interactive ? flipped : undefined"
      :aria-label="interactive ? (flipped ? _('Show the front') : _('Show the back')) : undefined"
      data-testid="flip"
      @pointerdown="onDown"
      @pointerup="onUp"
      @pointercancel="startX = null"
      @keydown.enter.prevent="turn(null)"
      @keydown.space.prevent="turn(null)"
    >
      <div class="flip-inner" :style="{ transform: `rotateY(${angle}deg)` }">
        <img :src="props.front" :alt="`${alt} · ${_('Front')}`" :class="imgClass" class="flip-face" draggable="false" @load="emit('loaded')" @error="emit('loaded')" />
        <img :src="props.back" :alt="`${alt} · ${_('Back')}`" :class="imgClass" class="flip-face flip-back" draggable="false" loading="lazy" />
      </div>
    </div>
    <p v-if="hint" class="pointer-events-none py-1.5 text-center text-[11px] text-ink-3 opacity-60" aria-hidden="true">
      {{ flipped ? _("Tap to see the front") : _("Tap to see the back") }}
    </p>
  </div>
</template>

<style scoped>
/* Volteo 3D: las dos caras ocupan el mismo sitio y la de atrás empieza girada 180°.
   `touch-action: pan-y` deja hacer scroll vertical y reserva el deslizamiento horizontal para el volteo. */
.flip {
  perspective: 1600px;
  touch-action: pan-y;
}
.flip-inner {
  position: relative;
  transform-style: preserve-3d;
  transition: transform 0.6s cubic-bezier(0.2, 0.7, 0.2, 1);
}
.flip-face {
  backface-visibility: hidden;
  -webkit-backface-visibility: hidden;
}
.flip-back {
  position: absolute;
  inset: 0;
  height: 100%;
  transform: rotateY(180deg);
}
@media (prefers-reduced-motion: reduce) {
  .flip-inner {
    transition: none;
  }
}
</style>
