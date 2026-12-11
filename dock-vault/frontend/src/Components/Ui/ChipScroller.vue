<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, onUpdated, ref } from "vue";
import { _ } from "../../gettext";
import { centeredScroll, scrollEdges, scrollStep } from "../../utils/scroll";
import Icon from "./Icon.vue";

// Fila de chips que se desliza en horizontal: sin barra de desplazamiento y con flechas a los lados
// (animadas) que solo aparecen cuando hay más chips en esa dirección. En móvil también se arrastra con el dedo.
defineProps<{ label: string }>();

const scroller = ref<HTMLElement | null>(null);
const canLeft = ref(false);
const canRight = ref(false);
let observer: ResizeObserver | undefined;

function update() {
  const el = scroller.value;
  if (!el) return;
  const edges = scrollEdges(el.scrollLeft, el.clientWidth, el.scrollWidth);
  canLeft.value = edges.left;
  canRight.value = edges.right;
}

function move(direction: -1 | 1) {
  const el = scroller.value;
  if (!el) return;
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  el.scrollBy({ left: direction * scrollStep(el.clientWidth), behavior: reduced ? "auto" : "smooth" });
}

// El chip activo (aria-pressed) queda a la vista al cargar, p. ej. una etiqueta de la derecha ya filtrada
function revealActive() {
  const el = scroller.value;
  const active = el?.querySelector<HTMLElement>('[aria-pressed="true"]:not([data-all])');
  if (!el || !active) return;
  el.scrollLeft = centeredScroll(active.offsetLeft, active.offsetWidth, el.clientWidth, el.scrollWidth);
}

onMounted(async () => {
  await nextTick();
  revealActive();
  update();
  observer = new ResizeObserver(update);
  if (scroller.value) observer.observe(scroller.value);
});
onUpdated(update);
onBeforeUnmount(() => observer?.disconnect());

const arrow =
  "absolute top-1/2 z-10 flex h-8 w-8 -translate-y-1/2 items-center justify-center rounded-full border-2 border-edge bg-surface text-ink shadow-hard-sm transition hover:bg-sunken active:scale-90 motion-reduce:transition-none motion-reduce:active:scale-100";
</script>

<template>
  <div class="relative -mx-4 md:mx-0">
    <div
      ref="scroller"
      role="group"
      :aria-label="label"
      class="relative flex gap-2 overflow-x-auto scroll-smooth px-4 pb-1 [scrollbar-width:none] md:px-0 [&::-webkit-scrollbar]:hidden"
      @scroll.passive="update"
    >
      <slot />
    </div>

    <!-- Degradado y flecha: se desvanecen y se deslizan al aparecer o desaparecer; no son parte del orden de tabulación (los chips ya se alcanzan con el teclado) -->
    <Transition enter-active-class="transition duration-200" leave-active-class="transition duration-150" enter-from-class="-translate-x-2 opacity-0" leave-to-class="-translate-x-2 opacity-0">
      <div v-if="canLeft" class="pointer-events-none absolute inset-y-0 left-0 z-10 w-14 bg-gradient-to-r from-canvas via-canvas/80 to-transparent md:-left-1">
        <button type="button" tabindex="-1" aria-hidden="true" :title="_('Scroll left')" data-testid="scroll-left" :class="arrow" class="pointer-events-auto left-1" @click="move(-1)">
          <Icon name="chevron-left" class="!h-4 !w-4" />
        </button>
      </div>
    </Transition>
    <Transition enter-active-class="transition duration-200" leave-active-class="transition duration-150" enter-from-class="translate-x-2 opacity-0" leave-to-class="translate-x-2 opacity-0">
      <div v-if="canRight" class="pointer-events-none absolute inset-y-0 right-0 z-10 w-14 bg-gradient-to-l from-canvas via-canvas/80 to-transparent md:-right-1">
        <button type="button" tabindex="-1" aria-hidden="true" :title="_('Scroll right')" data-testid="scroll-right" :class="arrow" class="pointer-events-auto right-1" @click="move(1)">
          <Icon name="chevron-right" class="!h-4 !w-4" />
        </button>
      </div>
    </Transition>
  </div>
</template>
