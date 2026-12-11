<script setup lang="ts">
import { Link } from "@inertiajs/vue3";
import AppButton from "../../Components/Ui/AppButton.vue";
import AppLogo from "../../Components/Ui/AppLogo.vue";
import Icon from "../../Components/Ui/Icon.vue";
import AuthLayout from "../../Layouts/AuthLayout.vue";

// Resultado de abrir un enlace del correo (confirmar, cambiar el correo, proteger la cuenta…). El texto lo pone el servidor.
defineProps<{ ok: boolean; title: string; message: string; cta_label?: string; cta_href?: string }>();
</script>

<template>
  <AuthLayout>
    <div class="rounded-2xl border-2 border-edge bg-raised p-6 shadow-hard-xl" data-testid="link-result" :data-ok="ok">
      <div class="mb-4 flex items-center gap-2.5 font-display text-2xl font-bold tracking-tight"><AppLogo class="h-8 w-8" /> DocVault</div>
      <div class="flex items-start gap-3 rounded-xl border-2 border-edge bg-sunken p-4" :role="ok ? 'status' : 'alert'">
        <Icon :name="ok ? 'check' : 'alert'" class="mt-0.5 shrink-0" :class="ok ? 'text-ok' : 'text-danger'" />
        <div class="space-y-1">
          <h1 class="font-display text-lg font-semibold">{{ title }}</h1>
          <p class="text-sm text-ink-2">{{ message }}</p>
        </div>
      </div>
      <AppButton v-if="cta_href" :href="cta_href" variant="primary" block class="mt-5">{{ cta_label }}</AppButton>
      <p v-else class="mt-4 text-center text-sm"><Link href="/login" class="font-medium underline">{{ $_("Back to sign in") }}</Link></p>
    </div>
  </AuthLayout>
</template>
