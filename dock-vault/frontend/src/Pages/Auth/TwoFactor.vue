<script setup lang="ts">
import { Link, useForm, usePage } from "@inertiajs/vue3";
import { computed, ref } from "vue";
import AppCheckbox from "../../Components/Ui/AppCheckbox.vue";
import AppButton from "../../Components/Ui/AppButton.vue";
import AppInput from "../../Components/Ui/AppInput.vue";
import AppLogo from "../../Components/Ui/AppLogo.vue";
import AuthLayout from "../../Layouts/AuthLayout.vue";
import { _, interpolate } from "../../gettext";
import type { PageProps } from "../../types";
import { required } from "../../utils/validation";

// Segundo paso del inicio de sesión: el código de la app de autenticación o uno de respaldo.
const props = defineProps<{ email: string; trust_days: number }>();
const page = usePage<PageProps>();
const form = useForm({ code: "", remember: false });
const useRecovery = ref(false);
const trustLabel = computed(() => interpolate(_("Do not ask again on this browser for %s days"), [props.trust_days]));

function submit() {
  form.post("/login/two-factor", { onFinish: () => form.reset("code") });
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
        <h1 class="font-display text-lg font-semibold">{{ $_("Two-step verification") }}</h1>
        <p class="mt-1 text-sm text-ink-2" data-testid="two-factor-intro">
          <template v-if="!useRecovery">{{ interpolate(_("Enter the 6-digit code from your authenticator app to sign in as %(email)s."), { email }, true) }}</template>
          <template v-else>{{ $_("Enter one of the recovery codes you saved. Each one works once.") }}</template>
        </p>
      </div>

      <form class="space-y-4" novalidate @submit.prevent="submit">
        <AppInput
          :key="useRecovery ? 'recovery' : 'code'"
          v-model="form.code"
          :label="useRecovery ? $_('Recovery code') : $_('Code')"
          :inputmode="useRecovery ? 'text' : 'numeric'"
          autocomplete="one-time-code"
          :maxlength="useRecovery ? 11 : 7"
          :placeholder="useRecovery ? 'abcde-fghij' : '123456'"
          :error="page.props.errors.code"
          :rules="[required()]"
          required
          data-testid="two-factor-code"
        />
        <AppCheckbox v-model="form.remember" data-testid="two-factor-remember">{{ trustLabel }}</AppCheckbox>
        <AppButton type="submit" variant="primary" block :disabled="form.processing" :loading="form.processing" data-testid="two-factor-submit">{{ $_("Verify") }}</AppButton>
        <p class="text-center text-sm">
          <button type="button" class="inline-flex min-h-11 items-center font-medium text-ink-2 underline underline-offset-2 hover:text-ink md:min-h-0" data-testid="two-factor-toggle" @click="useRecovery = !useRecovery; form.code = ''">
            {{ useRecovery ? $_("Use the authenticator app") : $_("Use a recovery code") }}
          </button>
        </p>
        <p class="text-center text-sm"><Link href="/login" class="inline-flex min-h-11 items-center font-medium text-ink-2 underline-offset-2 hover:text-ink hover:underline md:min-h-0">{{ $_("Back to sign in") }}</Link></p>
      </form>
    </div>
  </AuthLayout>
</template>
