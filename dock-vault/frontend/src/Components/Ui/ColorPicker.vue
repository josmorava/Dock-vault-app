<script setup lang="ts">
import { useId } from "vue";
import { _, interpolate } from "../../gettext";

// Elección del color de un sticker entre los pasteles de la paleta (grupo de radios accesible).
defineProps<{ modelValue: string; colors: string[]; label: string }>();
const emit = defineEmits<{ "update:modelValue": [color: string] }>();
const name = useId();
</script>

<template>
  <fieldset>
    <legend class="mb-1.5 font-display text-sm font-semibold">{{ label }}</legend>
    <div class="flex flex-wrap gap-2">
      <label v-for="(color, index) in colors" :key="color" class="cursor-pointer" :title="interpolate(_('Color %s'), [index + 1])">
        <input type="radio" class="peer sr-only" :name="name" :value="color" :checked="modelValue === color" :aria-label="interpolate(_('Color %s'), [index + 1])" @change="emit('update:modelValue', color)" />
        <span
          class="block h-8 w-8 rounded-full border-2 border-edge ring-offset-2 ring-offset-surface transition peer-checked:ring-2 peer-checked:ring-edge peer-focus-visible:ring-2 peer-focus-visible:ring-pop"
          :style="{ backgroundColor: color }"
        />
      </label>
    </div>
  </fieldset>
</template>
