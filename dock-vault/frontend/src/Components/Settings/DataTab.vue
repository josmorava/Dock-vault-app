<script setup lang="ts">
import { useForm } from "@inertiajs/vue3";
import { computed, ref } from "vue";
import AppButton from "../Ui/AppButton.vue";
import AppCard from "../Ui/AppCard.vue";
import AppInput from "../Ui/AppInput.vue";
import AppModal from "../Ui/AppModal.vue";
import Icon from "../Ui/Icon.vue";
import { _, interpolate } from "../../gettext";
import type { AccountInfo } from "../../types";
import { required } from "../../utils/validation";

// Ajustes → Tus datos: descargar una copia completa y eliminar la cuenta (con 14 días de gracia).
const props = defineProps<{ account: AccountInfo; errors: Record<string, string>; graceDays: number }>();

const confirming = ref(false);
const form = useForm({ password: "" });
const error = computed(() => props.errors["delete.password"]);
function remove() {
  form.post("/settings/account/delete", { onFinish: () => form.reset("password") });
}
</script>

<template>
  <div class="max-w-xl space-y-4" data-testid="data-tab">
    <AppCard class="space-y-3">
      <div class="flex items-center gap-2"><Icon name="download" class="text-ink-3" /><h2 class="font-display text-lg font-bold">{{ _("Download your data") }}</h2></div>
      <p class="text-sm text-ink-2">{{ _("A .zip with your documents (in one folder per category), your notes, and a data file with everything else. Items in the trash are not included. You can download one copy per hour.") }}</p>
      <AppButton variant="primary" href="/settings/export" external data-testid="export"><Icon name="download" />{{ _("Download everything") }}</AppButton>
    </AppCard>

    <AppCard class="space-y-3 border-danger" data-testid="danger-zone">
      <div class="flex items-center gap-2"><Icon name="alert" class="text-danger" /><h2 class="font-display text-lg font-bold">{{ _("Delete account") }}</h2></div>
      <p class="text-sm text-ink-2">{{ interpolate(_("Your account and everything in it will be deleted for good in %(days)s days. During that time your account is paused; if you sign in again, the deletion is cancelled."), { days: graceDays }, true) }}</p>
      <p class="text-sm text-ink-2">{{ _("Download your data first if you want to keep a copy.") }}</p>
      <AppButton variant="danger" data-testid="delete-account" @click="confirming = true"><Icon name="trash" />{{ _("Delete my account") }}</AppButton>
    </AppCard>

    <AppModal v-model="confirming" :title="_('Delete your account?')" :busy="form.processing">
      <form class="space-y-4" novalidate data-testid="delete-form" @submit.prevent="remove">
        <p class="text-sm text-ink-2">{{ interpolate(_("We will sign you out everywhere and delete everything in %(days)s days. Type your password to confirm."), { days: graceDays }, true) }}</p>
        <AppInput v-model="form.password" type="password" revealable :label="_('Password')" autocomplete="current-password" :error="error" :rules="[required()]" required />
        <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
          <AppButton :disabled="form.processing" @click="confirming = false">{{ _("Cancel") }}</AppButton>
          <AppButton type="submit" variant="danger" :loading="form.processing" :disabled="form.processing" data-testid="delete-confirm">{{ _("Delete my account") }}</AppButton>
        </div>
      </form>
    </AppModal>
  </div>
</template>
