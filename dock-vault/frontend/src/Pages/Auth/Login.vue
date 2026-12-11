<script setup lang="ts">
import { Link, useForm, usePage } from "@inertiajs/vue3";
import AppButton from "../../Components/Ui/AppButton.vue";
import AppLogo from "../../Components/Ui/AppLogo.vue";
import AppInput from "../../Components/Ui/AppInput.vue";
import Icon from "../../Components/Ui/Icon.vue";
import AuthLayout from "../../Layouts/AuthLayout.vue";
import type { PageProps } from "../../types";
import { email, required } from "../../utils/validation";

const props = defineProps<{ next?: string; password_updated?: boolean }>();
const page = usePage<PageProps>();
const form = useForm({ email: "", password: "" });

function submit() {
  const query = props.next ? `?next=${encodeURIComponent(props.next)}` : "";
  form.post(`/login${query}`, { onFinish: () => form.reset("password") });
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
        <p class="text-sm text-ink-2">{{ $_("Your important documents, always at hand.") }}</p>
      </div>

      <!-- Tras restablecer la contraseña: aviso fijo (un aviso de 7 s se puede perder) -->
      <div v-if="password_updated" class="mb-4 flex items-start gap-3 rounded-xl border-2 border-edge bg-sunken p-3" role="status" data-testid="password-updated">
        <Icon name="check" class="mt-0.5 shrink-0 text-ok" />
        <p class="text-sm">{{ $_("Password updated. Sign in with your new password.") }}</p>
      </div>

      <form class="space-y-4" novalidate @submit.prevent="submit">
        <AppInput v-model="form.email" type="email" :label="$_('Email')" autocomplete="email" :error="page.props.errors.email" :rules="[required(), email()]" required />
        <AppInput v-model="form.password" type="password" revealable :label="$_('Password')" autocomplete="current-password" :error="page.props.errors.password" :rules="[required()]" required />
        <AppButton type="submit" variant="primary" block :disabled="form.processing" :loading="form.processing">{{ $_("Sign in") }}</AppButton>
        <p class="text-center text-sm"><Link href="/forgot-password" class="inline-flex min-h-11 items-center font-medium text-ink-2 underline-offset-2 hover:text-ink hover:underline md:min-h-0" data-testid="forgot-link">{{ $_("Forgot your password?") }}</Link></p>
      </form>
    </div>
  </AuthLayout>
</template>
