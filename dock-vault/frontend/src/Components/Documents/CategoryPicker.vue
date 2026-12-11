<script setup lang="ts">
import { useId } from "vue";
import { useFieldError } from "../../composables/useFieldError";
import type { CategoryItem } from "../../types";
import Icon from "../Ui/Icon.vue";

// Elección de categoría como stickers de color (grupo de radios accesible: flechas y Tab funcionan como un <select>).
const props = defineProps<{ modelValue: string; label: string; categories: CategoryItem[]; error?: string }>();
const { shownError, touched } = useFieldError(() => props.error);
const emit = defineEmits<{ "update:modelValue": [id: string] }>();
const name = useId();
</script>

<template>
  <fieldset class="space-y-1.5" :aria-invalid="!!shownError">
    <legend class="mb-1.5 font-display text-sm font-semibold">{{ label }}</legend>
    <div class="flex flex-wrap gap-2.5" role="presentation">
      <label v-for="category in categories" :key="category.id" class="cursor-pointer" :data-testid="`category-${category.id}`">
        <input type="radio" class="peer sr-only" :name="name" :value="category.id" :checked="modelValue === category.id" @change="touched(); emit('update:modelValue', category.id)" />
        <!-- Elegida: borde grueso, sombra dura, círculo con ✓ y color pleno. Sin elegir: borde fino y color atenuado -->
        <span
          class="inline-flex min-h-10 items-center gap-2 rounded-full border-2 px-3.5 py-1.5 font-display text-sm font-semibold text-sticker-ink transition duration-100 peer-focus-visible:ring-2 peer-focus-visible:ring-pop peer-focus-visible:ring-offset-2 peer-focus-visible:ring-offset-surface"
          :class="modelValue === category.id ? 'border-edge opacity-100 shadow-hard-sm' : 'border-line-strong opacity-60 hover:opacity-100'"
          :style="{ backgroundColor: category.color || '#DADDE0' }"
        >
          <span class="flex h-4 w-4 shrink-0 items-center justify-center rounded-full border-[1.5px] border-edge" :class="modelValue === category.id ? 'bg-edge text-surface' : 'bg-white/60'" aria-hidden="true">
            <Icon v-if="modelValue === category.id" name="check" class="!h-3 !w-3" />
          </span>
          {{ category.name }}
        </span>
      </label>
    </div>
    <p v-if="shownError" class="text-sm text-danger" role="alert">{{ shownError }}</p>
  </fieldset>
</template>
