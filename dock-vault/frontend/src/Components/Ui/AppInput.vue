<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, useId } from "vue";
import { _ } from "../../gettext";
import { fieldType } from "../../utils/password";
import { VALIDATE_EVENT, type ValidateDetail } from "../../utils/formGuard";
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
  inputmode?: "numeric" | "text";
  min?: string;
  /** Solo para contraseñas: añade un botón para ver u ocultar lo que se escribe. */
  revealable?: boolean;
  /** Validación en línea: se muestra al salir del campo y se actualiza mientras se escribe. */
  rules?: Rule[];
  /** Ayuda bajo el campo (se oculta si hay un error). */
  hint?: string;
  /** Ejemplo gris dentro del campo vacío. Debe ser un valor neutro que se entienda en cualquier idioma. */
  placeholder?: string;
}>();
const { shownError, touched } = useFieldError(() => props.error);
const emit = defineEmits<{ "update:modelValue": [value: string] }>();
const id = useId();
const visible = ref(false);
const left = ref(false); // ya salió del campo una vez: desde ahí se valida mientras escribe
const inline = computed(() => (left.value && props.rules?.length ? firstError(String(props.modelValue), props.rules) : null));
const input = ref<HTMLInputElement>();
const attempted = ref(false); // ya se intentó enviar el formulario con este campo vacío
const shaking = ref(false);
const empty = computed(() => !String(props.modelValue).trim());
const missing = computed(() => (attempted.value && props.required && empty.value ? _("This field is required.") : null));
const message = computed(() => shownError.value || inline.value || missing.value || undefined);

/** Al enviar el formulario: avisa si falta o no cumple las reglas, y tiembla para señalarlo (ver `utils/formGuard`). */
function onValidate(event: Event) {
  left.value = true;
  attempted.value = true;
  const failed = (props.required && empty.value) || (props.rules?.length ? firstError(String(props.modelValue), props.rules) !== null : false);
  if (!failed) return;
  (event as CustomEvent<ValidateDetail>).detail.invalid = true;
  shaking.value = false;
  nextTick(() => (shaking.value = true));
}
onMounted(() => input.value?.addEventListener(VALIDATE_EVENT, onValidate));
onBeforeUnmount(() => input.value?.removeEventListener(VALIDATE_EVENT, onValidate));
const inputType = computed(() => fieldType(props.type, props.revealable, visible.value));
const canReveal = computed(() => props.revealable && props.type === "password");
</script>

<template>
  <div class="space-y-1.5" :class="{ 'dv-shake': shaking }" @animationend="shaking = false">
    <label :for="id" class="block font-display text-sm font-semibold">{{ label }}</label>
    <div class="relative">
      <input
        :id="id"
        ref="input"
        :value="modelValue"
        :placeholder="placeholder"
        :type="inputType"
        :autocomplete="autocomplete"
        :required="required"
        :maxlength="maxlength"
        :inputmode="inputmode"
        :min="min"
        :aria-invalid="!!message"
        :aria-describedby="message ? `${id}-error` : hint ? `${id}-hint` : undefined"
        class="h-11 w-full rounded-lg border border-ctrl bg-surface px-3 text-sm text-ink placeholder:text-ink-3 focus:border-2 focus:border-edge focus:px-[11px] focus:shadow-hard-pop focus:outline-none"
        :class="[message ? 'border-danger' : '', canReveal ? 'pr-11 focus:pr-[43px]' : '']"
        @blur="left = true"
        @input="touched(); attempted = false; emit('update:modelValue', ($event.target as HTMLInputElement).value)"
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
