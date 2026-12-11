<script setup lang="ts">
import { Link } from "@inertiajs/vue3";
import { _ } from "../../gettext";
import Icon from "./Icon.vue";

// Migas de pan: «Documentos › Nombre». La última es la página actual (sin enlace). En pantallas pequeñas las anteriores
// son una sola fila con altura táctil; el nombre largo se corta con puntos suspensivos.
export interface Crumb {
  label: string;
  href?: string;
}
defineProps<{ items: Crumb[] }>();
const emit = defineEmits<{ navigate: [crumb: Crumb] }>();
</script>

<template>
  <nav :aria-label="_('Breadcrumb')" class="mb-4" data-testid="breadcrumbs">
    <ol class="flex min-w-0 flex-wrap items-center gap-x-1.5 text-sm font-medium text-ink-2">
      <li v-for="(crumb, index) in items" :key="index" class="flex min-w-0 items-center gap-1.5">
        <Icon v-if="index > 0" name="chevron-right" class="!h-4 !w-4 shrink-0 text-ink-3" aria-hidden="true" />
        <Link v-if="crumb.href && index < items.length - 1" :href="crumb.href" class="inline-flex min-h-11 items-center rounded-lg py-1 pr-1 hover:text-ink md:min-h-0" @click="emit('navigate', crumb)">{{ crumb.label }}</Link>
        <span v-else class="min-w-0 max-w-[60vw] truncate text-ink md:max-w-[28rem]" aria-current="page" :title="crumb.label">{{ crumb.label }}</span>
      </li>
    </ol>
  </nav>
</template>
