<script setup lang="ts">
import { useForm, usePage } from "@inertiajs/vue3";
import { computed, ref, watch } from "vue";
import { clearErrorsOnEdit } from "../../composables/useFieldError";
import { _ } from "../../gettext";
import type { CategoryItem, DocumentDetail, PageProps } from "../../types";
import { timedLog } from "../../utils/devlog";
import { lostSession, SESSION_LOST_MESSAGE } from "../../utils/session";
import DirtyHint from "../Ui/DirtyHint.vue";
import AppButton from "../Ui/AppButton.vue";
import DatePicker from "../Ui/DatePicker.vue";
import AppInput from "../Ui/AppInput.vue";
import AppModal from "../Ui/AppModal.vue";
import AppTextarea from "../Ui/AppTextarea.vue";
import CategoryPicker from "./CategoryPicker.vue";
import TagInput from "./TagInput.vue";

const props = defineProps<{ modelValue: boolean; document: DocumentDetail; categories: CategoryItem[]; tagSuggestions: string[] }>();
const emit = defineEmits<{ "update:modelValue": [open: boolean] }>();

const page = usePage<PageProps>();
const form = useForm({ name: "", category: "", tags: [] as string[], note: "", expiration_date: "" });
clearErrorsOnEdit(form);
const saveError = ref(""); // fallo del servidor sin error de campo (la causa está en su consola)

// El servidor devuelve los errores con el prefijo «edit.» (ver apps/documents/views.py)
const errorOf = (field: string): string | undefined => (form.errors as Record<string, string>)[`edit.${field}`];
const summaryError = computed(() => (form.hasErrors ? _("Please fix the errors below.") : saveError.value));

// Al abrir: el formulario parte de los datos actuales del documento
watch(
  () => props.modelValue,
  (open) => {
    if (!open) return;
    form.clearErrors();
    saveError.value = "";
    const doc = props.document;
    form.defaults({
      name: doc.name,
      category: doc.category.id,
      tags: doc.tags.map((tag) => tag.name),
      note: doc.note,
      expiration_date: doc.expiration_date ?? "",
    });
    form.reset();
  },
  { immediate: true },
);

function close() {
  if (!form.processing) emit("update:modelValue", false);
}

function submit() {
  saveError.value = "";
  const log = timedLog("edit", { doc: props.document.id });
  form
    .transform((data) => ({ ...data, expiration_date: data.expiration_date || null }))
    .put(`/documents/${props.document.id}/`, {
      preserveScroll: true,
      onSuccess: (done) => {
        if (lostSession(done.url)) return log.error(SESSION_LOST_MESSAGE);
        if (page.props.flash.error) {
          saveError.value = page.props.flash.error;
          log.error("el servidor no pudo guardar los cambios", { mensaje: page.props.flash.error });
          return;
        }
        log.ok("cambios guardados", { mensaje: page.props.flash.success });
        emit("update:modelValue", false);
      },
      onError: (errors) => {
        const causes = Object.entries(errors).map(([field, message]) => `${field.replace("edit.", "")}: ${message}`);
        log.error("el servidor rechazó los cambios", { causa: causes.join(" | ") });
      },
    });
}
</script>

<template>
  <AppModal :model-value="modelValue" :title="_('Edit document')" :busy="form.processing" @update:model-value="close">
    <form class="space-y-4" novalidate @submit.prevent="submit">
      <p v-if="summaryError" class="rounded-lg border-2 border-danger bg-surface px-3 py-2 text-sm font-medium text-danger" role="alert">{{ summaryError }}</p>
      <AppInput v-model="form.name" :label="_('Name')" :error="errorOf('name')" required />
      <CategoryPicker v-model="form.category" :label="_('Category')" :categories="categories" :error="errorOf('category')" />
      <TagInput v-model="form.tags" :label="_('Tags')" :suggestions="tagSuggestions" :error="errorOf('tags')" />
      <DatePicker v-model="form.expiration_date" :label="_('Expiration date (optional)')" :error="errorOf('expiration_date')" />
      <AppTextarea v-model="form.note" :label="_('Note (optional)')" :maxlength="5000" :error="errorOf('note')" />
      <div class="flex flex-col-reverse gap-2 pt-1 sm:flex-row sm:justify-end">
        <DirtyHint class="sm:mr-auto" :dirty="form.isDirty" />
        <AppButton :disabled="form.processing" @click="close">{{ _("Cancel") }}</AppButton>
        <AppButton type="submit" variant="primary" :disabled="form.processing" :loading="form.processing">{{ form.processing ? _("Saving…") : _("Save changes") }}</AppButton>
      </div>
    </form>
  </AppModal>
</template>
