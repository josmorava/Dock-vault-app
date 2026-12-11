<script setup lang="ts">
import { useId } from "vue";
import { useFieldError } from "../../composables/useFieldError";

const props = defineProps<{ modelValue: string; label: string; error?: string; rows?: number; maxlength?: number }>();
const { shownError, touched } = useFieldError(() => props.error);
const emit = defineEmits<{ "update:modelValue": [value: string] }>();
const id = useId();
</script>

<template>
  <div class="space-y-1.5">
    <label :for="id" class="block font-display text-sm font-semibold">{{ label }}</label>
    <textarea
      :id="id"
      :value="modelValue"
      :rows="rows || 3"
      :maxlength="maxlength"
      :aria-invalid="!!shownError"
      :aria-describedby="shownError ? `${id}-error` : undefined"
      class="w-full resize-y rounded-lg border border-line-strong bg-surface px-3 py-2 text-sm text-ink placeholder:text-ink-3 focus:border-2 focus:border-edge focus:px-[11px] focus:py-[7px] focus:shadow-hard-pop focus:outline-none"
      :class="shownError ? 'border-danger' : ''"
      @input="touched(); emit('update:modelValue', ($event.target as HTMLTextAreaElement).value)"
    />
    <p v-if="shownError" :id="`${id}-error`" class="text-sm text-danger" role="alert">{{ shownError }}</p>
  </div>
</template>
