<script setup lang="ts">
import { Link, usePage } from "@inertiajs/vue3";
import { computed } from "vue";
import ExpiryBadge from "../../Components/Documents/ExpiryBadge.vue";
import AppButton from "../../Components/Ui/AppButton.vue";
import AppCard from "../../Components/Ui/AppCard.vue";
import Icon from "../../Components/Ui/Icon.vue";
import AppLayout from "../../Layouts/AppLayout.vue";
import { _, interpolate, n_ } from "../../gettext";
import type { ActivityItem, HomeDocument, HomeNote, PageProps } from "../../types";
import { percentUsed } from "../../utils/adminStats";
import { formatBytes, formatDateTime } from "../../utils/format";

// Inicio: lo que conviene mirar primero. Qué está por vencer, cuánto espacio queda y lo último que se guardó.
const props = defineProps<{
  counts: { documents: number; notes: number };
  storage: { bytes: number; plan_bytes: number };
  expiring: HomeDocument[];
  expiring_total: number;
  expiring_notes: HomeNote[];
  expiring_notes_total: number;
  latest_documents: HomeDocument[];
  activity: ActivityItem[];
}>();
const page = usePage<PageProps>();
const locale = computed(() => page.props.locale);
const used = computed(() => percentUsed(props.storage.bytes, props.storage.plan_bytes));
const greeting = computed(() => (page.props.auth.user?.name ? interpolate(_("Hello, %(name)s"), { name: page.props.auth.user.name }, true) : _("Hello")));
const more = computed(() => props.expiring_total - props.expiring.length);
const daysText = (doc: HomeDocument) => {
  const days = doc.days_left ?? 0;
  if (days < 0) return _("Expired");
  if (days === 0) return _("Expires today");
  return interpolate(n_("Expires in %s day", "Expires in %s days", days), [days]);
};
</script>

<template>
  <AppLayout>
    <div class="mb-5 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="font-display text-3xl font-bold tracking-tight md:text-4xl">{{ greeting }}</h1>
        <p class="mt-1 text-sm text-ink-2">{{ interpolate(n_("%s document", "%s documents", counts.documents), [counts.documents]) }} · {{ interpolate(n_("%s note", "%s notes", counts.notes), [counts.notes]) }}</p>
      </div>
      <div class="flex flex-wrap gap-2">
        <AppButton href="/notes/?new=1"><Icon name="notes" />{{ _("New note") }}</AppButton>
        <AppButton variant="primary" href="/documents/?upload=1"><Icon name="plus" />{{ _("Upload document") }}</AppButton>
      </div>
    </div>

    <div class="space-y-4">
      <AppCard v-if="expiring.length || expiring_notes.length" class="space-y-3" data-testid="expiring-tray">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="flex items-center gap-2 font-display text-lg font-bold"><Icon name="alert" class="text-danger" />{{ _("Expiring soon") }}</h2>
          <Link href="/documents/?expiring=1" class="text-sm font-semibold text-ink-2 underline-offset-2 hover:text-ink hover:underline" data-testid="see-expiring">{{ _("See all") }}<template v-if="more > 0"> ({{ expiring_total }})</template></Link>
        </div>
        <ul class="divide-y divide-line">
          <li v-for="doc in expiring" :key="doc.id" data-testid="expiring-item">
            <Link :href="`/documents/${doc.id}/`" class="flex min-h-11 flex-wrap items-center justify-between gap-x-3 gap-y-1 py-2 hover:text-ink">
              <span class="min-w-0 truncate font-display font-semibold">{{ doc.name }}</span>
              <ExpiryBadge v-if="doc.expiration_date && doc.expiry_status" :status="doc.expiry_status" :date="doc.expiration_date" :aria-label="daysText(doc)" />
            </Link>
          </li>
          <li v-for="note in expiring_notes" :key="note.id" data-testid="expiring-note">
            <Link :href="`/notes/?open=${note.id}`" class="flex min-h-11 flex-wrap items-center justify-between gap-x-3 gap-y-1 py-2 hover:text-ink">
              <span class="flex min-w-0 items-center gap-2"><Icon name="notes" class="!h-4 !w-4 shrink-0 text-ink-3" /><span class="truncate font-display font-semibold">{{ note.title }}</span></span>
              <ExpiryBadge v-if="note.expiry_status" :status="note.expiry_status" :date="note.due_date" />
            </Link>
          </li>
        </ul>
      </AppCard>

      <div class="grid gap-4 lg:grid-cols-3">
        <AppCard class="space-y-3 lg:col-span-1" data-testid="home-storage">
          <h2 class="font-display text-lg font-bold">{{ _("Space used") }}</h2>
          <p class="font-display text-3xl font-bold">{{ formatBytes(storage.bytes, locale) }}</p>
          <div class="h-3 overflow-hidden rounded-full border-2 border-edge bg-sunken" role="progressbar" :aria-valuenow="used" aria-valuemin="0" aria-valuemax="100" :aria-label="_('Space used')">
            <div class="h-full bg-brand" :class="used >= 90 ? '!bg-danger' : ''" :style="{ width: `${used}%` }" />
          </div>
          <p class="text-xs text-ink-3">{{ used }}% {{ interpolate(_("of %(plan)s"), { plan: formatBytes(storage.plan_bytes, locale) }, true) }}</p>
        </AppCard>

        <AppCard class="space-y-3 lg:col-span-2" data-testid="latest-documents">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <h2 class="font-display text-lg font-bold">{{ _("Latest documents") }}</h2>
            <Link href="/documents/" class="text-sm font-semibold text-ink-2 underline-offset-2 hover:text-ink hover:underline">{{ _("See all") }}</Link>
          </div>
          <p v-if="!latest_documents.length" class="py-4 text-sm text-ink-2">{{ _("You do not have any documents yet.") }}</p>
          <ul v-else class="divide-y divide-line">
            <li v-for="doc in latest_documents" :key="doc.id">
              <Link :href="`/documents/${doc.id}/`" class="flex min-h-11 items-center justify-between gap-3 py-2 hover:text-ink">
                <span class="flex min-w-0 items-center gap-2"><span class="h-2.5 w-2.5 shrink-0 rounded-full border border-edge" :style="{ backgroundColor: doc.category.color }" aria-hidden="true" /><span class="truncate font-display font-semibold">{{ doc.name }}</span></span>
                <span class="hidden shrink-0 text-xs text-ink-3 sm:inline">{{ doc.category.name }}</span>
              </Link>
            </li>
          </ul>
        </AppCard>
      </div>

      <AppCard v-if="activity.length" class="space-y-2" data-testid="home-activity">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="font-display text-lg font-bold">{{ _("Recent activity") }}</h2>
          <Link href="/settings?tab=activity" class="text-sm font-semibold text-ink-2 underline-offset-2 hover:text-ink hover:underline">{{ _("See all") }}</Link>
        </div>
        <ul class="divide-y divide-line text-sm">
          <li v-for="entry in activity" :key="entry.id" class="flex flex-wrap items-center justify-between gap-x-3 gap-y-0.5 py-2">
            <span class="min-w-0 truncate"><span class="font-semibold">{{ entry.label }}</span><template v-if="entry.target"> · {{ entry.target }}</template></span>
            <time class="shrink-0 text-xs text-ink-3" :datetime="entry.at">{{ formatDateTime(entry.at, locale) }}</time>
          </li>
        </ul>
      </AppCard>
    </div>
  </AppLayout>
</template>
