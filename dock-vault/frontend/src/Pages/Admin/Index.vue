<script setup lang="ts">
import { Link, router, usePage } from "@inertiajs/vue3";
import { computed, ref } from "vue";
import AppButton from "../../Components/Ui/AppButton.vue";
import AppCard from "../../Components/Ui/AppCard.vue";
import AppInput from "../../Components/Ui/AppInput.vue";
import AppPager from "../../Components/Ui/AppPager.vue";
import AppSwitch from "../../Components/Ui/AppSwitch.vue";
import ActionMenu from "../../Components/Ui/ActionMenu.vue";
import ConfirmDialog from "../../Components/Ui/ConfirmDialog.vue";
import Icon from "../../Components/Ui/Icon.vue";
import AdminActivityRow from "../../Components/Admin/ActivityRow.vue";
import { _, interpolate } from "../../gettext";
import AppLayout from "../../Layouts/AppLayout.vue";
import type { AdminAccount, AdminEntry, AdminStats, PageProps } from "../../types";
import { formatBytes, formatDateTime } from "../../utils/format";
import { barHeight, percentUsed } from "../../utils/adminStats";

// Panel del administrador: cuentas, espacio y actividad. Muestra cuánto tiene cada cuenta, nunca qué.
const props = defineProps<{
  stats: AdminStats;
  accounts: AdminAccount[];
  accounts_total: number;
  accounts_page: number;
  accounts_pages: number;
  accounts_query: string;
  recent: AdminEntry[];
  signup: { server: boolean; paused: boolean; open: boolean };
}>();
const page = usePage<PageProps>();
const locale = computed(() => page.props.locale);
const query = ref(props.accounts_query);

const used = computed(() => percentUsed(props.stats.storage.bytes, props.stats.storage.plan_bytes));
const maxSignups = computed(() => Math.max(1, ...props.stats.signups.map((day) => day.count)));
const tiles = computed(() => [
  { id: "total", label: _("Accounts"), value: props.stats.accounts.total, icon: "users" as const },
  { id: "active", label: _("Active (30 days)"), value: props.stats.accounts.active_30d, icon: "check" as const },
  { id: "online", label: _("Online now"), value: props.stats.accounts.online_now, icon: "device" as const },
  { id: "new", label: _("New (7 days)"), value: props.stats.accounts.new_7d, icon: "plus" as const },
  { id: "docs", label: _("Documents"), value: props.stats.content.documents, icon: "documents" as const },
  { id: "notes", label: _("Notes"), value: props.stats.content.notes, icon: "notes" as const },
]);
const alerts = computed(() => [
  { id: "failed", label: _("Failed sign-ins (24 h)"), value: props.stats.security.failed_logins_24h, bad: props.stats.security.failed_logins_24h > 0 },
  { id: "unknown", label: _("“It was not me” reports (30 days)"), value: props.stats.security.unknown_device_reports_30d, bad: props.stats.security.unknown_device_reports_30d > 0 },
  { id: "unconfirmed", label: _("Email not confirmed"), value: props.stats.accounts.unconfirmed, bad: false },
  { id: "suspended", label: _("Suspended"), value: props.stats.accounts.suspended, bad: false },
  { id: "deleting", label: _("Pending deletion"), value: props.stats.accounts.pending_deletion, bad: false },
  { id: "links", label: _("Active share links"), value: props.stats.content.active_links, bad: false },
]);

function search() {
  router.get("/admin-panel/", { q: query.value || undefined }, { preserveState: true, replace: true });
}
function goTo(next: number) {
  router.get("/admin-panel/", { q: props.accounts_query || undefined, page: next }, { preserveScroll: true, preserveState: true });
}
const toggleSignup = () => router.put("/settings/signup", { paused: props.signup.open }, { preserveScroll: true });

type Kind = "suspend" | "reactivate" | "signout" | "two-factor" | "make-admin" | "remove-admin" | "delete" | "cancel-delete";
const pending = ref<{ kind: Kind; account: AdminAccount } | null>(null);
const busy = ref(false);

