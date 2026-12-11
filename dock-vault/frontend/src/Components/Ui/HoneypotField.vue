<script setup lang="ts">
// Campo trampa contra robots: una persona no lo ve ni lo rellena; si llega con texto, el servidor descarta el envío.
defineProps<{ modelValue: string }>();
const emit = defineEmits<{ "update:modelValue": [value: string] }>();
</script>

<template>
  <div class="absolute -left-[9999px] h-0 w-0 overflow-hidden" aria-hidden="true">
    <label>{{ $_("Leave this field empty") }}<input type="text" name="website" tabindex="-1" autocomplete="off" :value="modelValue" @input="emit('update:modelValue', ($event.target as HTMLInputElement).value)" /></label>
  </div>
</template>
