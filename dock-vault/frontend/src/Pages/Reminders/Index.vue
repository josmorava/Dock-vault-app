<script setup lang="ts">
import { Link, router, usePage } from "@inertiajs/vue3";
import { computed } from "vue";
import ExpiryBadge from "../../Components/Documents/ExpiryBadge.vue";
import BackLink from "../../Components/Ui/BackLink.vue";
import AppButton from "../../Components/Ui/AppButton.vue";
import AppCard from "../../Components/Ui/AppCard.vue";
import Icon from "../../Components/Ui/Icon.vue";
import { _ } from "../../gettext";
import AppLayout from "../../Layouts/AppLayout.vue";
import type { PageProps, ReminderItem } from "../../types";
import { formatDay } from "../../utils/format";
import { formatReminder } from "../../utils/notes";

// Página de avisos (spec 03 D10): recordatorios que llegaron, vencidos, por vencer (≤ 30 días) y próximos.
const props = defineProps<{
  reminders: ReminderItem[];
  expired: ReminderItem[];
  soon: ReminderItem[];
  upcoming: ReminderItem[];
}>();

const locale = computed(() => usePage<PageProps>().props.locale);
const empty = computed(() => !props.reminders.length && !props.expired.length && !props.soon.length && !props.upcoming.length);

const sections = computed(() => [
  { key: "reminders", title: _("Reminders"), hint: _("They already arrived. Mark them as done when you have dealt with them."), items: props.reminders },
  { key: "expired", title: _("Expired"), hint: _("Update the date once you renew it."), items: props.expired },
  { key: "soon", title: _("Expiring soon"), hint: _("In the next 30 days."), items: props.soon },
  { key: "upcoming", title: _("Upcoming reminders"), hint: "", items: props.upcoming },
]);

const kindLabel = (item: ReminderItem) => (item.kind === "note" ? _("Note") : _("Document"));
const when = (item: ReminderItem) => (item.remind_at ? formatReminder(item.remind_at, locale.value) : item.date ? formatDay(item.date, locale.value) : "");

function markSeen(item: ReminderItem) {
  router.post(`/reminders/notes/${item.id}/seen`, {}, { preserveScroll: true });
}

function markAll() {
  router.post("/reminders/seen", {}, { preserveScroll: true });
}
</script>

<template>
  <AppLayout>
    <BackLink />
    <div class="mb-5">
      <h1 class="font-display text-3xl font-bold tracking-tight md:text-4xl">{{ _("Notices") }}</h1>
      <p class="mt-1 text-sm text-ink-2">{{ _("Note reminders and the expiration dates of your notes and documents.") }}</p>
    </div>

    <AppCard v-if="empty" class="py-14 text-center" data-testid="reminders-empty">
      <Icon name="bell" class="mx-auto !h-10 !w-10 text-ink-3" />
      <p class="mt-3 font-display text-lg font-semibold">{{ _("You are up to date.") }}</p>
      <p class="mt-1 text-sm text-ink-2">{{ _("Add a due date or a reminder to a note, or an expiration date to a document, and it will show up here.") }}</p>
    </AppCard>

    <div v-else class="space-y-8">
      <section v-for="section in sections.filter((s) => s.items.length)" :key="section.key" :aria-labelledby="`section-${section.key}`" :data-testid="`section-${section.key}`">
        <div class="mb-3 flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 :id="`section-${section.key}`" class="font-display text-lg font-bold">
              {{ section.title }} <span class="text-ink-3">· {{ section.items.length }}</span>
            </h2>
            <p v-if="section.hint" class="text-sm text-ink-2">{{ section.hint }}</p>
          </div>
          <AppButton v-if="section.key === 'reminders' && section.items.length > 1" data-testid="reminders-seen-all" @click="markAll">
            <Icon name="check" />{{ _("Mark all as done") }}
          </AppButton>
        </div>

        <ul class="space-y-2">
          <li
            v-for="item in section.items"
            :key="`${item.kind}-${item.id}`"
            class="flex flex-wrap items-center gap-x-3 gap-y-2 rounded-xl border border-line bg-surface p-3 sm:flex-nowrap"
            data-testid="reminder-item"
          >
            <Icon :name="item.kind === 'note' ? 'notes' : 'documents'" class="shrink-0 text-ink-3" />
            <div class="min-w-0 flex-1 basis-48">
              <Link :href="item.url" class="block truncate font-display font-semibold hover:underline" :title="item.title">{{ item.title }}</Link>
              <p class="flex flex-wrap items-center gap-x-1 text-xs text-ink-2">
                <span>{{ kindLabel(item) }} ·</span>
                <Icon v-if="item.remind_at" name="bell" class="!h-3 !w-3" />
                <span>{{ when(item) }}</span>
              </p>
            </div>
            <ExpiryBadge v-if="item.date && section.key !== 'upcoming'" class="ml-8 sm:ml-0" :status="section.key === 'expired' ? 'expired' : 'soon'" :date="item.date" />
            <AppButton v-if="section.key === 'reminders'" class="w-full sm:w-auto" data-testid="reminder-seen" @click="markSeen(item)">
              <Icon name="check" />{{ _("Got it") }}
            </AppButton>
          </li>
        </ul>
      </section>
    </div>
  </AppLayout>
</template>
