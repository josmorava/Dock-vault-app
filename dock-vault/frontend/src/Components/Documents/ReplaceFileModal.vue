<script setup lang="ts">
import { useForm, usePage } from "@inertiajs/vue3";
import { computed, ref, watch } from "vue";
import { useCancelUpload } from "../../composables/useCancelUpload";
import { _ } from "../../gettext";
import type { DocumentDetail, PageProps, UploadLimits } from "../../types";
import { timedLog } from "../../utils/devlog";
import { lostSession, SESSION_LOST_MESSAGE } from "../../utils/session";
import { formatBytes } from "../../utils/format";
import AppButton from "../Ui/AppButton.vue";
import UploadProgress from "../Ui/UploadProgress.vue";
import AppModal from "../Ui/AppModal.vue";
import FileDropzone from "./FileDropzone.vue";

const props = defineProps<{ modelValue: boolean; document: DocumentDetail; limits: UploadLimits }>();
const upload = useCancelUpload();
const emit = defineEmits<{ "update:modelValue": [open: boolean] }>();

const page = usePage<PageProps>();
const locale = computed(() => page.props.locale);
const form = useForm({ file: null as File | null });
const dropzone = ref<InstanceType<typeof FileDropzone> | null>(null);
const saveError = ref("");

// El servidor devuelve los errores con el prefijo «replace.»
const fileError = computed(() => (form.errors as Record<string, string>)["replace.file"]);
const summaryError = computed(() => (form.hasErrors ? "" : saveError.value));

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return;
    form.reset();
    form.clearErrors();
    dropzone.value?.clear();
    saveError.value = "";
  },
);

function onSelect(file: File) {
  form.clearErrors();
  form.file = file;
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
  const log = timedLog("replace", { doc: props.document.id, archivo: form.file.name, size: formatBytes(form.file.size, "en-us") });
  form.post(`/documents/${props.document.id}/replace`, {
    onCancelToken: upload.onCancelToken,
    forceFormData: true,
    preserveScroll: true,
    onSuccess: (done) => {
      if (lostSession(done.url)) return log.error(SESSION_LOST_MESSAGE);
      if (page.props.flash.error) {
        saveError.value = page.props.flash.error;
        log.error("el servidor no pudo reemplazar el archivo", { mensaje: page.props.flash.error });
        return;
      }
      log.ok("archivo reemplazado correctamente", { mensaje: page.props.flash.success });
      emit("update:modelValue", false);
    },
    onError: (errors) => log.error("el servidor rechazó el archivo", { causa: Object.values(errors).join(" | ") }),
  });
}
</script>

<template>
  <AppModal :model-value="modelValue" :title="_('Replace file')" :busy="form.processing" @update:model-value="close">
    <form class="space-y-4" novalidate @submit.prevent="submit">
      <p class="text-sm text-ink-2">{{ _("The name, category, tags and note stay the same. The previous file is deleted.") }}</p>
      <p v-if="document.has_back" class="text-sm text-ink-2">{{ _("If the new file is not a photo, the back side is removed.") }}</p>
      <p class="rounded-lg border border-line bg-sunken px-3 py-2 text-sm">
        <span class="font-display font-semibold">{{ _("Current file") }}:</span>
        {{ document.original_filename }} · {{ formatBytes(document.file_size, locale) }}
      </p>
      <p v-if="summaryError" class="rounded-lg border-2 border-danger bg-surface px-3 py-2 text-sm font-medium text-danger" role="alert">{{ summaryError }}</p>
      <FileDropzone ref="dropzone" :file="form.file" :limits="limits" :error="fileError" :locale="locale" log-action="replace" @select="onSelect" />
      <UploadProgress v-if="form.processing && form.progress" :percentage="form.progress.percentage ?? 0" @cancel="upload.cancel" />
      <div class="flex flex-col-reverse gap-2 pt-1 sm:flex-row sm:justify-end">
        <AppButton :disabled="form.processing" @click="close">{{ _("Cancel") }}</AppButton>
        <AppButton type="submit" variant="primary" :disabled="form.processing" :loading="form.processing">{{ form.processing ? _("Uploading…") : _("Replace file") }}</AppButton>
      </div>
    </form>
  </AppModal>
</template>
