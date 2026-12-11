<script setup lang="ts">
import { useId } from "vue";
import { useFieldError } from "../../composables/useFieldError";

const props = defineProps<{ modelValue: string; label: string; options: { value: string; label: string }[]; error?: string }>();
const { shownError, touched } = useFieldError(() => props.error);
const emit = defineEmits<{ "update:modelValue": [value: string] }>();
const id = useId();
</script>

<template>
  <div class="space-y-1.5">
    <label :for="id" class="block font-display text-sm font-semibold">{{ label }}</label>
    <select
      :id="id"
      :value="modelValue"
      class="h-11 w-full rounded-lg border border-line-strong bg-surface px-3 text-sm text-ink focus:border-2 focus:border-edge focus:px-[11px] focus:shadow-hard-pop focus:outline-none"
      @change="touched(); emit('update:modelValue', ($event.target as HTMLSelectElement).value)"
    >
      <option v-for="option in options" :key="option.value" :value="option.value">{{ option.label }}</option>
    </select>
    <p v-if="shownError" class="text-sm text-danger" role="alert">{{ shownError }}</p>
  </div>
</template>
