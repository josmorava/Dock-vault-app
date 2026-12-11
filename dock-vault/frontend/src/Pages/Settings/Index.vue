<script setup lang="ts">
import { router, useForm, usePage } from "@inertiajs/vue3";
import { computed, ref, watch } from "vue";
import DirtyHint from "../../Components/Ui/DirtyHint.vue";
import BackLink from "../../Components/Ui/BackLink.vue";
import AppButton from "../../Components/Ui/AppButton.vue";
import AppCard from "../../Components/Ui/AppCard.vue";
import AppInput from "../../Components/Ui/AppInput.vue";
import AppSelect from "../../Components/Ui/AppSelect.vue";
import OrganizationTab from "../../Components/Documents/OrganizationTab.vue";
import ActivityTab from "../../Components/Settings/ActivityTab.vue";
import InstallAppCard from "../../Components/Settings/InstallAppCard.vue";
import DataTab from "../../Components/Settings/DataTab.vue";
import NotificationsTab from "../../Components/Settings/NotificationsTab.vue";
import SecurityExtras from "../../Components/Settings/SecurityExtras.vue";
import TwoFactorCard from "../../Components/Settings/TwoFactorCard.vue";
import AppSwitch from "../../Components/Ui/AppSwitch.vue";
import PasswordChecks from "../../Components/Ui/PasswordChecks.vue";
import AppModal from "../../Components/Ui/AppModal.vue";
import Icon from "../../Components/Ui/Icon.vue";
import { type Contrast, type Density, type FontSize, type Motion, useAppearance } from "../../composables/useAppearance";
import { resetThemeChoice, setThemeMode, type ThemeMode, useTheme } from "../../composables/useTheme";
import { _, interpolate } from "../../gettext";
import { email as validEmail, required, sameAs, strongPassword } from "../../utils/validation";
import { readTab, type SettingsTab, tabUrl } from "../../utils/settingsTab";
import AppLayout from "../../Layouts/AppLayout.vue";
import type { AccountInfo, ActivityItem, DeviceItem, OrgCategory, OrgMissingCategory, OrgTag, PageProps, TwoFactorInfo } from "../../types";

interface UserSummary {
  id: string;
  email: string;
  name: string;
  is_admin: boolean;
}

const props = defineProps<{
  users?: UserSummary[];
  /** Solo administradores: `server` = lo permite la configuración del servidor, `paused` = lo pausó un administrador. */
  signup?: { server: boolean; paused: boolean; open: boolean };
  org_categories: OrgCategory[];
  org_missing_categories: OrgMissingCategory[];
  org_tags: OrgTag[];
  sticker_colors: string[];
  pin_limit: number;
  push: { public_key: string; devices: number };
  account: AccountInfo;
  two_factor: TwoFactorInfo;
  devices: DeviceItem[];
  activity: ActivityItem[];
  /** TEMPORAL: el admin puede poner una contraseña temporal. Se oculta en producción. */
  admin_password_reset: boolean;
}>();

const page = usePage<PageProps>();
const user = computed(() => page.props.auth.user!);
const errors = computed(() => page.props.errors);

// La pestaña vive en la URL (`?tab=`): sobrevive a recargar y a guardar (el servidor vuelve a la misma URL)
const tab = ref<SettingsTab>(readTab(window.location.search));
if (tab.value === "users" && !user.value.is_admin) tab.value = "profile";

watch(tab, (value) => window.history.replaceState(window.history.state, "", tabUrl(window.location.href, value)));

const tabs = computed(() => [
  { id: "profile" as const, label: _("Profile") },
  { id: "organization" as const, label: _("Organization") },
  { id: "notifications" as const, label: _("Notifications") },
  { id: "security" as const, label: _("Security") },
  { id: "data" as const, label: _("Your data") },
  { id: "appearance" as const, label: _("Appearance") },
  { id: "activity" as const, label: _("Activity") },
  ...(user.value.is_admin ? [{ id: "users" as const, label: _("Users") }] : []),
]);

