<script setup lang="ts">
import { computed } from "vue";
import { passwordChecks } from "../../utils/password";
import Icon from "./Icon.vue";

// Requisitos de una contraseña nueva: se marcan solos mientras la persona escribe. Los valida igual el servidor.
const props = defineProps<{ value: string }>();
const checks = computed(() => passwordChecks(props.value));
const score = computed(() => checks.value.filter((check) => check.ok).length);
const barColor = computed(() => (score.value === checks.value.length ? "bg-ok" : score.value >= 3 ? "bg-brand" : "bg-danger"));
</script>

<template>
  <div class="space-y-2" data-testid="password-checks">
    <div class="flex gap-1" aria-hidden="true">
      <span v-for="(check, index) in checks" :key="check.id" class="h-1.5 flex-1 rounded-full transition-colors duration-300" :class="index < score ? barColor : 'bg-line'" />
    </div>
    <ul class="grid grid-cols-1 gap-x-3 gap-y-1.5 text-xs sm:grid-cols-2" aria-live="polite">
      <li v-for="check in checks" :key="check.id" class="flex items-center gap-2" :class="check.ok ? 'text-ink' : 'text-ink-2'" :data-ok="check.ok" :data-testid="`password-check-${check.id}`">
        <span class="flex h-4 w-4 shrink-0 items-center justify-center rounded-[5px] border-2 border-edge transition-colors duration-200" :class="check.ok ? 'bg-brand text-brand-ink' : 'bg-surface text-transparent'">
          <Icon name="check" class="h-3 w-3" />
        </span>
        {{ check.label }}
      </li>
    </ul>
  </div>
</template>
