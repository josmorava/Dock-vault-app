<script setup lang="ts">
import { router, useForm, usePage } from "@inertiajs/vue3";
import { computed, ref, watch } from "vue";
import AppButton from "../Ui/AppButton.vue";
import AppCard from "../Ui/AppCard.vue";
import AppInput from "../Ui/AppInput.vue";
import Icon from "../Ui/Icon.vue";
import { _, interpolate } from "../../gettext";
import type { PageProps, TwoFactorInfo } from "../../types";
import { formatDateTime } from "../../utils/format";
import { required } from "../../utils/validation";

// Ajustes → Seguridad: activar, desactivar y renovar los códigos de respaldo de la verificación en dos pasos.
const props = defineProps<{ info: TwoFactorInfo; errors: Record<string, string> }>();

const confirm = useForm({ code: "" });
const off = useForm({ password: "", code: "" });
const renew = useForm({ password: "" });
const mode = ref<"off" | "renew" | null>(null);
const copied = ref(false);

// Los códigos nuevos llegan una sola vez: se quedan en pantalla hasta que la persona dice que ya los guardó.
const codes = ref<string[] | null>(null);
watch(
  () => props.info.new_codes,
  (value) => {
    if (value?.length) codes.value = value;
  },
  { immediate: true },
);

const page = usePage<PageProps>();
const since = computed(() => (props.info.enabled_at ? formatDateTime(props.info.enabled_at, page.props.locale) : ""));
const low = computed(() => props.info.enabled && props.info.recovery_left <= 2);

const start = () => router.post("/settings/two-factor/start", {}, { preserveScroll: true });
const cancelSetup = () => router.delete("/settings/two-factor/cancel", { preserveScroll: true });
const reset = () => ((mode.value = null), off.reset(), off.clearErrors(), renew.reset(), renew.clearErrors());

function enable() {
  confirm.post("/settings/two-factor/enable", { preserveScroll: true, onFinish: () => confirm.reset() });
}
function turnOff() {
  off.post("/settings/two-factor/disable", { preserveScroll: true, onSuccess: () => reset(), onFinish: () => off.reset() });
}
function renewCodes() {
  renew.post("/settings/two-factor/recovery", { preserveScroll: true, onSuccess: () => reset(), onFinish: () => renew.reset() });
}

async function copyCodes() {
  if (!codes.value) return;
  await navigator.clipboard.writeText(codes.value.join("\n"));
  copied.value = true;
  setTimeout(() => (copied.value = false), 2500);
}
function downloadCodes() {
  if (!codes.value) return;
  const body = `DocVault\n${_("Recovery codes")}\n\n${codes.value.join("\n")}\n`;
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([body], { type: "text/plain" }));
  link.download = "docvault-recovery-codes.txt";
  link.click();
  URL.revokeObjectURL(link.href);
}
</script>

