<script setup lang="ts">
import { router, usePage } from "@inertiajs/vue3";
import { _ } from "../gettext";
import type { PageProps } from "../types";

const page = usePage<PageProps>();

// El servidor guarda el idioma (cookie y perfil) y responde pidiendo recargar la página completa,
// así el catálogo de traducciones del frontend cambia de idioma. Se le dice a qué página volver: algunas
// (los enlaces compartidos) no envían «referer» y, sin esto, se acabaría en el inicio.
function choose(code: string) {
  if (code !== page.props.locale) router.post("/i18n/language", { language: code, next: window.location.pathname + window.location.search });
}
</script>

<template>
  <div class="flex gap-1.5" role="group" :aria-label="_('Language')">
    <button
      v-for="language in page.props.languages"
      :key="language.code"
      type="button"
      class="flex h-11 w-11 items-center justify-center md:h-10 md:w-10 rounded-lg border-2 border-edge font-display text-xs font-bold shadow-hard-sm"
      :class="language.code === page.props.locale ? 'bg-brand text-brand-ink' : 'bg-surface text-ink'"
      :aria-pressed="language.code === page.props.locale"
      :title="language.name"
      @click="choose(language.code)"
    >
      {{ language.code.slice(0, 2).toUpperCase() }}
    </button>
  </div>
</template>
