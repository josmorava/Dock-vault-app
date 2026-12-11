<script setup lang="ts">
import { Link, useForm, usePage } from "@inertiajs/vue3";
import { computed, ref } from "vue";
import AppButton from "../../Components/Ui/AppButton.vue";
import AppInput from "../../Components/Ui/AppInput.vue";
import AppLogo from "../../Components/Ui/AppLogo.vue";
import HoneypotField from "../../Components/Ui/HoneypotField.vue";
import TurnstileWidget from "../../Components/Ui/TurnstileWidget.vue";
import Icon from "../../Components/Ui/Icon.vue";
import AuthLayout from "../../Layouts/AuthLayout.vue";
import { _, interpolate } from "../../gettext";
import type { PageProps } from "../../types";
import { email, required } from "../../utils/validation";

// «Olvidé mi contraseña»: la respuesta es la misma exista o no la cuenta (no se revela qué correos están registrados).
const props = defineProps<{ sent: boolean; expires_minutes: number; turnstile_site_key?: string }>();
const sentMessage = computed(() =>
  interpolate(
    _("If there is an account with that email, we have sent a link to choose a new password. It works once and expires in %s minutes."),
    [props.expires_minutes],
  ),
);
const expiryNote = computed(() => interpolate(_("The link works once and is valid for %s minutes."), [props.expires_minutes]));
const page = usePage<PageProps>();
const form = useForm({ email: "", website: "", turnstile: "" });
const turnstile = ref<InstanceType<typeof TurnstileWidget>>();

function submit() {
  form.post("/forgot-password", { onFinish: () => turnstile.value?.reset() });
}
</script>

<template>
  <AuthLayout>
    <div class="rounded-2xl border-2 border-edge bg-raised p-6 shadow-hard-xl">
      <div class="mb-6">
        <div class="mb-3 flex items-center gap-2.5 font-display text-2xl font-bold tracking-tight">
          <AppLogo class="h-8 w-8" />
          DocVault
        </div>
        <h1 class="font-display text-lg font-semibold">{{ $_("Forgot your password?") }}</h1>
      </div>

      <div v-if="sent" class="space-y-4" data-testid="forgot-sent" role="status">
        <div class="flex items-start gap-3 rounded-xl border-2 border-edge bg-sunken p-4">
          <Icon name="check" class="mt-0.5 shrink-0 text-ok" />
          <p class="text-sm">{{ sentMessage }}</p>
        </div>
        <p class="text-sm text-ink-2">{{ $_("Do not see it? Check your spam folder.") }}</p>
        <AppButton href="/login" block data-testid="forgot-back">{{ $_("Back to sign in") }}</AppButton>
      </div>

      <form v-else class="space-y-4" novalidate @submit.prevent="submit">
        <p class="text-sm text-ink-2">{{ $_("Enter your email and we will send you a link to choose a new password.") }}</p>
        <p class="text-sm text-ink-2" data-testid="forgot-expiry">{{ expiryNote }}</p>
        <AppInput v-model="form.email" type="email" :label="$_('Email')" autocomplete="email" :error="page.props.errors.email" :rules="[required(), email()]" required />
        <HoneypotField v-model="form.website" />
        <TurnstileWidget v-if="turnstile_site_key" ref="turnstile" v-model="form.turnstile" :site-key="turnstile_site_key" />
        <AppButton type="submit" variant="primary" block :disabled="form.processing" :loading="form.processing" data-testid="forgot-submit">{{ $_("Send link") }}</AppButton>
        <p class="text-center text-sm"><Link href="/login" class="font-medium text-ink-2 underline-offset-2 hover:text-ink hover:underline">{{ $_("Back to sign in") }}</Link></p>
      </form>
    </div>
  </AuthLayout>
</template>
