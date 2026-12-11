<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, reactive, ref, watch } from "vue";
import { _ } from "../../gettext";
import { faceAngle, showsBack } from "../../utils/upload";
import { withViewTransition } from "../../utils/viewTransition";
import { clampPan, distance, doubleTap, fitForRotation, INITIAL_VIEW, nextRotation, zoomAt, type ViewState } from "../../utils/zoom";
import Icon from "../Ui/Icon.vue";
import DocumentFlip from "./DocumentFlip.vue";

// Pantalla completa del documento. Usa la de verdad del navegador cuando existe;
// donde no (Safari del iPhone solo la permite en vídeos) queda como una capa negra que cubre toda la ventana.
// Imagen: zoom con pellizco, rueda o doble toque, arrastre al ampliar, giro de 90°, miniaturas frente/reverso y barra
// de herramientas (descargar, compartir, cerrar). PDF: el visor del navegador.
const props = defineProps<{ kind: "image" | "pdf"; src: string; back?: string; title: string; download?: string; backDownload?: string }>();
const open = defineModel<boolean>({ default: false });
const angle = defineModel<number>("angle", { default: 0 });

const root = ref<HTMLElement | null>(null);
const stage = ref<HTMLElement | null>(null);
const closeButton = ref<HTMLButtonElement | null>(null);

// ── Zoom, arrastre y giro ──
const view = ref<ViewState>({ ...INITIAL_VIEW });
const gesturing = ref(false); // durante un gesto no se anima: la imagen sigue al dedo sin retraso
const pointers = reactive(new Map<number, { x: number; y: number }>());
let pinchStart: { dist: number; scale: number } | null = null;
let panStart: { x: number; y: number; vx: number; vy: number } | null = null;

const viewport = () => ({ width: stage.value?.clientWidth ?? window.innerWidth, height: stage.value?.clientHeight ?? window.innerHeight });
const centered = (event: { clientX: number; clientY: number }) => {
  const rect = stage.value!.getBoundingClientRect();
  return { x: event.clientX - rect.left - rect.width / 2, y: event.clientY - rect.top - rect.height / 2 };
};
const zoomed = computed(() => view.value.scale > 1);
const imageStyle = computed(() => {
  const fit = fitForRotation(view.value.rotation, viewport());
  return { transform: `translate(${view.value.x}px, ${view.value.y}px) scale(${view.value.scale * fit}) rotate(${view.value.rotation}deg)` };
});

function reset() {
  view.value = { ...INITIAL_VIEW };
}
function zoomBy(factor: number) {
  view.value = zoomAt(view.value, view.value.scale * factor, 0, 0, viewport());
}
function rotate() {
  view.value = { ...view.value, rotation: nextRotation(view.value.rotation), scale: 1, x: 0, y: 0 };
}

function onWheel(event: WheelEvent) {
  if (props.kind !== "image") return;
  event.preventDefault();
  const point = centered(event);
  view.value = zoomAt(view.value, view.value.scale * Math.exp(-event.deltaY * 0.0015), point.x, point.y, viewport());
}
function onDoubleClick(event: MouseEvent) {
  const point = centered(event);
  view.value = doubleTap(view.value, point.x, point.y, viewport());
}
function onPointerDown(event: PointerEvent) {
  if (props.kind !== "image" || (event.target as HTMLElement).closest("[data-viewer-ui]")) return;
  try {
    stage.value?.setPointerCapture?.(event.pointerId);
  } catch {
    /* el puntero ya terminó: se sigue con los eventos normales */
  }
  pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
  gesturing.value = true;
  if (pointers.size === 2) {
    const [a, b] = [...pointers.values()];
    pinchStart = { dist: distance(a!, b!), scale: view.value.scale };
    panStart = null;
  } else if (zoomed.value) {
    panStart = { x: event.clientX, y: event.clientY, vx: view.value.x, vy: view.value.y };
  }
}
function onPointerMove(event: PointerEvent) {
  if (!pointers.has(event.pointerId)) return;
  pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
  if (pointers.size === 2 && pinchStart) {
    const [a, b] = [...pointers.values()];
    const mid = centered({ clientX: (a!.x + b!.x) / 2, clientY: (a!.y + b!.y) / 2 });
    view.value = zoomAt(view.value, pinchStart.scale * (distance(a!, b!) / pinchStart.dist), mid.x, mid.y, viewport());
  } else if (panStart) {
    view.value = clampPan({ ...view.value, x: panStart.vx + event.clientX - panStart.x, y: panStart.vy + event.clientY - panStart.y }, viewport());
  }
}
function onPointerUp(event: PointerEvent) {
  pointers.delete(event.pointerId);
  pinchStart = null;
  if (pointers.size === 1 && zoomed.value) {
    const [rest] = [...pointers.values()];
    panStart = { x: rest!.x, y: rest!.y, vx: view.value.x, vy: view.value.y };
  } else {
    panStart = null;
  }
  if (pointers.size === 0) gesturing.value = false;
}

