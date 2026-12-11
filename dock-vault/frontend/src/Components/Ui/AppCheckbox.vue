<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, useId } from "vue";
import { _ } from "../../gettext";
import { VALIDATE_EVENT, type ValidateDetail } from "../../utils/formGuard";

// Casilla con el mismo aviso que `AppInput`: si es obligatoria y falta, al enviar muestra la alerta y tiembla.
const props = defineProps<{ modelValue: boolean; required?: boolean; error?: string }>();
const emit = defineEmits<{ "update:modelValue": [value: boolean] }>();
const id = useId();
const input = ref<HTMLInputElement>();
const attempted = ref(false);
const shaking = ref(false);
const message = computed(() => props.error || (attempted.value && props.required && !props.modelValue ? _("This field is required.") : ""));

function onValidate(event: Event) {
  attempted.value = true;
  if (!(props.required && !props.modelValue)) return;
  (event as CustomEvent<ValidateDetail>).detail.invalid = true;
  shaking.value = false;
  nextTick(() => (shaking.value = true));
}
onMounted(() => input.value?.addEventListener(VALIDATE_EVENT, onValidate));
onBeforeUnmount(() => input.value?.removeEventListener(VALIDATE_EVENT, onValidate));
</script>

<template>
  <div class="space-y-1.5" :class="{ 'dv-shake': shaking }" @animationend="shaking = false">
    <label :for="id" class="flex cursor-pointer items-start gap-2.5 text-sm">
      <input
        :id="id"
        ref="input"
        type="checkbox"
        :checked="modelValue"
        :aria-invalid="!!message"
        :aria-describedby="message ? `${id}-error` : undefined"
        class="mt-0.5 h-5 w-5 shrink-0 cursor-pointer appearance-none rounded-md border-2 border-edge bg-surface checked:bg-brand focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-2 focus-visible:outline-pop"
        :class="message ? 'border-danger' : ''"
        @change="emit('update:modelValue', ($event.target as HTMLInputElement).checked)"
      />
      <span class="select-none"><slot /></span>
    </label>
    <p v-if="message" :id="`${id}-error`" class="text-xs text-danger" role="alert">{{ message }}</p>
  </div>
</template>

<style scoped>
input[type="checkbox"]:checked {
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23181a1b' stroke-width='3.5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M5 13l4 4L19 7'/%3E%3C/svg%3E");
  background-size: 80%;
  background-position: center;
  background-repeat: no-repeat;
}
</style>
