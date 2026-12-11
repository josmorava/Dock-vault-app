<script setup lang="ts">
import { Link } from "@inertiajs/vue3";
import { computed, nextTick, ref, watch } from "vue";
import { _, interpolate } from "../../gettext";
import type { DocumentItem } from "../../types";
import { previewKind, previewSrc, stepIndex } from "../../utils/quickPreview";
import Icon from "../Ui/Icon.vue";
import LoadingShimmer from "../Ui/LoadingShimmer.vue";

// Vista rápida de un documento de la lista sin salir de ella: Espacio la abre y la cierra, ← y → pasan al anterior y
// al siguiente de lo que ya está cargado. Sobre el elemento nativo <dialog> (foco atrapado y Esc los pone el navegador).
const props = defineProps<{ docs: DocumentItem[] }>();
const openId = defineModel<string | null>({ default: null });

const dialog = ref<HTMLDialogElement | null>(null);
const body = ref<HTMLElement | null>(null);
const loaded = ref(false);

const index = computed(() => props.docs.findIndex((d) => d.id === openId.value));
const doc = computed(() => (index.value >= 0 ? props.docs[index.value] : null));
const kind = computed(() => (doc.value ? previewKind(doc.value) : "none"));
const src = computed(() => (doc.value ? previewSrc(doc.value.id, kind.value) : ""));
const position = computed(() => interpolate(_("%s of %s"), [index.value + 1, props.docs.length]));
const hasPrev = computed(() => index.value > 0);
const hasNext = computed(() => index.value >= 0 && index.value < props.docs.length - 1);

watch(
  openId,
  async (id) => {
    await nextTick();
    const el = dialog.value;
    if (!el) return;
    if (id && !el.open) {
      el.showModal();
      body.value?.focus();
    }
    if (!id && el.open) el.close();
  },
  { immediate: true, flush: "post" },
);

// Cada documento nuevo parte «cargando»; se adelanta la imagen de los vecinos para que las flechas respondan al instante
watch(doc, (current) => {
  loaded.value = false;
  if (!current) return;
  for (const delta of [1, -1]) {
    const next = props.docs[stepIndex(index.value, delta, props.docs.length)];
    if (next && next.id !== current.id && previewKind(next) === "image") new Image().src = previewSrc(next.id, "image");
  }
});

function close() {
  openId.value = null;
}
function step(delta: number) {
  const next = props.docs[stepIndex(index.value, delta, props.docs.length)];
  if (next) openId.value = next.id;
}

function onKeydown(event: KeyboardEvent) {
  if (event.metaKey || event.ctrlKey || event.altKey) return;
  if (event.key === "ArrowRight") step(1);
  else if (event.key === "ArrowLeft") step(-1);
  else if (event.key === " " && (event.target === body.value || event.target === dialog.value)) close();
  else return;
  event.preventDefault();
}

// Esc cierra por el evento nativo; se sincroniza el estado para que la lista sepa que ya no hay vista abierta
function onClosed() {
  if (openId.value) openId.value = null;
}
function onBackdrop(event: MouseEvent) {
  if (event.target === dialog.value) close();
}
</script>

<template>
  <dialog
    ref="dialog"
    class="!m-auto flex h-[min(92vh,54rem)] w-[min(68rem,calc(100vw-1rem))] flex-col overflow-hidden rounded-xl border-2 border-edge bg-surface p-0 text-ink shadow-hard-xl backdrop:bg-ink/60 [&:not([open])]:hidden"
    :aria-label="doc ? interpolate(_('Quick preview: %s'), [doc.name]) : _('Quick preview')"
    data-testid="quick-preview"
    @close="onClosed"
    @click="onBackdrop"
    @keydown="onKeydown"
  >
    <template v-if="doc">
      <header class="flex items-center gap-3 border-b border-line px-4 py-2.5">
        <div class="min-w-0 flex-1">
          <h2 class="truncate font-display text-base font-bold" data-testid="quick-preview-title">{{ doc.name }}</h2>
          <p class="text-xs text-ink-2" aria-live="polite">{{ position }}</p>
        </div>
        <Link :href="`/documents/${doc.id}/`" class="inline-flex h-11 items-center gap-1.5 rounded-lg border-2 border-edge bg-surface px-3 font-display text-sm font-semibold shadow-hard-sm md:h-9" :title="_('Open')" data-testid="quick-preview-open">
          <Icon name="external" class="!h-4 !w-4" /><span class="hidden sm:inline">{{ _("Open") }}</span><span class="sr-only sm:hidden">{{ _("Open") }}</span>
        </Link>
        <button type="button" class="inline-flex h-11 w-11 items-center justify-center rounded-lg text-ink-2 hover:bg-sunken hover:text-ink md:h-9 md:w-9" :aria-label="_('Close')" :title="_('Close')" data-testid="quick-preview-close" @click="close">
          <Icon name="close" />
        </button>
      </header>

      <div ref="body" tabindex="-1" class="relative min-h-0 flex-1 bg-thumb outline-none" data-testid="quick-preview-body">
        <LoadingShimmer v-if="!loaded && kind !== 'none'" :label="_('Loading document…')" />
        <img v-if="kind === 'image' || kind === 'thumbnail'" :key="doc.id" :src="src" :alt="doc.name" class="absolute inset-0 h-full w-full object-contain" @load="loaded = true" @error="loaded = true" />
        <iframe v-else-if="kind === 'pdf'" :key="doc.id" :src="src" :title="doc.name" class="absolute inset-0 h-full w-full border-0 bg-surface" @load="loaded = true"></iframe>
        <div v-else class="absolute inset-0 flex flex-col items-center justify-center gap-2 px-6 text-center text-ink-2" data-testid="quick-preview-none">
          <Icon name="file" class="!h-12 !w-12" />
          <span class="font-display text-sm font-bold tracking-wide">{{ doc.extension }}</span>
          <span class="text-sm">{{ _("This file type has no preview. Open the document to download it.") }}</span>
        </div>

        <button v-if="hasPrev" type="button" class="absolute left-2 top-1/2 z-20 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-full border-2 border-edge bg-surface shadow-hard-sm" :aria-label="_('Previous document')" :title="_('Previous document')" data-testid="quick-preview-prev" @click="step(-1)">
          <Icon name="chevron-left" />
        </button>
        <button v-if="hasNext" type="button" class="absolute right-2 top-1/2 z-20 flex h-11 w-11 -translate-y-1/2 items-center justify-center rounded-full border-2 border-edge bg-surface shadow-hard-sm" :aria-label="_('Next document')" :title="_('Next document')" data-testid="quick-preview-next" @click="step(1)">
          <Icon name="chevron-right" />
        </button>
      </div>

      <footer class="hidden border-t border-line px-4 py-2 text-xs text-ink-2 md:block">{{ _("Space or Esc to close · ← → to browse") }}</footer>
    </template>
  </dialog>
</template>