const languageOptions = computed(() => page.props.languages.map((l) => ({ value: l.code, label: l.name })));
// Solo claro u oscuro. Quien nunca ha elegido ve aquí el tema que tiene ahora (el del navegador)
const themeOptions = computed(() => [
  { value: "system", label: _("Automatic (follows your device)") },
  { value: "light", label: _("Light") },
  { value: "dark", label: _("Dark") },
]);

const { mode: currentTheme } = useTheme();
const appearance = useAppearance();
const fontOptions = computed<{ value: FontSize; label: string }[]>(() => [
  { value: "normal", label: _("Normal") },
  { value: "large", label: _("Large") },
  { value: "xlarge", label: _("Extra large") },
]);
const contrastOptions = computed<{ value: Contrast; label: string }[]>(() => [
  { value: "normal", label: _("Normal") },
  { value: "high", label: _("High") },
]);
const motionOptions = computed<{ value: Motion; label: string }[]>(() => [
  { value: "on", label: _("On") },
  { value: "off", label: _("Off") },
]);
const densityOptions = computed<{ value: Density; label: string }[]>(() => [
  { value: "comfortable", label: _("Comfortable") },
  { value: "compact", label: _("Compact") },
]);
const chipClass = (on: boolean) => [
  "inline-flex h-11 min-w-[5.5rem] items-center justify-center rounded-full px-4 font-display text-sm font-semibold transition-colors md:h-10",
  on ? "border-2 border-edge bg-pop text-pop-ink shadow-hard-sm" : "border border-line-strong bg-surface text-ink hover:border-edge",
];
const profile = useForm({
  name: user.value.name,
  language: user.value.language,
  theme: user.value.theme === "light" || user.value.theme === "dark" ? user.value.theme : "system",
});
// Si se cambia el tema con el botón de la barra, el selector lo refleja (así «Guardar» no lo deshace)
// (con «Automático» el botón de la barra sigue fijando claro/oscuro; el selector pasa a lo que se eligió ahí)
watch(currentTheme, (value) => {
  if (profile.theme !== "system") profile.theme = value;
});
function saveProfile() {
  profile.put("/settings/profile", {
    preserveScroll: true,
    onSuccess: () => {
      if (profile.theme === "system") resetThemeChoice();
      else setThemeMode(profile.theme as ThemeMode);
      profile.defaults();
    },
  });
}

const email = useForm({ email: user.value.email, current_password: "" });
function saveEmail() {
  email.put("/settings/email", { preserveScroll: true, onSuccess: () => email.defaults(), onFinish: () => email.reset("current_password") });
}

const password = useForm({ current_password: "", new_password: "", new_password_confirmation: "" });
function savePassword() {
  password.put("/settings/password", { preserveScroll: true, onSuccess: () => password.reset() });
}

const session = useForm({ session_timeout_minutes: String(user.value.session_timeout_minutes) });
function saveSession() {
  session.transform((data) => ({ session_timeout_minutes: Number(data.session_timeout_minutes) })).put("/settings/session", { preserveScroll: true, onSuccess: () => session.defaults() });
}

// TEMPORAL: contraseña temporal para otra cuenta. Ocultar antes de producción.
const resetting = ref<UserSummary | null>(null);
const resetForm = useForm({ password: "" });
const resetError = computed(() => (resetting.value ? errors.value[`reset_${resetting.value.id}.password`] : undefined));
function openReset(item: UserSummary) {
  resetForm.reset();
  resetForm.clearErrors();
  resetting.value = item;
}
function saveReset() {
  if (!resetting.value) return;
  resetForm.post(`/settings/users/${resetting.value.id}/password`, {
    preserveScroll: true,
    onSuccess: () => {
      if (!resetError.value) {
        resetting.value = null;
        resetForm.reset();
      }
    },
  });
}

/** Pausa el registro si está abierto, o lo reanuda si estaba pausado. */
function toggleSignup() {
  if (!props.signup) return;
  router.put("/settings/signup", { paused: props.signup.open }, { preserveScroll: true });
}

