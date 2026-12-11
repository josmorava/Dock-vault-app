<script setup lang="ts">
import { router, usePage } from "@inertiajs/vue3";
import { onBeforeUnmount, ref, watch } from "vue";
import { _ } from "../gettext";
import type { PageProps, UndoPayload } from "../types";
import { createDismissTimer, TOAST_MS } from "../utils/dismissTimer";
import Icon from "./Ui/Icon.vue";

// Notificación flotante (toast): compacta; abajo a la derecha en pantallas anchas y, en el móvil, justo encima de la
// barra de navegación (así no tapa la cabecera y queda al alcance del pulgar).
// Se cierra sola a los 7 s; con el ratón encima o el foco dentro se pausa para poder leerla.
interface Toast {
  id: number;
  kind: "success" | "error";
  message: string;
  undo?: UndoPayload;
}

const page = usePage<PageProps>();
const toast = ref<Toast | null>(null);
let counter = 0;
const hasFieldErrors = (errors: unknown) => Boolean(errors && Object.keys(errors as object).length);
const timer = createDismissTimer(TOAST_MS, () => (toast.value = null));

// Se vigila el objeto `flash` (no su texto): cada respuesta del servidor trae uno nuevo, así que el mismo aviso
// dos veces seguidas se vuelve a mostrar; las recargas parciales conservan el objeto y no repiten el aviso.
watch(
  () => page.props.flash,
  (flash) => {
    // Un error de validación ya se ve junto a cada campo: no se repite en un aviso
    const error = flash?.error && !hasFieldErrors(page.props.errors) ? flash.error : "";
    const message = error || flash?.success;
    if (!message) return; // una visita sin mensaje no quita el que se está mostrando
    toast.value = { id: ++counter, kind: error ? "error" : "success", message, undo: !error && flash?.undo ? flash.undo : undefined };
    timer.start();
  },
  { immediate: true },
);

// «Deshacer»: restaura lo que se acaba de mandar a la papelera y vuelve a la misma página (`reset`: las listas
// con «Cargar más» se reemplazan en vez de añadirse)
function undo() {
  const payload = toast.value?.undo;
  if (!payload) return;
  router.post("/trash/bulk", { action: "restore", items: payload.items }, {
    preserveScroll: true,
    // `reset` solo pediría las listas: se piden también el aviso, los contadores y los errores
    only: ["documents", "notes", "pagination", "filters", "tags", "categories", "reminders_count", "flash", "errors"],
    reset: ["documents", "notes"],
  });
  close();
}

function close() {
  timer.cancel();
  toast.value = null;
}

onBeforeUnmount(() => timer.cancel());

const paused = ref(false);
function pause() {
  paused.value = true;
  timer.pause();
}
function resume() {
  paused.value = false;
  timer.resume();
}
</script>

<template>
  <!-- La región «viva» existe siempre: así el lector de pantalla anuncia el aviso cuando aparece -->
  <div class="pointer-events-none fixed inset-x-3 bottom-[calc(4.75rem+env(safe-area-inset-bottom))] z-50 flex justify-center md:inset-x-auto md:bottom-6 md:right-6 md:justify-end" aria-live="polite" aria-atomic="true">
    <Transition
      enter-active-class="transition duration-300 ease-out motion-reduce:transition-none"
      leave-active-class="transition duration-200 ease-in motion-reduce:transition-none"
      enter-from-class="translate-y-3 opacity-0 md:translate-x-6 md:translate-y-0"
      leave-to-class="translate-y-2 opacity-0 md:translate-x-6 md:translate-y-0"
    >
      <div
        v-if="toast"
        :key="toast.id"
        :role="toast.kind === 'error' ? 'alert' : 'status'"
        data-testid="toast"
        :data-kind="toast.kind"
        class="pointer-events-auto relative w-full max-w-sm overflow-hidden rounded-xl border-2 border-edge bg-surface shadow-hard md:w-auto md:min-w-[18rem]"
        @mouseenter="pause"
        @mouseleave="resume"
        @focusin="pause"
        @focusout="resume"
      >
        <div class="flex items-center gap-3 py-2.5 pl-2.5 pr-2">
          <span
            class="flex h-8 w-8 shrink-0 items-center justify-center rounded-full border-2 border-edge"
            :class="toast.kind === 'success' ? 'bg-ok text-sticker-ink' : 'bg-danger text-canvas'"
          >
            <Icon :name="toast.kind === 'success' ? 'check' : 'alert'" class="!h-4 !w-4" />
          </span>
          <p class="min-w-0 flex-1 break-words text-sm font-medium text-ink">{{ toast.message }}</p>
          <button v-if="toast.undo" type="button" class="inline-flex h-9 shrink-0 items-center gap-1 rounded-lg border-2 border-edge bg-surface px-2.5 font-display text-xs font-bold shadow-hard-sm hover:-translate-y-0.5" data-testid="toast-undo" @click="undo">
            <Icon name="undo" class="!h-3.5 !w-3.5" />{{ _("Undo") }}
          </button>
          <button type="button" class="shrink-0 rounded-md p-1 text-ink-2 hover:bg-sunken hover:text-ink" :aria-label="_('Close')" :title="_('Close')" data-testid="toast-close" @click="close">
            <Icon name="close" class="!h-4 !w-4" />
          </button>
        </div>
        <!-- Barra que se vacía en 7 s; se detiene sola cuando la notificación está en pausa -->
        <div class="h-1 bg-sunken motion-reduce:hidden" aria-hidden="true">
          <div class="toast-progress h-full origin-left" :class="[toast.kind === 'success' ? 'bg-ok' : 'bg-danger', paused ? 'toast-paused' : '']" :style="{ animationDuration: `${TOAST_MS}ms` }" />
        </div>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.toast-progress {
  animation: toast-drain linear forwards;
}
.toast-paused {
  animation-play-state: paused;
}
@keyframes toast-drain {
  from {
    transform: scaleX(1);
  }
  to {
    transform: scaleX(0);
  }
}
</style>
