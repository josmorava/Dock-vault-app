<script setup lang="ts">
import { useForm } from "@inertiajs/vue3";
import AppButton from "../../Components/Ui/AppButton.vue";
import AppLogo from "../../Components/Ui/AppLogo.vue";
import Icon from "../../Components/Ui/Icon.vue";
import AuthLayout from "../../Layouts/AuthLayout.vue";

// Botones «No fui yo» / «Sí, fui yo» del correo de dispositivo nuevo. Abrir el enlace no hace nada: hay que confirmar.
defineProps<{ mode: "not-me" | "yes-me"; valid: boolean; device: string }>();
const form = useForm({});
</script>

<template>
  <AuthLayout>
    <div class="rounded-2xl border-2 border-edge bg-raised p-6 shadow-hard-xl" data-testid="device-alert">
      <div class="mb-4 flex items-center gap-2.5 font-display text-2xl font-bold tracking-tight"><AppLogo class="h-8 w-8" /> DocVault</div>
      <div v-if="!valid" class="flex items-start gap-3 rounded-xl border-2 border-edge bg-sunken p-4" role="alert">
        <Icon name="alert" class="mt-0.5 shrink-0 text-danger" />
        <p class="text-sm">{{ $_("This link is no longer valid. It may have expired or already been used.") }}</p>
      </div>
      <form v-else novalidate class="space-y-4" @submit.prevent="form.post($page.url)">
        <template v-if="mode === 'not-me'">
          <h1 class="font-display text-lg font-semibold">{{ $_("Secure your account?") }}</h1>
          <p class="text-sm text-ink-2"><template v-if="device">{{ $_("Sign-in from") }} <strong class="text-ink">{{ device }}</strong>. </template>{{ $_("We will sign out every device, disable your current password and email you a link to choose a new one.") }}</p>
          <AppButton type="submit" variant="danger" block :loading="form.processing" :disabled="form.processing" data-testid="alert-not-me">{{ $_("Yes, secure my account") }}</AppButton>
        </template>
        <template v-else>
          <h1 class="font-display text-lg font-semibold">{{ $_("Was it you?") }}</h1>
          <p class="text-sm text-ink-2">{{ $_("We will remember this device and will not ask about it again.") }}</p>
          <AppButton type="submit" variant="primary" block :loading="form.processing" :disabled="form.processing" data-testid="alert-yes-me">{{ $_("Yes, it was me") }}</AppButton>
        </template>
      </form>
    </div>
  </AuthLayout>
</template>
