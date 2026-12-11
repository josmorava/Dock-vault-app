<script setup lang="ts">
import { Link, usePage } from "@inertiajs/vue3";
import { computed } from "vue";
import { _, interpolate, n_ } from "../gettext";
import type { PageProps } from "../types";
import Icon from "./Ui/Icon.vue";

// La campana de la cabecera: lleva a `/reminders/` y muestra cuántos avisos quedan pendientes.
const page = usePage<PageProps>();
const count = computed(() => page.props.reminders_count ?? 0);
const badge = computed(() => (count.value > 99 ? "99+" : String(count.value)));
const active = computed(() => page.url.startsWith("/reminders"));
const label = computed(() =>
  count.value ? interpolate(n_("Notices: %s pending", "Notices: %s pending", count.value), [count.value]) : _("Notices"),
);
</script>

<template>
  <Link
    href="/reminders/"
    class="relative flex h-11 w-11 items-center justify-center md:h-10 md:w-10 rounded-lg border-2 border-edge shadow-hard-sm"
    :class="active ? 'bg-brand text-brand-ink' : 'bg-surface text-ink'"
    :aria-label="label"
    :title="label"
    data-testid="reminder-bell"
  >
    <Icon name="bell" />
    <span
      v-if="count"
      class="absolute -right-2 -top-2 flex h-5 min-w-5 items-center justify-center rounded-full border-2 border-edge bg-pop px-1 font-display text-[11px] font-bold leading-none text-pop-ink"
      aria-hidden="true"
      data-testid="reminder-badge"
      >{{ badge }}</span
    >
  </Link>
</template>