function menu(account: AdminAccount) {
  if (account.is_me) return [];
  return [
    account.is_active ? { id: "suspend", label: _("Suspend account"), icon: "lock" } : { id: "reactivate", label: _("Reactivate account"), icon: "lock-open" },
    { id: "signout", label: _("Sign out of all devices"), icon: "logout" },
    ...(account.two_factor ? [{ id: "two-factor", label: _("Turn off two-step verification"), icon: "key" }] : []),
    account.is_admin ? { id: "remove-admin", label: _("Remove administrator role"), icon: "shield" } : { id: "make-admin", label: _("Make administrator"), icon: "shield" },
    account.deletion_scheduled_at ? { id: "cancel-delete", label: _("Cancel deletion"), icon: "undo" } : { id: "delete", label: _("Schedule deletion"), icon: "trash", danger: true },
  ];
}

const titles: Record<Kind, () => string> = {
  suspend: () => _("Suspend this account?"),
  reactivate: () => _("Reactivate this account?"),
  signout: () => _("Sign out of all devices?"),
  "two-factor": () => _("Turn off two-step verification?"),
  "make-admin": () => _("Make administrator?"),
  "remove-admin": () => _("Remove administrator role?"),
  delete: () => _("Schedule the deletion?"),
  "cancel-delete": () => _("Cancel the deletion?"),
};
const labels: Record<Kind, () => string> = {
  suspend: () => _("Suspend"),
  reactivate: () => _("Reactivate"),
  signout: () => _("Sign out"),
  "two-factor": () => _("Turn off"),
  "make-admin": () => _("Make administrator"),
  "remove-admin": () => _("Remove role"),
  delete: () => _("Schedule deletion"),
  "cancel-delete": () => _("Cancel deletion"),
};
// Los textos van como cadenas literales para que se extraigan a los catálogos
const translated = (kind: Kind, email: string) =>
  interpolate(
    {
      suspend: _("%(email)s will be signed out and will not be able to sign in until you reactivate the account."),
      reactivate: _("%(email)s will be able to sign in again."),
      signout: _("%(email)s will have to sign in again on every device."),
      "two-factor": _("%(email)s will be able to sign in with just the password and will be signed out everywhere. Do it only if they lost their phone and recovery codes."),
      "make-admin": _("%(email)s will be able to manage accounts and see the activity of all accounts. They still cannot read anyone's documents."),
      "remove-admin": _("%(email)s will become a regular member."),
      delete: _("%(email)s will be signed out and the account and all its data will be deleted for good in 14 days, unless they sign in again before then."),
      "cancel-delete": _("%(email)s keeps the account."),
    }[kind],
    { email },
    true,
  );

function select(account: AdminAccount, id: string) {
  pending.value = { kind: id as Kind, account };
}

function run() {
  if (!pending.value) return;
  const { kind, account } = pending.value;
  const base = `/admin-panel/users/${account.id}`;
  const done = { preserveScroll: true, onFinish: () => ((busy.value = false), (pending.value = null)) };
  busy.value = true;
  if (kind === "suspend" || kind === "reactivate") router.put(`${base}/suspend`, { suspended: kind === "suspend" }, done);
  else if (kind === "make-admin" || kind === "remove-admin") router.put(`${base}/role`, { is_admin: kind === "make-admin" }, done);
  else if (kind === "signout") router.post(`${base}/signout`, {}, done);
  else if (kind === "two-factor") router.post(`${base}/two-factor`, {}, done);
  else if (kind === "delete") router.post(`${base}/removal`, {}, done);
  else router.delete(`${base}/removal`, done);
}
</script>

