<script setup lang="ts">
import { computed, ref, useId } from "vue";
import { _ } from "../../gettext";
import { useFieldError } from "../../composables/useFieldError";
import { addTag, MAX_TAGS, removeTag, suggestionsFor, tagColor } from "../../utils/tags";
import AppChip from "../Ui/AppChip.vue";

// Etiquetas libres como chips: Enter o coma añaden; Retroceso en vacío quita la última; sugerencias de las ya usadas.
const props = defineProps<{ modelValue: string[]; label: string; suggestions?: string[]; error?: string }>();
const emit = defineEmits<{ "update:modelValue": [tags: string[]] }>();
const { shownError, touched } = useFieldError(() => props.error);
// Cada cambio hecho por la persona oculta el error del campo (spec 03 R1)
function change(tags: string[]) {
  touched();
  emit("update:modelValue", tags);
}
const id = useId();
const draft = ref("");
const full = computed(() => props.modelValue.length >= MAX_TAGS);

// Sugerencias visuales (con color) de las etiquetas ya usadas; ↑ ↓ para moverse, Enter o clic para elegir
const focused = ref(false);
const active = ref(-1);
const shown = computed(() => (focused.value && !full.value ? suggestionsFor(props.suggestions ?? [], props.modelValue, draft.value) : []));
function pick(tag: string) {
  change(addTag(props.modelValue, tag));
  draft.value = "";
  active.value = -1;
}

function commit() {
  if (!draft.value.trim()) return;
  change(addTag(props.modelValue, draft.value));
  draft.value = "";
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === "ArrowDown" || event.key === "ArrowUp") {
    if (!shown.value.length) return;
    event.preventDefault();
    const last = shown.value.length - 1;
    active.value = event.key === "ArrowDown" ? (active.value >= last ? 0 : active.value + 1) : active.value <= 0 ? last : active.value - 1;
  } else if (event.key === "Escape" && shown.value.length) {
    event.stopPropagation(); // cierra las sugerencias, no la ventana
    focused.value = false;
  } else if (event.key === "Enter" && active.value >= 0 && shown.value[active.value]) {
    event.preventDefault();
    pick(shown.value[active.value]!);
  } else if (event.key === "Enter" || event.key === ",") {
    event.preventDefault(); // Enter no debe enviar el formulario
    commit();
  } else if (event.key === "Backspace" && !draft.value && props.modelValue.length) {
    change(props.modelValue.slice(0, -1));
  }
}
</script>

<template>
  <div class="space-y-1.5">
    <label :for="id" class="block font-display text-sm font-semibold">{{ label }}</label>
    <div
      class="flex min-h-11 flex-wrap items-center gap-1.5 rounded-lg border border-line-strong bg-surface px-2 py-1.5 focus-within:border-edge focus-within:shadow-hard-pop"
      :class="shownError ? 'border-danger' : ''"
    >
      <AppChip v-for="tag in modelValue" :key="tag" removable :color="tagColor(tag)" @remove="change(removeTag(modelValue, tag))">{{ tag }}</AppChip>
      <input
        :id="id"
        v-model="draft"
        type="text"
        role="combobox"
        aria-autocomplete="list"
        :aria-expanded="shown.length > 0"
        :aria-controls="`${id}-suggestions`"
        autocomplete="off"
        :disabled="full"
        :placeholder="full ? _('Tag limit reached') : modelValue.length ? '' : _('Type a tag and press Enter')"
        class="min-w-[8rem] flex-1 bg-transparent px-1 py-1 text-sm text-ink placeholder:text-ink-3 focus:outline-none"
        @keydown="onKeydown"
        @input="active = -1"
        @focus="focused = true"
        @blur="commit(); focused = false"
      />
    </div>
    <!-- mousedown.prevent: elegir una sugerencia no le quita el foco al campo (si no, se cerraría antes del clic) -->
    <ul v-if="shown.length" :id="`${id}-suggestions`" role="listbox" class="flex flex-wrap gap-1.5" :aria-label="_('Suggested tags')" data-testid="tag-suggestions">
      <li v-for="(tag, index) in shown" :key="tag" role="option" :aria-selected="index === active">
        <button
          type="button"
          class="inline-flex min-h-8 items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-semibold text-sticker-ink transition hover:-translate-y-0.5"
          :class="index === active ? 'border-2 border-edge shadow-hard-sm' : 'border-line-strong'"
          :style="{ backgroundColor: tagColor(tag) }"
          @mousedown.prevent
          @click="pick(tag)"
        >
          + {{ tag }}
        </button>
      </li>
    </ul>
    <p v-if="shownError" class="text-sm text-danger" role="alert">{{ shownError }}</p>
  </div>
</template>
