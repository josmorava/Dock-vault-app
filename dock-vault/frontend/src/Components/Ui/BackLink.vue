<script setup lang="ts">
import { Link } from "@inertiajs/vue3";
import { _ } from "../../gettext";
import Icon from "./Icon.vue";

// «← Volver a Documentos» (o al destino que se indique) arriba de las páginas que cuelgan de otra.
withDefaults(defineProps<{ href?: string; label?: string }>(), { href: "/documents/" });
</script>

<template>
  <Link :href="href" class="mb-4 inline-flex min-h-11 items-center gap-1.5 rounded-lg py-1 pr-2 text-sm font-medium text-ink-2 hover:text-ink md:min-h-0" data-testid="back-link">
    <Icon name="arrow-left" class="!h-4 !w-4" />{{ label ?? _("Back to Documents") }}
  </Link>
</template>
