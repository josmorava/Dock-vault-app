<script setup lang="ts">
import { computed, ref } from "vue";
import AppButton from "../Ui/AppButton.vue";
import AppCard from "../Ui/AppCard.vue";
import Icon from "../Ui/Icon.vue";
import { _ } from "../../gettext";
import { isIntroDismissed, dismissIntro } from "../../utils/intro";

// Guía de tres pasos para una cuenta nueva (sin documentos ni notas). Se puede cerrar y no vuelve a salir en este navegador.
const emit = defineEmits<{ upload: [] }>();
const hidden = ref(isIntroDismissed());
const steps = computed(() => [
  { id: 1, icon: "upload" as const, title: _("Upload your first document"), text: _("A photo or PDF of your ID, passport or any paper you want to keep safe."), href: "", cta: _("Upload document") },
  { id: 2, icon: "tag" as const, title: _("Organize it"), text: _("Pick a category and add tags so you can find it in seconds."), href: "/settings?tab=organization", cta: _("Set up categories") },
  { id: 3, icon: "bell" as const, title: _("Never miss an expiration"), text: _("Add the expiration date and DocVault warns you before it is too late."), href: "/settings?tab=notifications", cta: _("Set up reminders") },
]);

function close() {
  dismissIntro();
  hidden.value = true;
}
</script>

<template>
  <AppCard v-if="!hidden" class="space-y-4" data-testid="intro-steps">
    <div class="flex items-start justify-between gap-3">
      <div>
        <h2 class="font-display text-xl font-bold">{{ _("Welcome to DocVault") }}</h2>
        <p class="text-sm text-ink-2">{{ _("Three steps to get started.") }}</p>
      </div>
      <button type="button" class="-mr-1 -mt-1 rounded-lg p-1.5 text-ink-2 hover:bg-sunken hover:text-ink" :aria-label="_('Hide this guide')" :title="_('Hide this guide')" data-testid="intro-close" @click="close"><Icon name="close" /></button>
    </div>
    <ol class="grid gap-3 md:grid-cols-3">
      <li v-for="step in steps" :key="step.id" class="flex flex-col gap-2 rounded-xl border-2 border-edge bg-sunken p-4">
        <span class="flex h-9 w-9 items-center justify-center rounded-lg border-2 border-edge bg-pop text-pop-ink"><Icon :name="step.icon" /></span>
        <h3 class="font-display font-bold"><span class="text-ink-3">{{ step.id }}.</span> {{ step.title }}</h3>
        <p class="flex-1 text-sm text-ink-2">{{ step.text }}</p>
        <AppButton v-if="step.href" :href="step.href">{{ step.cta }}</AppButton>
        <AppButton v-else data-testid="intro-upload" @click="emit('upload')">{{ step.cta }}</AppButton>
      </li>
    </ol>
  </AppCard>
</template>
