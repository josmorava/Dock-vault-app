<script setup lang="ts">
import { useForm, usePage } from "@inertiajs/vue3";
import { computed, nextTick, ref, watch } from "vue";
import { clearErrorsOnEdit } from "../../composables/useFieldError";
import { useCancelUpload } from "../../composables/useCancelUpload";
import { _ } from "../../gettext";
import type { CategoryItem, PageProps, UploadLimits } from "../../types";
import { devLog } from "../../utils/devlog";
import { lostSession, SESSION_LOST_MESSAGE } from "../../utils/session";
import { formatBytes } from "../../utils/format";
import { isPhoto, nameFromFile, photoLimits } from "../../utils/upload";
import AppButton from "../Ui/AppButton.vue";
import DatePicker from "../Ui/DatePicker.vue";
import AppInput from "../Ui/AppInput.vue";
import UploadProgress from "../Ui/UploadProgress.vue";
import AppModal from "../Ui/AppModal.vue";
import AppTextarea from "../Ui/AppTextarea.vue";
import CategoryPicker from "./CategoryPicker.vue";
import FileDropzone from "./FileDropzone.vue";
import TagInput from "./TagInput.vue";

const props = defineProps<{ modelValue: boolean; categories: CategoryItem[]; tagSuggestions: string[]; limits: UploadLimits; initialFile?: File | null }>();
const upload = useCancelUpload();
const emit = defineEmits<{ "update:modelValue": [open: boolean] }>();

const page = usePage<PageProps>();
const locale = computed(() => page.props.locale);
const form = useForm({
  file: null as File | null,
  back: null as File | null, // reverso opcional, solo si el archivo es una foto
  name: "",
  category: "",
  tags: [] as string[],
  note: "",
  expiration_date: "",
});
clearErrorsOnEdit(form);
const nameTouched = ref(false);
const dropzone = ref<InstanceType<typeof FileDropzone> | null>(null);
const backDropzone = ref<InstanceType<typeof FileDropzone> | null>(null);
const backLimits = computed(() => photoLimits(props.limits));
// El reverso siempre se ve; se bloquea si el archivo elegido no es una foto (PDF, Word, Excel)
const backLocked = computed(() => !!form.file && !isPhoto(form.file.name));

// El servidor devuelve los errores con el prefijo «upload.» (ver apps/documents/views.py)
const errorOf = (field: string): string | undefined => (form.errors as Record<string, string>)[`upload.${field}`];
const saveError = ref(""); // fallo del servidor sin error de campo (la causa exacta está en su consola)
const summaryError = computed(() => (form.hasErrors ? _("Please fix the errors below.") : saveError.value));

// Al abrir la ventana: formulario limpio y primera categoría elegida
watch(
  () => props.modelValue,
  async (open) => {
    if (!open) return;
    form.reset();
    form.clearErrors();
    nameTouched.value = false;
    dropzone.value?.clear();
    backDropzone.value?.clear();
    saveError.value = "";
    form.category = props.categories[0]?.id ?? "";
    // Soltado sobre la ventana: pasa por las mismas comprobaciones que si se hubiera elegido en la zona de soltar
    if (props.initialFile) {
      await nextTick();
      dropzone.value?.choose(props.initialFile);
    }
  },
);

function onSelect(file: File) {
  form.clearErrors("upload.file" as never);
  form.file = file;
  if (!isPhoto(file.name)) form.back = null; // un PDF o un Word no llevan reverso
  if (!nameTouched.value) form.name = nameFromFile(file.name);
}

function onSelectBack(file: File) {
  form.clearErrors("upload.back" as never);
  form.back = file;
}

function close() {
  if (!form.processing) emit("update:modelValue", false);
}

