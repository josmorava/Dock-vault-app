<script setup lang="ts">
import { router } from "@inertiajs/vue3";
import { computed, reactive } from "vue";
import AdminActivityRow from "../../Components/Admin/ActivityRow.vue";
import AppButton from "../../Components/Ui/AppButton.vue";
import AppCard from "../../Components/Ui/AppCard.vue";
import AppInput from "../../Components/Ui/AppInput.vue";
import AppPager from "../../Components/Ui/AppPager.vue";
import AppSelect from "../../Components/Ui/AppSelect.vue";
import BackLink from "../../Components/Ui/BackLink.vue";
import EmptyState from "../../Components/Ui/EmptyState.vue";
import Icon from "../../Components/Ui/Icon.vue";
import { _ } from "../../gettext";
import AppLayout from "../../Layouts/AppLayout.vue";
import type { AdminEntry } from "../../types";
import { activeFilters, toQuery, type ActivityFilters } from "../../utils/adminFilters";

// Registro de actividad de todas las cuentas, con filtros y exportación a CSV.
const props = defineProps<{
  rows: AdminEntry[];
  total: number;
  page: number;
  pages: number;
  filters: ActivityFilters;
  actions: { code: string; label: string }[];
  users: { id: string; label: string }[];
}>();
const form = reactive<ActivityFilters>({ ...props.filters });

const userOptions = computed(() => [{ value: "", label: _("All accounts") }, ...props.users.map((u) => ({ value: u.id, label: u.label }))]);
const actionOptions = computed(() => [{ value: "", label: _("All actions") }, ...props.actions.map((a) => ({ value: a.code, label: a.label }))]);
const statusOptions = computed(() => [
  { value: "", label: _("Any status") },
  { value: "ok", label: _("OK") },
  { value: "failed", label: _("Failed") },
  { value: "security", label: _("Security") },
]);
const filtered = computed(() => activeFilters(form) > 0);
const csvUrl = computed(() => `/admin-panel/activity.csv${toQuery(form) ? `?${toQuery(form)}` : ""}`);

function apply(page = 1) {
  router.get("/admin-panel/activity", { ...Object.fromEntries(new URLSearchParams(toQuery(form))), ...(page > 1 ? { page } : {}) }, { preserveState: true, preserveScroll: page > 1, replace: true });
}
function clear() {
  Object.assign(form, { user: "", action: "", status: "", from: "", to: "", q: "" });
  apply();
}
</script>

<template>
  <AppLayout>
    <BackLink href="/admin-panel/" :label="_('Back to Administration')" />
    <h1 class="mb-1 font-display text-3xl font-bold tracking-tight md:text-4xl">{{ $_("Activity of all accounts") }}</h1>
    <p class="mb-5 text-sm text-ink-2">{{ $_("Shows who did what and when. For privacy it never shows the title of a document or note, only its type. Entries older than 180 days are removed.") }}</p>

    <AppCard class="mb-4">
      <form class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3" role="search" novalidate data-testid="activity-filters" @submit.prevent="apply()">
        <AppSelect v-model="form.user" :label="$_('Account')" :options="userOptions" />
        <AppSelect v-model="form.action" :label="$_('Action')" :options="actionOptions" />
        <AppSelect v-model="form.status" :label="$_('Status')" :options="statusOptions" />
        <AppInput v-model="form.from" type="date" :label="$_('From')" />
        <AppInput v-model="form.to" type="date" :label="$_('To')" />
        <AppInput v-model="form.q" :label="$_('Search name, email or IP')" autocomplete="off" />
        <div class="flex flex-wrap gap-2 sm:col-span-2 lg:col-span-3">
          <AppButton type="submit" variant="primary" data-testid="apply-filters"><Icon name="search" />{{ $_("Apply") }}</AppButton>
          <AppButton v-if="filtered" data-testid="clear-filters" @click="clear">{{ $_("Clear filters") }}</AppButton>
          <AppButton :href="csvUrl" external class="sm:ml-auto" data-testid="export-csv"><Icon name="download" />{{ $_("Export CSV") }}</AppButton>
        </div>
      </form>
    </AppCard>

    <AppCard data-testid="admin-activity">
      <p class="mb-2 text-sm text-ink-2" data-testid="activity-total">{{ total }} {{ $_("entries") }}</p>
      <EmptyState v-if="!rows.length" kind="activity" :title="$_('No activity matches these filters.')" />
      <ol v-else class="divide-y divide-line"><AdminActivityRow v-for="entry in rows" :key="entry.id" :entry="entry" /></ol>
      <AppPager :model-value="page" :total="total" :size="25" @update:model-value="apply" />
    </AppCard>
  </AppLayout>
</template>
