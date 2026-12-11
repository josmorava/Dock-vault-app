<script setup lang="ts">
import { computed, ref, useId } from "vue";
import { _ } from "../../gettext";
import { fieldType } from "../../utils/password";
import { firstError, type Rule } from "../../utils/validation";
import { useFieldError } from "../../composables/useFieldError";
import Icon from "./Icon.vue";

const props = defineProps<{
  modelValue: string | number;
  label: string;
  type?: string;
  error?: string;
  autocomplete?: string;
  required?: boolean;
  maxlength?: number;
  min?: string;
  /** Solo para contraseñas: añade un botón para ver u ocultar lo que se escribe. */
  revealable?: boolean;
  /** Validación en línea: se muestra al salir del campo y se actualiza mientras se escribe (spec 04). */
  rules?: Rule[];
  /** Ayuda bajo el campo (se oculta si hay un error). */
  hint?: string;
}>();
const { shownError, touched } = useFieldError(() => props.error);
const emit = defineEmits<{ "update:modelValue": [value: string] }>();
const id = useId();
const visible = ref(false);
const left = ref(false); // ya salió del campo una vez: desde ahí se valida mientras escribe
const inline = computed(() => (left.value && props.rules?.length ? firstError(String(props.modelValue), props.rules) : null));
const message = computed(() => shownError.value || inline.value || undefined);
const inputType = computed(() => fieldType(props.type, props.revealable, visible.value));
const canReveal = computed(() => props.revealable && props.type === "password");
</script>

<template>
  <div class="space-y-1.5">
    <label :for="id" class="block font-display text-sm font-semibold">{{ label }}</label>
    <div class="relative">
      <input
        :id="id"
        :value="modelValue"
        :type="inputType"
        :autocomplete="autocomplete"
        :required="required"
        :maxlength="maxlength"
        :min="min"
        :aria-invalid="!!message"
        :aria-describedby="message ? `${id}-error` : hint ? `${id}-hint` : undefined"
        class="h-11 w-full rounded-lg border border-line-strong bg-surface px-3 text-sm text-ink placeholder:text-ink-3 focus:border-2 focus:border-edge focus:px-[11px] focus:shadow-hard-pop focus:outline-none"
        :class="[message ? 'border-danger' : '', canReveal ? 'pr-11 focus:pr-[43px]' : '']"
        @blur="left = true"
        @input="touched(); emit('update:modelValue', ($event.target as HTMLInputElement).value)"
      />
      <!-- mousedown.prevent: pulsar el botón no le quita el foco al campo -->
      <button
        v-if="canReveal"
        type="button"
        class="absolute right-1.5 top-1/2 -translate-y-1/2 rounded-md p-1.5 text-ink-2 hover:bg-sunken hover:text-ink"
        :aria-label="visible ? _('Hide password') : _('Show password')"
        :aria-pressed="visible"
        :title="visible ? _('Hide password') : _('Show password')"
        data-testid="toggle-password"
        @mousedown.prevent
        @click="visible = !visible"
      >
        <Icon :name="visible ? 'eye-off' : 'eye'" />
      </button>
    </div>
    <p v-if="message" :id="`${id}-error`" class="text-sm text-danger" role="alert">{{ message }}</p>
    <p v-else-if="hint" :id="`${id}-hint`" class="text-xs text-ink-3">{{ hint }}</p>
  </div>
</template>
