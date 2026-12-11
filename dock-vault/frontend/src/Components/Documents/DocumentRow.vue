<script setup lang="ts">
import { Link, usePage } from "@inertiajs/vue3";
import { computed } from "vue";
import { _ } from "../../gettext";
import type { DocumentItem, PageProps } from "../../types";
import { formatBytes, formatDate } from "../../utils/format";
import AppSticker from "../Ui/AppSticker.vue";
import Icon from "../Ui/Icon.vue";
import ActionMenu from "../Ui/ActionMenu.vue";
import SelectBox from "../Ui/SelectBox.vue";
import { useDocumentMenu } from "../../composables/useDocumentMenu";
import ExpiryBadge from "./ExpiryBadge.vue";

// La misma información que la tarjeta, en una fila compacta (vista «lista»).
const props = defineProps<{ doc: DocumentItem; selecting?: boolean; selected?: boolean }>();
const emit = defineEmits<{ toggle: [shift: boolean]; trash: []; preview: [] }>();
const menu = useDocumentMenu(() => props.doc, () => emit("trash"), () => emit("preview"));
const locale = computed(() => usePage<PageProps>().props.locale);
const meta = computed(() => `${formatBytes(props.doc.file_size, locale.value)} · ${formatDate(props.doc.created_at, locale.value)}`);
</script>

<template>
  <article
    class="dv-row relative flex items-center gap-3 rounded-xl border bg-surface p-2.5 transition hover:-translate-x-0.5 hover:-translate-y-0.5 hover:border-edge hover:shadow-hard-lg hover:ring-1 hover:ring-edge motion-reduce:hover:translate-x-0 motion-reduce:hover:translate-y-0"
    :class="selected ? 'border-edge shadow-hard ring-2 ring-edge' : 'border-line'"
    :data-selected="selected ? 'true' : undefined"
    :data-doc-id="doc.id"
  >
    <SelectBox v-if="selecting" :checked="!!selected" />
    <!-- En la lista no se carga la miniatura (solo en la cuadrícula): un icono basta y la lista abre más rápido -->
    <div class="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-thumb text-ink-3" aria-hidden="true"><Icon name="file" /></div>
    <div class="min-w-0 flex-1">
      <h2 class="flex items-center gap-2 font-display text-base font-bold">
        <button v-if="selecting" type="button" class="block min-w-0 truncate text-left after:absolute after:inset-0 focus-visible:after:rounded-xl" :aria-pressed="!!selected" :title="doc.name" data-testid="select-doc" @click="emit('toggle', $event.shiftKey)">{{ doc.name }}</button>
        <Link v-else :href="`/documents/${doc.id}/`" class="block min-w-0 truncate after:absolute after:inset-0 focus-visible:after:rounded-xl" :title="doc.name">{{ doc.name }}</Link>
        <span v-if="doc.is_favorite" class="shrink-0"><Icon name="star" class="!h-4 !w-4 fill-fav stroke-edge" /><span class="sr-only">{{ _("Favorite") }}</span></span>
      </h2>
      <p class="text-xs text-ink-2"><span class="mr-1.5 rounded border border-edge px-1 font-display font-bold text-ink">{{ doc.extension }}</span><span v-if="doc.has_back" class="mr-1.5 inline-flex items-center gap-0.5 rounded border border-edge px-1 font-display font-bold text-ink" :title="_('Has a back side')"><Icon name="flip" class="!h-3 !w-3" />{{ _("2 sides") }}</span>{{ meta }}</p>
      <div class="mt-1.5 flex flex-wrap items-center gap-1.5">
        <AppSticker :color="doc.category.color">{{ doc.category.name }}</AppSticker>
        <ExpiryBadge v-if="doc.expiry_status && doc.expiration_date" :status="doc.expiry_status" :date="doc.expiration_date" />
      </div>
    </div>
    <ActionMenu v-if="!selecting" :items="menu.items.value" :label="_('Actions for this document')" @select="menu.run" />
  </article>
</template>
