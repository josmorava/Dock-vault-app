<script setup lang="ts">
import { router } from "@inertiajs/vue3";
import { computed, onMounted, ref } from "vue";
import { _, interpolate, n_ } from "../../gettext";
import { currentSubscription, pushSupport, subscribe, unsubscribe } from "../../utils/push";
import AppButton from "../Ui/AppButton.vue";
import AppCard from "../Ui/AppCard.vue";
import AppSwitch from "../Ui/AppSwitch.vue";
import type { AccountInfo } from "../../types";
import Icon from "../Ui/Icon.vue";

// Ajustes → Notificaciones: activar los avisos push en este navegador o teléfono.
const props = defineProps<{ push: { public_key: string; devices: number }; account: AccountInfo }>();
const setExpiryEmail = (value: boolean) => router.put("/settings/alerts", { notify_expiry_email: value }, { preserveScroll: true });

const support = pushSupport();
const subscribed = ref(false);
const blocked = ref(false);
const busy = ref(false);
const failed = ref(false);

const available = computed(() => Boolean(props.push.public_key));
const devicesText = computed(() =>
  interpolate(n_("%s device has notifications turned on.", "%s devices have notifications turned on.", props.push.devices), [props.push.devices]),
);

async function refresh() {
  if (support !== "ok") return;
  blocked.value = Notification.permission === "denied";
  subscribed.value = Boolean(await currentSubscription().catch(() => null));
}

onMounted(refresh);

const reload = { preserveScroll: true, preserveState: true, onFinish: () => { busy.value = false; void refresh(); } };

async function turnOn() {
  busy.value = true;
  failed.value = false;
  try {
    const sub = await subscribe(props.push.public_key);
    if (!sub) {
      busy.value = false;
      await refresh();
      return;
    }
    router.post("/notifications/subscribe", { endpoint: sub.endpoint ?? "", keys: { p256dh: sub.keys?.p256dh ?? "", auth: sub.keys?.auth ?? "" } }, reload);
  } catch {
    busy.value = false;
    failed.value = true;
  }
}

async function turnOff() {
  busy.value = true;
  const endpoint = await unsubscribe().catch(() => null);
  router.post("/notifications/unsubscribe", { endpoint: endpoint ?? "" }, reload);
}

function sendTest() {
  busy.value = true;
  router.post("/notifications/test", {}, reload);
}
</script>

<template>
  <div class="max-w-md space-y-4">
    <AppCard>
      <h2 class="font-display text-lg font-bold">{{ _("Notifications on this device") }}</h2>
      <p class="mt-1 text-sm text-ink-2">{{ _("Get a notice when a reminder arrives or when a note or document is about to expire, even with the app closed.") }}</p>

      <p v-if="!available" class="mt-4 text-sm text-ink-2" data-testid="push-unavailable">{{ _("Notifications are not set up on this server yet.") }}</p>
      <p v-else-if="support === 'ios-install'" class="mt-4 text-sm text-ink-2" data-testid="push-ios">
        {{ _("On iPhone and iPad, first add DocVault to the home screen (Share → Add to Home Screen) and open it from there.") }}
      </p>
      <p v-else-if="support === 'unsupported'" class="mt-4 text-sm text-ink-2" data-testid="push-unsupported">{{ _("This browser cannot receive notifications.") }}</p>
      <p v-else-if="blocked" class="mt-4 text-sm text-danger" data-testid="push-blocked">{{ _("Notifications are blocked for this site. Allow them in the browser settings and try again.") }}</p>

      <div v-else class="mt-4 space-y-3">
        <p class="flex items-center gap-2 text-sm font-semibold" :class="subscribed ? 'text-ok' : 'text-ink-2'" data-testid="push-state">
          <Icon :name="subscribed ? 'check' : 'bell'" />
          {{ subscribed ? _("On for this device.") : _("Off for this device.") }}
        </p>
        <div class="flex flex-wrap gap-2">
          <AppButton v-if="!subscribed" variant="primary" :disabled="busy" :loading="busy" data-testid="push-on" @click="turnOn"><Icon name="bell" />{{ _("Turn on") }}</AppButton>
          <template v-else>
            <AppButton :disabled="busy" data-testid="push-test" @click="sendTest">{{ _("Send a test") }}</AppButton>
            <AppButton variant="danger" :disabled="busy" data-testid="push-off" @click="turnOff">{{ _("Turn off") }}</AppButton>
          </template>
        </div>
        <p v-if="failed" class="text-sm text-danger">{{ _("Notifications could not be turned on.") }}</p>
      </div>

      <p v-if="available && push.devices" class="mt-4 border-t border-line pt-3 text-xs text-ink-3" data-testid="push-devices">{{ devicesText }}</p>
    </AppCard>
    <AppCard>
      <div class="flex items-start justify-between gap-4">
        <div class="min-w-0 space-y-1">
          <h2 class="font-display text-lg font-bold">{{ _("Expiration emails") }}</h2>
          <p class="text-sm text-ink-2">{{ _("Get one email a day when a document or note is 30 days from expiring, a week from expiring, or has expired. The same notice is always in the bell.") }}</p>
        </div>
        <AppSwitch class="mt-1" :model-value="props.account.notify_expiry_email" :label="_('Expiration emails')" data-testid="expiry-email-switch" @update:model-value="setExpiryEmail" />
      </div>
    </AppCard>
  </div>
</template>