function submit() {
  if (!form.file) {
    dropzone.value?.setError(_("Choose a file to upload."));
    return;
  }
  saveError.value = "";
  const started = performance.now();
  const fields = { archivo: form.file.name, size: formatBytes(form.file.size, "en-us"), reverso: form.back ? form.back.name : "no" };
  devLog("info", "upload", "enviando archivo", fields);
  form.post("/documents/", {
    onCancelToken: upload.onCancelToken,
    forceFormData: true,
    preserveScroll: true,
    onSuccess: (done) => {
      const ms = Math.round(performance.now() - started);
      if (lostSession(done.url)) return devLog("error", "upload", SESSION_LOST_MESSAGE, { ...fields, ms });
      if (page.props.flash.error) {
        saveError.value = page.props.flash.error;
        // El servidor respondió sin errores de campo pero no pudo guardar: la causa exacta está en su consola
        devLog("error", "upload", "el servidor no pudo guardar el documento", { ...fields, mensaje: page.props.flash.error, ms });
        return;
      }
      devLog("info", "upload", "documento subido correctamente", { ...fields, mensaje: page.props.flash.success, ms });
      emit("update:modelValue", false);
    },
    onError: (errors) => {
      const causes = Object.entries(errors).map(([field, message]) => `${field.replace("upload.", "")}: ${message}`);
      devLog("error", "upload", "el servidor rechazó el documento", { ...fields, causa: causes.join(" | "), ms: Math.round(performance.now() - started) });
    },
  });
}
</script>

<template>
  <AppModal :model-value="modelValue" :title="_('Upload document')" :busy="form.processing" @update:model-value="close">
    <form class="space-y-4" novalidate @submit.prevent="submit">
      <p v-if="summaryError" class="rounded-lg border-2 border-danger bg-surface px-3 py-2 text-sm font-medium text-danger" role="alert">{{ summaryError }}</p>

      <FileDropzone ref="dropzone" :file="form.file" :limits="limits" :error="errorOf('file')" :locale="locale" log-action="upload" @select="onSelect" />

      <div data-testid="upload-back" :data-locked="backLocked || undefined">
        <div class="mb-1.5 flex items-center justify-between gap-2">
          <p class="font-display text-sm font-semibold" :class="backLocked ? 'text-ink-3' : ''">{{ _("Back side (optional)") }}</p>
          <button v-if="form.back" type="button" class="text-xs font-medium text-ink-2 underline hover:text-ink" @click="form.back = null">{{ _("Remove") }}</button>
        </div>
        <FileDropzone ref="backDropzone" :file="form.back" :limits="backLimits" :error="errorOf('back')" :locale="locale" :disabled="backLocked" log-action="upload" @select="onSelectBack" />
        <p v-if="backLocked" class="mt-1 text-xs text-ink-3">{{ _("Only photos (JPG, PNG or HEIC) can have a back side.") }}</p>
      </div>

      <AppInput v-model="form.name" :label="_('Name')" :error="errorOf('name')" required @update:model-value="nameTouched = true" />
      <CategoryPicker v-model="form.category" :label="_('Category')" :categories="categories" :error="errorOf('category')" />
      <TagInput v-model="form.tags" :label="_('Tags')" :suggestions="tagSuggestions" :error="errorOf('tags')" />
      <DatePicker v-model="form.expiration_date" :label="_('Expiration date (optional)')" :error="errorOf('expiration_date')" />
      <AppTextarea v-model="form.note" :label="_('Note (optional)')" :maxlength="5000" :error="errorOf('note')" />

      <UploadProgress v-if="form.processing && form.progress" :percentage="form.progress.percentage ?? 0" @cancel="upload.cancel" />

      <div class="flex flex-col-reverse gap-2 pt-1 sm:flex-row sm:justify-end">
        <AppButton :disabled="form.processing" @click="close">{{ _("Cancel") }}</AppButton>
        <AppButton type="submit" variant="primary" :disabled="form.processing" :loading="form.processing">{{ form.processing ? _("Uploading…") : _("Upload") }}</AppButton>
      </div>
    </form>
  </AppModal>
</template>
