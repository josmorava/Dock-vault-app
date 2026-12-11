<script setup lang="ts">
import { router } from "@inertiajs/vue3";
import AppButton from "../Ui/AppButton.vue";
import AppCard from "../Ui/AppCard.vue";
import AppSwitch from "../Ui/AppSwitch.vue";
import Icon from "../Ui/Icon.vue";
import { _, interpolate } from "../../gettext";
import type { AccountInfo } from "../../types";

// Ajustes → Seguridad: cambio de correo a la espera de confirmar y aviso de dispositivos nuevos.
const props = defineProps<{ account: AccountInfo }>();

const setAlerts = (value: boolean) => router.put("/settings/alerts", { notify_new_device: value }, { preserveScroll: true });
const cancelChange = () => router.delete("/settings/email/pending", { preserveScroll: true });
</script>

<template>
  <AppCard v-if="props.account.pending_email" data-testid="pending-email">
    <div class="flex items-start gap-3">
      <Icon name="mail" class="mt-0.5 shrink-0" />
      <div class="min-w-0 flex-1 space-y-2">
        <h2 class="font-display text-lg font-bold">{{ _("Confirm your new email") }}</h2>
        <p class="text-sm text-ink-2">{{ interpolate(_("We sent a link to %(email)s. Until you open it you keep signing in with your current email."), { email: props.account.pending_email }, true) }}</p>
        <AppButton data-testid="pending-email-cancel" @click="cancelChange">{{ _("Cancel the change") }}</AppButton>
      </div>
    </div>
  </AppCard>
  <AppCard>
    <div class="flex items-start justify-between gap-4">
      <div class="min-w-0 space-y-1">
        <h2 class="font-display text-lg font-bold">{{ _("New device alerts") }}</h2>
        <p class="text-sm text-ink-2">{{ _("Get an email when your account is opened on a browser we have not seen before, with a button to secure it if it was not you.") }}</p>
      </div>
      <AppSwitch class="mt-1" :model-value="props.account.notify_new_device" :label="_('New device alerts')" data-testid="alerts-switch" @update:model-value="setAlerts" />
    </div>
  </AppCard>
</template>