<template>
  <AppCard data-testid="two-factor-card">
    <div class="space-y-4">
      <div class="flex items-start gap-3">
        <Icon name="shield" class="mt-0.5 shrink-0" />
        <div class="min-w-0 flex-1 space-y-1">
          <h2 class="font-display text-lg font-bold">{{ _("Two-step verification") }}</h2>
          <p class="text-sm text-ink-2">{{ _("Besides your password, sign-in asks for a 6-digit code from an app like Google Authenticator, Authy or 1Password. If someone learns your password, they still cannot get in.") }}</p>
        </div>
      </div>

      <!-- Códigos recién creados: se ven una sola vez -->
      <div v-if="codes" class="space-y-3 rounded-xl border-2 border-edge bg-sunken p-4" data-testid="recovery-codes" role="region" :aria-label="_('Recovery codes')">
        <h3 class="font-display text-base font-bold">{{ _("Save your recovery codes") }}</h3>
        <p class="text-sm text-ink-2">{{ _("Each code works once and lets you sign in if you lose your phone. They are shown only now: keep them somewhere safe, not in this account.") }}</p>
        <ul class="grid grid-cols-2 gap-x-4 gap-y-1 font-mono text-sm">
          <li v-for="code in codes" :key="code">{{ code }}</li>
        </ul>
        <div class="flex flex-wrap gap-2">
          <AppButton data-testid="recovery-copy" @click="copyCodes"><Icon name="copy" />{{ copied ? _("Copied") : _("Copy") }}</AppButton>
          <AppButton data-testid="recovery-download" @click="downloadCodes"><Icon name="download" />{{ _("Download") }}</AppButton>
          <AppButton variant="primary" data-testid="recovery-saved" @click="codes = null">{{ _("I saved them") }}</AppButton>
        </div>
      </div>

      <!-- Alta en curso -->
      <div v-if="info.setup" class="space-y-4" data-testid="two-factor-setup">
        <ol class="list-decimal space-y-1 pl-5 text-sm text-ink-2">
          <li>{{ _("Open your authenticator app and scan this image.") }}</li>
          <li>{{ _("Enter the 6-digit code it shows.") }}</li>
        </ol>
        <div class="flex flex-wrap items-center gap-4">
          <!-- Fondo blanco fijo: el lector necesita contraste también en modo oscuro -->
          <img :src="info.setup.qr" :alt="_('QR code to add DocVault to your authenticator app')" class="h-40 w-40 shrink-0 rounded-xl border-2 border-edge bg-white p-1" data-testid="two-factor-qr" />
          <div class="min-w-0 space-y-1 text-sm">
            <p class="text-ink-2">{{ _("Cannot scan it? Type this key instead:") }}</p>
            <p class="break-all font-mono text-base font-semibold" data-testid="two-factor-secret">{{ info.setup.secret }}</p>
          </div>
        </div>
        <form novalidate class="space-y-3" @submit.prevent="enable">
          <AppInput v-model="confirm.code" :label="_('Code')" inputmode="numeric" autocomplete="one-time-code" :maxlength="7" placeholder="123456" :error="errors['two_factor.code']" :rules="[required()]" required data-testid="two-factor-confirm-code" />
          <div class="flex flex-wrap gap-2">
            <AppButton type="submit" variant="primary" :disabled="confirm.processing" :loading="confirm.processing" data-testid="two-factor-enable">{{ _("Turn on") }}</AppButton>
            <AppButton data-testid="two-factor-cancel" @click="cancelSetup">{{ _("Cancel") }}</AppButton>
          </div>
        </form>
      </div>

      <!-- Apagada -->
      <div v-else-if="!info.enabled" class="flex flex-wrap items-center justify-between gap-3">
        <p class="text-sm font-medium text-ink-2">{{ _("It is off.") }}</p>
        <AppButton variant="primary" data-testid="two-factor-start" @click="start"><Icon name="key" />{{ _("Set up") }}</AppButton>
      </div>

      <!-- Encendida -->
      <div v-else class="space-y-3" data-testid="two-factor-on">
        <p class="flex flex-wrap items-center gap-2 text-sm">
          <span class="inline-flex items-center gap-1.5 rounded-full border-2 border-edge bg-brand px-2.5 py-0.5 font-display text-xs font-bold text-brand-ink"><Icon name="check" class="!h-3.5 !w-3.5" />{{ _("On") }}</span>
          <span v-if="since" class="text-ink-2">{{ interpolate(_("Since %(date)s"), { date: since }, true) }}</span>
        </p>
        <p class="text-sm" :class="low ? 'font-semibold text-danger' : 'text-ink-2'" data-testid="recovery-left">
          {{ interpolate(_("Recovery codes left: %(count)s"), { count: info.recovery_left }, true) }}
          <template v-if="low"> · {{ _("Create new ones soon.") }}</template>
        </p>

        <form v-if="mode === 'renew'" novalidate class="space-y-3 rounded-xl border-2 border-line p-3" @submit.prevent="renewCodes">
          <p class="text-sm text-ink-2">{{ _("The old codes will stop working. Enter your password to create 8 new ones.") }}</p>
          <AppInput v-model="renew.password" type="password" revealable :label="_('Current password')" autocomplete="current-password" :error="errors['two_factor.password']" required data-testid="renew-password" />
          <div class="flex flex-wrap gap-2">
            <AppButton type="submit" variant="primary" :disabled="renew.processing" :loading="renew.processing" data-testid="renew-submit">{{ _("Create new codes") }}</AppButton>
            <AppButton @click="reset">{{ _("Cancel") }}</AppButton>
          </div>
        </form>

        <form v-else-if="mode === 'off'" novalidate class="space-y-3 rounded-xl border-2 border-line p-3" @submit.prevent="turnOff">
          <p class="text-sm text-ink-2">{{ _("To turn it off, enter your password and a code from the app (or a recovery code).") }}</p>
          <AppInput v-model="off.password" type="password" revealable :label="_('Current password')" autocomplete="current-password" :error="errors['two_factor.password']" required data-testid="off-password" />
          <AppInput v-model="off.code" :label="_('Code')" autocomplete="one-time-code" :maxlength="11" :error="errors['two_factor.code']" required data-testid="off-code" />
          <div class="flex flex-wrap gap-2">
            <AppButton type="submit" variant="danger" :disabled="off.processing" :loading="off.processing" data-testid="off-submit">{{ _("Turn off") }}</AppButton>
            <AppButton @click="reset">{{ _("Cancel") }}</AppButton>
          </div>
        </form>

        <div v-else class="flex flex-wrap gap-2">
          <AppButton data-testid="renew-open" @click="mode = 'renew'">{{ _("New recovery codes") }}</AppButton>
          <AppButton variant="danger" data-testid="off-open" @click="mode = 'off'">{{ _("Turn off") }}</AppButton>
        </div>
      </div>
    </div>
  </AppCard>
</template>
