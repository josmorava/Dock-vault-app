<script setup lang="ts">
import { computed } from "vue";
import AppButton from "../Ui/AppButton.vue";
import AppCard from "../Ui/AppCard.vue";
import Icon from "../Ui/Icon.vue";
import { _ } from "../../gettext";
import { currentInstallState, promptInstall, useInstall } from "../../utils/pwa";

// Ajustes → Perfil (spec 04): instalar DocVault como app desde el navegador.
const { deferred, installed } = useInstall();
// Se recalcula cuando llega o se usa el aviso del navegador
const state = computed(() => {
  void deferred.value;
  void installed.value;
  return currentInstallState();
});
</script>

<template>
  <AppCard data-testid="install-app">
    <div class="mb-1 flex items-center gap-2">
      <Icon name="install" class="text-ink-3" />
      <h2 class="font-display text-lg font-bold">{{ _("Install the app") }}</h2>
    </div>
    <template v-if="state === 'installed'">
      <p class="text-sm text-ink-2" data-testid="install-done">
        <Icon name="check" class="inline !h-4 !w-4 text-ink-3" /> {{ _("DocVault is installed on this device.") }}
      </p>
    </template>
    <template v-else>
      <p class="mb-3 text-sm text-ink-2">{{ _("Open DocVault from your home screen or dock, in its own window, like any other app.") }}</p>
      <AppButton v-if="state === 'prompt'" variant="primary" data-testid="install-button" @click="promptInstall"><Icon name="install" />{{ _("Install DocVault") }}</AppButton>
      <ol v-else-if="state === 'ios'" class="list-decimal space-y-1 pl-5 text-sm" data-testid="install-ios">
        <li>{{ _("Open this page in Safari.") }}</li>
        <li>{{ _("Tap the Share button (the square with an arrow).") }}</li>
        <li>{{ _("Choose “Add to Home Screen” and tap “Add”.") }}</li>
      </ol>
      <p v-else class="text-sm" data-testid="install-manual">{{ _("Use the install icon in the address bar or the browser menu (“Install app” or “Add to dock”). Some browsers, like Firefox, cannot install apps.") }}</p>
    </template>
  </AppCard>
</template>
