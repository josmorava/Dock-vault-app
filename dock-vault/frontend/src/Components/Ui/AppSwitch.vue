<script setup lang="ts">
// Interruptor (rol «switch»): se activa con clic, Enter o Espacio.
defineProps<{ modelValue: boolean; label: string; disabled?: boolean }>();
const emit = defineEmits<{ "update:modelValue": [value: boolean] }>();
</script>

<template>
  <button
    type="button"
    role="switch"
    :aria-checked="modelValue"
    :aria-label="label"
    :disabled="disabled"
    class="relative h-7 w-12 shrink-0 rounded-full border-2 border-edge transition-colors focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-2 focus-visible:outline-pop disabled:cursor-not-allowed disabled:opacity-50"
    :class="modelValue ? 'bg-brand' : 'bg-sunken'"
    @click="emit('update:modelValue', !modelValue)"
  >
    <span class="absolute left-0.5 top-0.5 h-4 w-4 rounded-full border-2 border-edge bg-surface transition-transform motion-reduce:transition-none" :class="modelValue ? 'translate-x-5' : ''" />
  </button>
</template>
