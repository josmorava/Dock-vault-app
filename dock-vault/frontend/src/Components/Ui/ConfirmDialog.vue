<script setup lang="ts">
import { _ } from "../../gettext";
import AppButton from "./AppButton.vue";
import AppModal from "./AppModal.vue";

// Confirmación de una acción que no se puede deshacer (eliminar). El botón principal es el peligroso, a propósito
// a la derecha y con texto explícito («Eliminar»), nunca un «Aceptar» genérico.
defineProps<{ modelValue: boolean; title: string; message: string; confirmLabel: string; busy?: boolean; confirmDisabled?: boolean }>();
const emit = defineEmits<{ "update:modelValue": [open: boolean]; confirm: [] }>();
</script>

<template>
  <AppModal :model-value="modelValue" :title="title" :busy="busy" @update:model-value="emit('update:modelValue', $event)">
    <p class="text-sm text-ink-2">{{ message }}</p>
    <slot />
    <div class="mt-6 flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
      <AppButton :disabled="busy" @click="emit('update:modelValue', false)">{{ _("Cancel") }}</AppButton>
      <AppButton variant="danger" :disabled="busy || confirmDisabled" :loading="busy" data-testid="confirm-action" @click="emit('confirm')">{{ confirmLabel }}</AppButton>
    </div>
  </AppModal>
</template>
