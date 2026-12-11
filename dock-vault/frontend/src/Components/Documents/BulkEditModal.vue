<script setup lang="ts">
import { router, usePage } from "@inertiajs/vue3";
import { computed, ref, watch } from "vue";
import { _, interpolate, n_ } from "../../gettext";
import type { CategoryItem, PageProps } from "../../types";
import AppButton from "../Ui/AppButton.vue";
import AppModal from "../Ui/AppModal.vue";
import AppSelect from "../Ui/AppSelect.vue";
import TagInput from "./TagInput.vue";

// Edición en lote de la selección: cambia la categoría y/o añade etiquetas a todos los documentos elegidos.
const props = defineProps<{ modelValue: boolean; ids: string[]; categories: CategoryItem[]; tagSuggestions: string[] }>();
const emit = defineEmits<{ "update:modelValue": [open: boolean]; done: [] }>();
const page = usePage<PageProps>();

const category = ref("");
const tags = ref<string[]>([]);
const busy = ref(false);
const options = computed(() => [{ value: "", label: _("Do not change") }, ...props.categories.map((c) => ({ value: c.id, label: c.name }))]);
const empty = computed(() => !category.value && tags.value.length === 0);
const summary = computed(() => interpolate(n_("This will change %s document.", "This will change %s documents.", props.ids.length), [props.ids.length]));
const error = computed(() => page.props.flash.error);

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return;
    category.value = "";
    tags.value = [];
  },
);

function save() {
  if (empty.value) return;
  busy.value = true;
  router.post(
    "/documents/bulk-update",
    { ids: props.ids, category: category.value || null, add_tags: tags.value },
    {
      preserveScroll: true,
      preserveState: true,
      onSuccess: () => {
        if (page.props.flash.error) return;
        emit("update:modelValue", false);
        emit("done");
      },
      onFinish: () => (busy.value = false),
    },
  );
}
</script>

<template>
  <AppModal :model-value="modelValue" :title="_('Edit selected')" :busy="busy" @update:model-value="emit('update:modelValue', $event)">
    <form class="space-y-4" novalidate data-testid="bulk-edit" @submit.prevent="save">
      <p class="text-sm text-ink-2">{{ summary }}</p>
      <p v-if="error" class="rounded-lg border-2 border-danger bg-surface px-3 py-2 text-sm font-medium text-danger" role="alert">{{ error }}</p>
      <AppSelect v-model="category" :label="_('Category')" :options="options" />
      <TagInput v-model="tags" :label="_('Add tags')" :suggestions="tagSuggestions" />
      <p class="text-xs text-ink-3">{{ _("Tags you add are kept alongside the ones each document already has.") }}</p>
      <div class="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        <AppButton :disabled="busy" @click="emit('update:modelValue', false)">{{ _("Cancel") }}</AppButton>
        <AppButton type="submit" variant="primary" :disabled="busy || empty" :loading="busy" data-testid="bulk-edit-save">{{ _("Apply") }}</AppButton>
      </div>
    </form>
  </AppModal>
</template>
