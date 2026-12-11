<script setup lang="ts">
import { usePage } from "@inertiajs/vue3";
import { computed } from "vue";
import { _ } from "../../gettext";
import type { AdminEntry, PageProps } from "../../types";
import { formatDateTime } from "../../utils/format";

// Una acción del registro global: quién, qué (solo el tipo de objeto), cuándo, desde dónde y cómo salió.
const props = defineProps<{ entry: AdminEntry }>();
const locale = computed(() => usePage<PageProps>().props.locale);
const status = computed(
  () =>
    ({
      ok: { label: _("OK"), classes: "bg-sunken" },
      failed: { label: _("Failed"), classes: "bg-danger text-white" },
      security: { label: _("Security"), classes: "bg-pop text-pop-ink" },
    })[props.entry.status],
);
</script>

<template>
  <li class="flex flex-wrap items-center gap-x-3 gap-y-1 py-2.5 text-sm" data-testid="admin-entry" :data-status="entry.status">
    <span class="shrink-0 rounded-full border-[1.5px] border-edge px-2 py-0.5 font-display text-xs font-semibold" :class="status.classes">{{ status.label }}</span>
    <div class="min-w-0 flex-1 basis-60">
      <p class="truncate"><span class="font-semibold">{{ entry.user }}</span> · {{ entry.label }}<template v-if="entry.kind"> ({{ entry.kind }})</template></p>
      <p class="truncate text-xs text-ink-3">
        <time :datetime="entry.at">{{ formatDateTime(entry.at, locale) }}</time><template v-if="entry.device"> · {{ entry.device }}</template><template v-if="entry.ip"> · {{ entry.ip }}</template>
      </p>
    </div>
  </li>
</template>
