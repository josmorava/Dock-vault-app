<script setup lang="ts">
import { useForm, usePage } from "@inertiajs/vue3";
import AppButton from "../../Components/Ui/AppButton.vue";
import AppInput from "../../Components/Ui/AppInput.vue";
import AppLogo from "../../Components/Ui/AppLogo.vue";
import PasswordChecks from "../../Components/Ui/PasswordChecks.vue";
import Icon from "../../Components/Ui/Icon.vue";
import AuthLayout from "../../Layouts/AuthLayout.vue";
import type { PageProps } from "../../types";
import { required, sameAs, strongPassword } from "../../utils/validation";

// Página a la que lleva el enlace del correo. `valid` es falso si el enlace es falso, ya se usó o caducó.
defineProps<{ valid: boolean }>();
const page = usePage<PageProps>();
const form = useForm({ new_password: "", new_password_confirmation: "" });

function submit() {
  form.post(page.url, { onFinish: () => form.reset("new_password", "new_password_confirmation") });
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
        <h1 class="font-display text-lg font-semibold">{{ $_("Choose a new password") }}</h1>
      </div>

      <div v-if="!valid" class="space-y-4" data-testid="reset-invalid" role="alert">
        <div class="flex items-start gap-3 rounded-xl border-2 border-edge bg-sunken p-4">
          <Icon name="alert" class="mt-0.5 shrink-0 text-danger" />
          <p class="text-sm">{{ $_("This link is no longer valid. It may have expired or already been used.") }}</p>
        </div>
        <AppButton href="/forgot-password" variant="primary" block data-testid="reset-ask-again">{{ $_("Ask for a new link") }}</AppButton>
      </div>

      <form v-else class="space-y-4" novalidate @submit.prevent="submit">
        <AppInput v-model="form.new_password" type="password" revealable :label="$_('New password')" autocomplete="new-password" :error="page.props.errors.new_password" :rules="[required(), strongPassword()]" required />
        <PasswordChecks :value="form.new_password" />
        <AppInput v-model="form.new_password_confirmation" type="password" revealable :label="$_('Confirm new password')" autocomplete="new-password" :error="page.props.errors.new_password_confirmation" :rules="[sameAs(() => form.new_password)]" required />
        <AppButton type="submit" variant="primary" block :disabled="form.processing" :loading="form.processing" data-testid="reset-submit">{{ $_("Save new password") }}</AppButton>
      </form>
    </div>
  </AuthLayout>
</template>