// ── Cara visible, descargar y compartir ──
const onBack = computed(() => showsBack(angle.value));
function showFace(wantBack: boolean) {
  angle.value = faceAngle(angle.value, wantBack);
}
const downloadHref = computed(() => (onBack.value && props.backDownload ? props.backDownload : props.download));
const canShare = typeof navigator !== "undefined" && typeof navigator.share === "function";
async function share() {
  const url = onBack.value && props.back ? props.back : props.src;
  try {
    const blob = await (await fetch(url, { credentials: "same-origin" })).blob();
    const file = new File([blob], `${props.title}.${blob.type.split("/")[1] || "jpg"}`, { type: blob.type });
    if (navigator.canShare?.({ files: [file] })) await navigator.share({ files: [file], title: props.title });
    else await navigator.share({ title: props.title, url: window.location.href });
  } catch {
    /* la persona canceló o el navegador no pudo compartir: no hay nada que avisar */
  }
}

// ── Abrir y cerrar ──
function close() {
  if (open.value) withViewTransition(() => {
      open.value = false;
    }); // vuelve a la vista previa con la misma transición
}
function onFullscreenChange() {
  if (!document.fullscreenElement && open.value) close(); // Esc o el gesto del sistema
}
function onKey(event: KeyboardEvent) {
  if (event.key === "Escape") close();
  else if (props.kind !== "image") return;
  else if (event.key === "+" || event.key === "=") zoomBy(1.4);
  else if (event.key === "-") zoomBy(1 / 1.4);
  else if (event.key === "0") reset();
  else if (event.key.toLowerCase() === "r") rotate();
}

watch(open, async (isOpen) => {
  if (isOpen) {
    reset();
    await nextTick();
    closeButton.value?.focus();
    document.addEventListener("keydown", onKey);
    document.addEventListener("fullscreenchange", onFullscreenChange);
    root.value?.requestFullscreen?.().catch(() => undefined);
  } else {
    document.removeEventListener("keydown", onKey);
    document.removeEventListener("fullscreenchange", onFullscreenChange);
    if (document.fullscreenElement) document.exitFullscreen().catch(() => undefined);
  }
});
watch(angle, reset); // al voltear, la otra cara empieza ajustada

onBeforeUnmount(() => {
  document.removeEventListener("keydown", onKey);
  document.removeEventListener("fullscreenchange", onFullscreenChange);
});

const tool = "inline-flex h-11 w-11 items-center justify-center rounded-full border-2 border-white/70 bg-black/60 text-white hover:bg-black/80 focus-visible:outline focus-visible:outline-2 focus-visible:outline-white";
</script>

