<script setup lang="ts">
import { router, useForm } from "@inertiajs/vue3";
import AppButton from "../../Components/Ui/AppButton.vue";
import AppLogo from "../../Components/Ui/AppLogo.vue";
import Icon from "../../Components/Ui/Icon.vue";
import AuthLayout from "../../Layouts/AuthLayout.vue";

// Donde espera quien acaba de registrarse: hasta abrir el enlace del correo no entra a la app.
defineProps<{ email: string }>();
const resend = useForm({});
const logout = () => router.post("/logout");
</script>

<template>
  <AuthLayout>
    <div class="rounded-2xl border-2 border-edge bg-raised p-6 shadow-hard-xl" data-testid="verify-email">
      <div class="mb-4 flex items-center gap-2.5 font-display text-2xl font-bold tracking-tight"><AppLogo class="h-8 w-8" /> DocVault</div>
      <div class="flex items-start gap-3 rounded-xl border-2 border-edge bg-sunken p-4">
        <Icon name="mail" class="mt-0.5 shrink-0" />
        <div class="space-y-1">
          <h1 class="font-display text-lg font-semibold">{{ $_("Check your email") }}</h1>
          <p class="text-sm text-ink-2">{{ $_("We sent a confirmation link to") }} <strong class="break-all text-ink">{{ email }}</strong>. {{ $_("Open it to start using your account. It may take a minute; look in spam too.") }}</p>
        </div>
      </div>
      <div class="mt-5 space-y-3">
        <AppButton variant="primary" block :loading="resend.processing" :disabled="resend.processing" data-testid="verify-resend" @click="resend.post('/verify-email', { preserveScroll: true })">{{ $_("Send the link again") }}</AppButton>
        <button type="button" class="block w-full min-h-11 text-center text-sm font-medium text-ink-2 underline-offset-2 hover:text-ink hover:underline md:min-h-0" data-testid="verify-logout" @click="logout">{{ $_("Use another account") }}</button>
      </div>
    </div>
  </AuthLayout>
</template>