<template>
  <AppLayout>
    <div class="mb-5 flex flex-wrap items-center gap-3">
      <span class="flex h-11 w-11 items-center justify-center rounded-xl border-2 border-edge bg-pop text-pop-ink shadow-hard-sm"><Icon name="shield" /></span>
      <div>
        <h1 class="font-display text-3xl font-bold tracking-tight md:text-4xl">{{ $_("Administration") }}</h1>
        <p class="text-sm text-ink-2">{{ $_("Accounts, space and activity. You can see how much each account has, never what it contains.") }}</p>
      </div>
    </div>

    <div class="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6" data-testid="admin-tiles">
      <AppCard v-for="tile in tiles" :key="tile.id" class="!p-4" :data-testid="`tile-${tile.id}`">
        <div class="flex items-center gap-2 text-ink-3"><Icon :name="tile.icon" class="h-4 w-4" /><span class="text-xs font-medium">{{ tile.label }}</span></div>
        <p class="mt-1 font-display text-3xl font-bold">{{ tile.value }}</p>
      </AppCard>
    </div>

    <div class="mt-4 grid gap-4 lg:grid-cols-3">
      <AppCard class="space-y-3 lg:col-span-1" data-testid="storage-card">
        <h2 class="font-display text-lg font-bold">{{ $_("Space used") }}</h2>
        <p class="font-display text-3xl font-bold">{{ formatBytes(stats.storage.bytes, locale) }}</p>
        <div class="h-3 overflow-hidden rounded-full border-2 border-edge bg-sunken" role="progressbar" :aria-valuenow="used" aria-valuemin="0" aria-valuemax="100">
          <div class="h-full bg-brand transition-all" :class="used >= 90 ? '!bg-danger' : ''" :style="{ width: `${used}%` }" />
        </div>
        <p class="text-xs text-ink-3">{{ used }}% {{ interpolate(_("of the %(plan)s included in the storage plan. Includes items in the trash."), { plan: formatBytes(stats.storage.plan_bytes, locale) }, true) }}</p>
      </AppCard>

      <AppCard class="space-y-3 lg:col-span-1" data-testid="signups-card">
        <h2 class="font-display text-lg font-bold">{{ $_("New accounts (14 days)") }}</h2>
        <div class="flex h-20 items-end gap-1" aria-hidden="true">
          <div v-for="day in stats.signups" :key="day.day" class="flex-1 rounded-t border-2 border-b-0 border-edge bg-brand" :style="{ height: `${barHeight(day.count, maxSignups)}%` }" :title="`${day.day}: ${day.count}`" />
        </div>
        <div class="flex items-start justify-between gap-3 border-t border-line pt-3">
          <div class="min-w-0">
            <p class="font-display text-sm font-semibold">{{ $_("New sign-ups") }}</p>
            <p class="text-xs text-ink-2" data-testid="signup-status">
              <template v-if="!signup.server">{{ $_("Closed by the server configuration (ALLOW_SIGNUP). Turn it on there first.") }}</template>
              <template v-else-if="signup.paused">{{ $_("Paused: nobody can create an account right now.") }}</template>
              <template v-else>{{ $_("Open: anyone can create an account from the sign-in page.") }}</template>
            </p>
          </div>
          <AppSwitch :model-value="signup.open" :label="$_('Allow new sign-ups')" :disabled="!signup.server" data-testid="signup-switch" @update:model-value="toggleSignup" />
        </div>
      </AppCard>

      <AppCard class="space-y-2 lg:col-span-1" data-testid="alerts-card">
        <h2 class="font-display text-lg font-bold">{{ $_("Needs attention") }}</h2>
        <ul class="divide-y divide-line text-sm">
          <li v-for="item in alerts" :key="item.id" class="flex items-center justify-between gap-3 py-1.5" :data-testid="`alert-${item.id}`">
            <span class="text-ink-2">{{ item.label }}</span>
            <span class="rounded-full border-[1.5px] border-edge px-2 font-display text-xs font-bold" :class="item.bad ? 'bg-danger text-white' : 'bg-sunken'">{{ item.value }}</span>
          </li>
        </ul>
      </AppCard>
    </div>

    <AppCard class="mt-4" data-testid="recent-card">
      <div class="mb-2 flex flex-wrap items-center justify-between gap-2">
        <h2 class="font-display text-lg font-bold">{{ $_("Latest actions") }}</h2>
        <AppButton href="/admin-panel/activity" data-testid="see-all-activity"><Icon name="history" />{{ $_("See all activity") }}</AppButton>
      </div>
      <p v-if="!recent.length" class="py-4 text-sm text-ink-2">{{ $_("Nothing yet.") }}</p>
      <ol v-else class="divide-y divide-line"><AdminActivityRow v-for="entry in recent.slice(0, 5)" :key="entry.id" :entry="entry" /></ol>
    </AppCard>

    <AppCard class="mt-4" data-testid="accounts-card">
      <div class="mb-3 flex flex-wrap items-end justify-between gap-3">
        <h2 class="font-display text-lg font-bold">{{ $_("Accounts") }} <span class="text-sm font-medium text-ink-3">({{ accounts_total }})</span></h2>
        <form class="flex items-end gap-2" role="search" novalidate @submit.prevent="search">
          <AppInput v-model="query" :label="$_('Search by name or email')" autocomplete="off" />
          <AppButton type="submit" :aria-label="$_('Search')" :title="$_('Search')"><Icon name="search" /></AppButton>
        </form>
      </div>
      <ul class="divide-y divide-line" data-testid="accounts-list">
        <li v-for="account in accounts" :key="account.id" class="grid gap-x-4 gap-y-1 py-3 sm:grid-cols-[minmax(0,2fr)_minmax(0,3fr)_auto] sm:items-center" data-testid="account-row">
          <div class="min-w-0">
            <p class="flex flex-wrap items-center gap-1.5 font-display font-semibold">
              <span class="truncate">{{ account.name || account.email }}</span>
              <span v-if="account.is_admin" class="rounded-full border-[1.5px] border-edge bg-pop px-2 py-0.5 text-xs text-pop-ink">{{ $_("Admin") }}</span>
              <span v-if="account.is_me" class="rounded-full border-[1.5px] border-edge bg-sunken px-2 py-0.5 text-xs">{{ $_("You") }}</span>
              <span v-if="!account.is_active" class="rounded-full border-[1.5px] border-edge bg-danger px-2 py-0.5 text-xs text-white" data-testid="badge-suspended">{{ $_("Suspended") }}</span>
              <span v-if="!account.email_verified" class="rounded-full border-[1.5px] border-edge bg-sunken px-2 py-0.5 text-xs" data-testid="badge-unconfirmed">{{ $_("Unconfirmed") }}</span>
              <span v-if="account.deletion_scheduled_at" class="rounded-full border-[1.5px] border-edge bg-sunken px-2 py-0.5 text-xs text-danger" data-testid="badge-deleting">{{ $_("Being deleted") }}</span>
            </p>
            <p class="truncate text-xs text-ink-3">{{ account.email }}</p>
          </div>
          <dl class="grid grid-cols-3 gap-2 text-xs text-ink-2">
            <div><dt class="text-ink-3">{{ $_("Documents") }}</dt><dd class="font-semibold text-ink">{{ account.documents }}</dd></div>
            <div><dt class="text-ink-3">{{ $_("Space") }}</dt><dd class="font-semibold text-ink">{{ formatBytes(account.bytes, locale) }}</dd></div>
            <div><dt class="text-ink-3">{{ $_("Last sign-in") }}</dt><dd class="font-semibold text-ink">{{ account.last_login ? formatDateTime(account.last_login, locale) : "—" }}</dd></div>
          </dl>
          <div class="min-h-11 justify-self-end sm:w-11"><ActionMenu v-if="menu(account).length" :items="menu(account)" :label="interpolate(_('Actions for %(email)s'), { email: account.email }, true)" @select="select(account, $event)" /></div>
        </li>
      </ul>
      <AppPager :model-value="accounts_page" :total="accounts_total" :size="25" @update:model-value="goTo" />
    </AppCard>

    <ConfirmDialog
      :model-value="pending !== null"
      :title="pending ? titles[pending.kind]() : ''"
      :message="pending ? translated(pending.kind, pending.account.email) : ''"
      :confirm-label="pending ? labels[pending.kind]() : ''"
      :busy="busy"
      @update:model-value="!$event && (pending = null)"
      @confirm="run"
    />
    <Link href="/settings?tab=users" class="mt-4 inline-block text-sm font-medium text-ink-2 underline-offset-2 hover:text-ink hover:underline">{{ $_("Create a user or set a temporary password") }}</Link>
  </AppLayout>
</template>
