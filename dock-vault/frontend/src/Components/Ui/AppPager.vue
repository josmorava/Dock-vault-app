<script setup lang="ts">
import { computed } from "vue";
import { _, interpolate } from "../../gettext";
import { pageCount } from "../../utils/pagination";
import AppButton from "./AppButton.vue";
import Icon from "./Icon.vue";

// Paginador: «Anterior · Página 2 de 7 · Siguiente». No se muestra si todo cabe en una página.
const props = defineProps<{ modelValue: number; total: number; size: number }>();
const emit = defineEmits<{ "update:modelValue": [page: number] }>();
const pages = computed(() => pageCount(props.total, props.size));
</script>

<template>
  <nav v-if="pages > 1" class="mt-3 flex items-center justify-between gap-2 border-t border-line pt-3" :aria-label="_('Pagination')" data-testid="pager">
    <AppButton :disabled="modelValue <= 1" :aria-label="_('Previous page')" :title="_('Previous page')" data-testid="pager-prev" @click="emit('update:modelValue', modelValue - 1)"><Icon name="chevron-left" /></AppButton>
    <p class="text-sm text-ink-2" aria-live="polite" data-testid="pager-status">{{ interpolate(_("Page %(page)s of %(pages)s"), { page: modelValue, pages }, true) }}</p>
    <AppButton :disabled="modelValue >= pages" :aria-label="_('Next page')" :title="_('Next page')" data-testid="pager-next" @click="emit('update:modelValue', modelValue + 1)"><Icon name="chevron-right" /></AppButton>
  </nav>
</template>
