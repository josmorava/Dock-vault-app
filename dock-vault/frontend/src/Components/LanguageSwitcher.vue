<script setup lang="ts">
import { router, usePage } from "@inertiajs/vue3";
import { _ } from "../gettext";
import type { PageProps } from "../types";

const page = usePage<PageProps>();

// El servidor guarda el idioma (cookie y perfil) y responde pidiendo recargar la página completa,
// así el catálogo de traducciones del frontend cambia de idioma.
function choose(code: string) {
  if (code !== page.props.locale) router.post("/i18n/language", { language: code });
}
</script>

<template>
  <div class="flex gap-1.5" role="group" :aria-label="_('Language')">
    <button
      v-for="language in page.props.languages"
      :key="language.code"
      type="button"
      class="flex h-10 w-10 items-center justify-center rounded-lg border-2 border-edge font-display text-xs font-bold shadow-hard-sm"
      :class="language.code === page.props.locale ? 'bg-brand text-brand-ink' : 'bg-surface text-ink'"
      :aria-pressed="language.code === page.props.locale"
      :title="language.name"
      @click="choose(language.code)"
    >
      {{ language.code.slice(0, 2).toUpperCase() }}
    </button>
  </div>
</template>