const newUser = useForm({ name: "", email: "", password: "" });
function createUser() {
  newUser.post("/settings/users", { preserveScroll: true, onSuccess: () => newUser.reset() });
}
</script>

<template>
  <AppLayout>
    <BackLink />
    <h1 class="mb-5 font-display text-3xl font-bold tracking-tight md:text-4xl">{{ $_("Settings") }}</h1>

    <div class="mb-5 flex flex-wrap gap-2" role="tablist">
      <button
        v-for="item in tabs"
        :key="item.id"
        type="button"
        role="tab"
        :aria-selected="tab === item.id"
        class="rounded-full border px-4 py-1.5 max-md:min-h-11 font-display text-sm font-semibold"
        :class="tab === item.id ? 'border-2 border-edge bg-pop px-[15px] text-pop-ink shadow-hard-sm' : 'border-line-strong bg-surface text-ink-2'"
        @click="tab = item.id"
      >
        {{ item.label }}
      </button>
    </div>

    <div v-if="tab === 'profile'" class="max-w-md space-y-4">
      <AppCard>
        <p class="text-sm text-ink-2">{{ $_("Signed in as") }}</p>
        <p class="font-display font-bold">{{ user.email }}</p>
      </AppCard>
      <AppCard>
        <form novalidate class="space-y-4" @submit.prevent="saveProfile">
          <AppInput v-model="profile.name" :label="$_('Name')" :hint="$_('We use it to greet you in emails.')" autocomplete="name" :error="errors.name" :rules="[required()]" required />
          <AppSelect v-model="profile.language" :label="$_('Language')" :options="languageOptions" :error="errors.language" />
          <AppSelect v-model="profile.theme" :label="$_('Theme')" :options="themeOptions" :error="errors.theme" />
          <div class="flex flex-wrap items-center gap-3">
            <AppButton type="submit" variant="primary" :disabled="profile.processing" :loading="profile.processing">{{ $_("Save") }}</AppButton>
            <DirtyHint :dirty="profile.isDirty" :saved="profile.recentlySuccessful" />
          </div>
        </form>
      </AppCard>
      <InstallAppCard />
    </div>

    <OrganizationTab v-else-if="tab === 'organization'" :categories="org_categories" :missing="org_missing_categories" :tags="org_tags" :colors="sticker_colors" :pin-limit="pin_limit" />

    <NotificationsTab v-else-if="tab === 'notifications'" :push="push" :account="account" />

    <DataTab v-else-if="tab === 'data'" :account="account" :errors="errors" :grace-days="14" />

    <div v-else-if="tab === 'security'" class="max-w-md space-y-4">
      <SecurityExtras :account="account" />
      <TwoFactorCard :info="two_factor" :errors="errors" />
      <AppCard>
        <form novalidate class="space-y-4" @submit.prevent="saveEmail">
          <h2 class="font-display text-lg font-bold">{{ $_("Change email") }}</h2>
          <AppInput v-model="email.email" type="email" :label="$_('New email')" autocomplete="email" :error="errors['email_change.email']" :rules="[required(), validEmail()]" required />
          <AppInput v-model="email.current_password" type="password" :label="$_('Current password')" autocomplete="current-password" :error="errors['email_change.current_password']" required />
          <div class="flex flex-wrap items-center gap-3">
            <AppButton type="submit" variant="primary" :disabled="email.processing" :loading="email.processing">{{ $_("Save") }}</AppButton>
            <DirtyHint :dirty="email.isDirty" :saved="email.recentlySuccessful" />
          </div>
        </form>
      </AppCard>
      <AppCard>
        <form novalidate class="space-y-4" @submit.prevent="savePassword">
          <h2 class="font-display text-lg font-bold">{{ $_("Change password") }}</h2>
          <AppInput v-model="password.current_password" type="password" :label="$_('Current password')" autocomplete="current-password" :error="errors['password_change.current_password']" required />
          <AppInput v-model="password.new_password" type="password" :label="$_('New password')" autocomplete="new-password" :error="errors['password_change.new_password']" :rules="[required(), strongPassword()]" required />
          <PasswordChecks :value="password.new_password" />
          <AppInput v-model="password.new_password_confirmation" type="password" :label="$_('Confirm new password')" autocomplete="new-password" :error="errors['password_change.new_password_confirmation']" :rules="[sameAs(() => password.new_password)]" required />
          <div class="flex flex-wrap items-center gap-3">
            <AppButton type="submit" variant="primary" :disabled="password.processing" :loading="password.processing">{{ $_("Save") }}</AppButton>
            <DirtyHint :dirty="password.isDirty" :saved="password.recentlySuccessful" />
          </div>
        </form>
      </AppCard>
      <AppCard>
        <form novalidate class="space-y-4" @submit.prevent="saveSession">
          <h2 class="font-display text-lg font-bold">{{ $_("Session") }}</h2>
          <AppInput v-model="session.session_timeout_minutes" type="number" :label="$_('Sign out after (minutes of inactivity)')" :error="errors['session.session_timeout_minutes']" required />
          <div class="flex flex-wrap items-center gap-3">
            <AppButton type="submit" variant="primary" :disabled="session.processing" :loading="session.processing">{{ $_("Save") }}</AppButton>
            <DirtyHint :dirty="session.isDirty" :saved="session.recentlySuccessful" />
          </div>
        </form>
      </AppCard>
    </div>

    <div v-else-if="tab === 'appearance'" class="max-w-md space-y-4" data-testid="appearance-tab">
      <AppCard class="space-y-5">
        <p class="text-sm text-ink-2">{{ $_("These preferences are saved in this browser only.") }}</p>
        <fieldset class="space-y-2">
          <legend class="font-display text-sm font-semibold">{{ $_("Font size") }}</legend>
          <div class="flex flex-wrap gap-2">
            <button v-for="option in fontOptions" :key="option.value" type="button" :class="chipClass(appearance.font.value === option.value)" :aria-pressed="appearance.font.value === option.value" :data-testid="`font-${option.value}`" @click="appearance.setFont(option.value)">{{ option.label }}</button>
          </div>
        </fieldset>
        <fieldset class="space-y-2">
          <legend class="font-display text-sm font-semibold">{{ $_("Contrast") }}</legend>
          <div class="flex flex-wrap gap-2">
            <button v-for="option in contrastOptions" :key="option.value" type="button" :class="chipClass(appearance.contrast.value === option.value)" :aria-pressed="appearance.contrast.value === option.value" :data-testid="`contrast-${option.value}`" @click="appearance.setContrast(option.value)">{{ option.label }}</button>
          </div>
        </fieldset>
        <fieldset class="space-y-2">
          <legend class="font-display text-sm font-semibold">{{ $_("Density") }}</legend>
          <div class="flex flex-wrap gap-2">
            <button v-for="option in densityOptions" :key="option.value" type="button" :class="chipClass(appearance.density.value === option.value)" :aria-pressed="appearance.density.value === option.value" :data-testid="`density-${option.value}`" @click="appearance.setDensity(option.value)">{{ option.label }}</button>
          </div>
          <p class="text-xs text-ink-3">{{ $_("Compact fits more on the screen: tighter cards and lists.") }}</p>
        </fieldset>
        <fieldset class="space-y-2">
          <legend class="font-display text-sm font-semibold">{{ $_("Animations") }}</legend>
          <div class="flex flex-wrap gap-2">
            <button v-for="option in motionOptions" :key="option.value" type="button" :class="chipClass(appearance.motion.value === option.value)" :aria-pressed="appearance.motion.value === option.value" :data-testid="`motion-${option.value}`" @click="appearance.setMotion(option.value)">{{ option.label }}</button>
          </div>
        </fieldset>
      </AppCard>
    </div>

    <ActivityTab v-else-if="tab === 'activity'" :devices="devices" :activity="activity" />

    <div v-else-if="tab === 'users'" class="max-w-md space-y-4">
      <AppCard v-if="signup" data-testid="signup-card">
        <div class="flex items-start justify-between gap-4">
          <div class="min-w-0 space-y-1">
            <h2 class="font-display text-lg font-bold">{{ $_("New sign-ups") }}</h2>
            <p class="text-sm text-ink-2" data-testid="signup-status">
              <template v-if="!signup.server">{{ $_("Closed by the server configuration (ALLOW_SIGNUP). Turn it on there first.") }}</template>
              <template v-else-if="signup.paused">{{ $_("Paused: nobody can create an account right now.") }}</template>
              <template v-else>{{ $_("Open: anyone can create an account from the sign-in page.") }}</template>
            </p>
          </div>
          <AppSwitch class="mt-1" :model-value="signup.open" :label="$_('Allow new sign-ups')" :disabled="!signup.server" data-testid="signup-switch" @update:model-value="toggleSignup" />
        </div>
      </AppCard>
      <AppCard>
        <form novalidate class="space-y-4" @submit.prevent="createUser">
          <h2 class="font-display text-lg font-bold">{{ $_("Create user") }}</h2>
          <AppInput v-model="newUser.name" :label="$_('Name')" autocomplete="off" :error="errors['new_user.name']" :rules="[required()]" required />
          <AppInput v-model="newUser.email" type="email" :label="$_('Email')" autocomplete="off" :error="errors['new_user.email']" :rules="[required(), validEmail()]" required />
          <AppInput v-model="newUser.password" type="password" revealable :label="$_('Temporary password')" autocomplete="new-password" :error="errors['new_user.password']" :rules="[required(), strongPassword()]" required />
          <PasswordChecks :value="newUser.password" />
          <AppButton type="submit" variant="primary" :disabled="newUser.processing" :loading="newUser.processing">{{ $_("Create user") }}</AppButton>
        </form>
      </AppCard>
      <AppCard>
        <h2 class="mb-3 font-display text-lg font-bold">{{ $_("Existing users") }}</h2>
        <ul class="divide-y divide-line">
          <li v-for="item in users" :key="item.id" class="flex items-center justify-between gap-2 py-2 text-sm">
            <span class="min-w-0 truncate">{{ item.name || item.email }} <span class="text-ink-2">({{ item.email }})</span></span>
            <span class="flex shrink-0 items-center gap-2">
              <span v-if="item.is_admin" class="rounded-full border-[1.5px] border-edge bg-pop px-2 py-0.5 font-display text-xs font-semibold text-pop-ink">{{ $_("Admin") }}</span>
              <button
                v-if="admin_password_reset && item.email !== user.email"
                type="button"
                class="inline-flex h-9 w-9 items-center justify-center rounded-lg border-2 border-line-strong text-ink-2 hover:border-edge hover:text-ink"
                :title="$_('Set a temporary password')"
                :aria-label="interpolate($_('Set a temporary password for %(email)s'), { email: item.email }, true)"
                data-testid="user-reset-password"
                @click="openReset(item)"
              >
                <Icon name="key" />
              </button>
            </span>
          </li>
        </ul>
      </AppCard>
    </div>

    <AppModal :model-value="resetting !== null" :title="$_('Temporary password')" :busy="resetForm.processing" @update:model-value="!$event && (resetting = null)">
      <form novalidate class="space-y-4" data-testid="reset-password-form" @submit.prevent="saveReset">
        <p class="text-sm text-ink-2">
          {{ interpolate($_("%(email)s will be signed out on all devices and will sign in with this password. Ask them to change it afterwards in Settings → Security."), { email: resetting?.email ?? "" }, true) }}
        </p>
        <AppInput v-model="resetForm.password" type="password" revealable :label="$_('New temporary password')" autocomplete="new-password" :error="resetError" :rules="[required(), strongPassword()]" required />
        <PasswordChecks :value="resetForm.password" />
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <AppButton :disabled="resetForm.processing" @click="resetting = null">{{ $_("Cancel") }}</AppButton>
          <AppButton type="submit" variant="primary" :disabled="resetForm.processing || !resetForm.password">{{ $_("Set password") }}</AppButton>
        </div>
      </form>
    </AppModal>
  </AppLayout>
</template>
