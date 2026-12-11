<script setup lang="ts">
import { Link, router, usePage } from "@inertiajs/vue3";
import { computed, nextTick, ref } from "vue";
import { _ } from "../../gettext";
import type { DocumentItem, PageProps } from "../../types";
import { formatBytes, formatDate } from "../../utils/format";
import AppSticker from "../Ui/AppSticker.vue";
import Icon from "../Ui/Icon.vue";
import ActionMenu from "../Ui/ActionMenu.vue";
import SelectBox from "../Ui/SelectBox.vue";
import { useDocumentMenu } from "../../composables/useDocumentMenu";
import { canAnimateTransitions, withViewTransition } from "../../utils/viewTransition";
import ExpiryBadge from "./ExpiryBadge.vue";

// `selecting`: modo selección múltiple (tocar la tarjeta la elige en vez de abrirla); `selected`: está elegida
const props = defineProps<{ doc: DocumentItem; selecting?: boolean; selected?: boolean }>();
const emit = defineEmits<{ toggle: [shift: boolean]; trash: []; preview: [] }>();
// La miniatura «vuela» hasta la vista previa del detalle (View Transition leve): se le pone el nombre compartido
// justo antes de navegar y se quita al terminar. Con Ctrl/⌘/Mayús o sin miniatura, el enlace va normal.
const shared = ref(false);
async function openWithTransition(event: MouseEvent) {
  if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  if (!props.doc.has_thumbnail || props.doc.file_type === "pdf" || !canAnimateTransitions()) return;
  event.preventDefault();
  shared.value = true;
  await nextTick();
  await withViewTransition(
    () =>
      new Promise<void>((resolve) => {
        router.visit(`/documents/${props.doc.id}/`, { onFinish: () => resolve() });
      }),
  );
  shared.value = false;
}
const menu = useDocumentMenu(() => props.doc, () => emit("trash"), () => emit("preview"));
const locale = computed(() => usePage<PageProps>().props.locale);
const PHOTO_EXTENSIONS = ["JPG", "JPEG", "PNG", "HEIC"];
const isPhoto = computed(() => PHOTO_EXTENSIONS.includes(props.doc.extension.toUpperCase()));
const meta = computed(() => `${formatBytes(props.doc.file_size, locale.value)} · ${formatDate(props.doc.created_at, locale.value)}`);
</script>

<template>
  <article
    class="relative overflow-hidden rounded-xl border bg-surface transition hover:-translate-x-0.5 hover:-translate-y-0.5 hover:border-edge hover:shadow-hard-lg hover:ring-1 hover:ring-edge motion-reduce:hover:translate-x-0 motion-reduce:hover:translate-y-0"
    :class="selected ? 'border-edge shadow-hard ring-2 ring-edge' : 'border-line'"
    :data-selected="selected ? 'true' : undefined"
    :data-doc-id="doc.id"
  >
    <div class="relative aspect-[4/3] overflow-hidden bg-thumb" :style="shared ? { viewTransitionName: 'doc-preview' } : undefined">
      <!-- La miniatura solo la ve su dueño con la sesión iniciada (ruta autenticada). Las fotos se recortan al centro;
           las hojas (PDF, Word, Excel) por arriba, para que se vea el principio del documento -->
      <img v-if="doc.has_thumbnail" :src="`/documents/${doc.id}/thumbnail`" alt="" loading="lazy" class="h-full w-full object-cover" :class="isPhoto ? 'object-center' : 'object-top'" />
      <div v-else class="flex h-full w-full flex-col items-center justify-center gap-2 text-ink-3" data-testid="no-preview">
        <Icon name="file" class="!h-10 !w-10" />
        <span class="font-display text-sm font-bold tracking-wide">{{ doc.extension }}</span>
      </div>
      <SelectBox v-if="selecting" :checked="!!selected" class="absolute left-2 top-2 z-10 !h-7 !w-7" />
      <span class="absolute top-2 flex items-center gap-1" :class="selecting ? 'left-11' : 'left-2'">
        <span class="rounded-md border-2 border-edge bg-surface px-1.5 py-0.5 font-display text-[11px] font-bold leading-none">{{ doc.extension }}</span>
        <!-- Tiene reverso: la foto se voltea en el detalle -->
        <span v-if="doc.has_back" class="inline-flex items-center gap-0.5 rounded-md border-2 border-edge bg-surface px-1 py-0.5 font-display text-[11px] font-bold leading-none" :title="_('Has a back side')" data-testid="has-back">
          <Icon name="flip" class="!h-3 !w-3" /><span class="sr-only md:not-sr-only">{{ _("2 sides") }}</span>
        </span>
      </span>
      <span v-if="doc.is_favorite" class="absolute right-2 top-2 md:right-2.5 md:top-2.5"><Icon name="star" class="!h-6 !w-6 fill-fav stroke-edge md:!h-8 md:!w-8" /><span class="sr-only">{{ _("Favorite") }}</span></span>
    </div>
    <div class="space-y-2 p-3">
      <h2 class="font-display text-base font-bold">
        <!-- Enlace extendido: todo el recuadro se puede pulsar y el lector de pantalla oye solo el nombre -->
        <!-- Modo selección: el mismo recuadro pulsable, pero elige en vez de abrir -->
        <button v-if="selecting" type="button" class="block w-full truncate text-left after:absolute after:inset-0 focus-visible:after:rounded-xl" :aria-pressed="!!selected" :title="doc.name" data-testid="select-doc" @click="emit('toggle', $event.shiftKey)">{{ doc.name }}</button>
        <Link v-else :href="`/documents/${doc.id}/`" class="block truncate after:absolute after:inset-0 focus-visible:after:rounded-xl" :title="doc.name" @click.capture="openWithTransition">{{ doc.name }}</Link>
      </h2>
      <p class="text-xs text-ink-2">{{ meta }}</p>
      <div class="flex flex-wrap items-center gap-1.5">
        <AppSticker :color="doc.category.color">{{ doc.category.name }}</AppSticker>
        <ExpiryBadge v-if="doc.expiry_status && doc.expiration_date" :status="doc.expiry_status" :date="doc.expiration_date" />
      </div>
    </div>
    <ActionMenu v-if="!selecting" class="absolute bottom-1.5 right-1.5" :items="menu.items.value" :label="_('Actions for this document')" @select="menu.run" />
  </article>
</template>
