<script setup lang="ts">
import { computed } from "vue";
import { useTheme } from "../composables/useTheme";
import { _ } from "../gettext";
import Icon from "./Ui/Icon.vue";

// Solo dos estados: claro y oscuro. Si la persona no ha elegido, la página arranca con el tema del navegador.
const { mode, toggle } = useTheme();
const icon = computed(() => (mode.value === "dark" ? "moon" : "sun"));
const label = computed(() => (mode.value === "dark" ? _("Theme: dark") : _("Theme: light")));
</script>

<template>
  <button
    type="button"
    class="flex h-10 w-10 items-center justify-center rounded-lg border-2 border-edge bg-surface text-ink shadow-hard-sm"
    :title="label"
    :aria-label="label"
    data-testid="theme-toggle"
    @click="toggle"
  >
    <Icon :name="icon" />
  </button>
</template>