<template>
  <Teleport to="body">
    <div
      v-if="open"
      ref="root"
      class="fixed inset-0 z-[70] flex items-center justify-center overflow-hidden bg-black"
      :style="kind === 'image' ? { viewTransitionName: 'doc-preview' } : undefined"
      role="dialog"
      aria-modal="true"
      :aria-label="props.title"
      data-testid="fullscreen"
    >
      <!-- PDF: franja propia arriba para que la barra del visor no se pise con la del lector de PDF del navegador -->
      <iframe v-if="kind === 'pdf'" :src="src" :title="title" class="h-full w-full border-0 bg-white pt-[calc(4.25rem+env(safe-area-inset-top))]" />
      <div
        v-else
        ref="stage"
        class="flex h-full w-full touch-none select-none items-center justify-center"
        :class="zoomed ? 'cursor-grab active:cursor-grabbing' : 'cursor-zoom-in'"
        data-testid="viewer-stage"
        @wheel="onWheel"
        @dblclick="onDoubleClick"
        @pointerdown="onPointerDown"
        @pointermove="onPointerMove"
        @pointerup="onPointerUp"
        @pointercancel="onPointerUp"
      >
        <div class="origin-center will-change-transform" :class="gesturing ? '' : 'transition-transform duration-200 motion-reduce:transition-none'" :style="imageStyle" data-testid="viewer-image">
          <DocumentFlip v-if="back" v-model:angle="angle" :front="src" :back="back" :alt="title" :interactive="false" img-class="h-[100dvh] w-screen object-contain" />
          <img v-else :src="src" :alt="title" class="h-[100dvh] w-screen object-contain" draggable="false" />
        </div>
      </div>

      <!-- Barra de herramientas (arriba): título y acciones -->
      <div class="absolute inset-x-0 top-0 flex items-start justify-between gap-2 p-3 pt-[calc(0.75rem+env(safe-area-inset-top))]" :class="kind === 'pdf' ? 'bg-black' : 'bg-gradient-to-b from-black/70 to-transparent'" data-viewer-ui data-testid="viewer-toolbar">
        <p class="min-w-0 truncate pt-2 font-display text-sm font-semibold text-white">{{ title }}</p>
        <div class="flex shrink-0 flex-wrap justify-end gap-2">
          <template v-if="kind === 'image'">
            <button type="button" :class="tool" :aria-label="_('Zoom out')" :title="_('Zoom out')" :disabled="!zoomed" class="disabled:opacity-40" data-testid="viewer-zoom-out" @click="zoomBy(1 / 1.4)"><Icon name="zoom-out" /></button>
            <button type="button" :class="tool" :aria-label="_('Zoom in')" :title="_('Zoom in')" data-testid="viewer-zoom-in" @click="zoomBy(1.4)"><Icon name="zoom-in" /></button>
            <button type="button" :class="tool" :aria-label="_('Rotate')" :title="_('Rotate')" data-testid="viewer-rotate" @click="rotate"><Icon name="rotate" /></button>
          </template>
          <a v-if="downloadHref" :href="downloadHref" :class="tool" :aria-label="_('Download')" :title="_('Download')" data-testid="viewer-download"><Icon name="download" /></a>
          <button v-if="canShare && kind === 'image'" type="button" :class="tool" :aria-label="_('Share')" :title="_('Share')" data-testid="viewer-share" @click="share"><Icon name="share" /></button>
          <button ref="closeButton" type="button" :class="tool" :aria-label="_('Exit full screen')" :title="_('Exit full screen')" data-testid="fullscreen-close" @click="close"><Icon name="close" /></button>
        </div>
      </div>

      <!-- Miniaturas de las dos caras (abajo) -->
      <div v-if="kind === 'image' && back" class="absolute inset-x-0 bottom-0 flex justify-center gap-3 bg-gradient-to-t from-black/70 to-transparent p-3 pb-[calc(0.75rem+env(safe-area-inset-bottom))]" data-viewer-ui data-testid="viewer-faces">
        <button v-for="face in [{ id: 'front', back: false, src, label: _('Front') }, { id: 'back', back: true, src: back, label: _('Back') }]" :key="face.id" type="button" class="flex flex-col items-center gap-1 rounded-lg p-1 text-xs font-semibold text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-white" :aria-pressed="onBack === face.back" :data-testid="`viewer-face-${face.id}`" @click="showFace(face.back)">
          <img :src="face.src" alt="" class="h-14 w-20 rounded-md border-2 object-cover md:h-16 md:w-24" :class="onBack === face.back ? 'border-white' : 'border-white/30 opacity-70'" draggable="false" />
          {{ face.label }}
        </button>
      </div>
    </div>
  </Teleport>
</template>
