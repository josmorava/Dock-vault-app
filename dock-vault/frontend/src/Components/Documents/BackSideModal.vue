<script setup lang="ts">
import { useForm, usePage } from "@inertiajs/vue3";
import { computed, ref, watch } from "vue";
import { useCancelUpload } from "../../composables/useCancelUpload";
import { _ } from "../../gettext";
import type { DocumentDetail, PageProps, UploadLimits } from "../../types";
import { timedLog } from "../../utils/devlog";
import { formatBytes } from "../../utils/format";
import { lostSession, SESSION_LOST_MESSAGE } from "../../utils/session";
import { photoLimits } from "../../utils/upload";
import AppButton from "../Ui/AppButton.vue";
import UploadProgress from "../Ui/UploadProgress.vue";
import AppModal from "../Ui/AppModal.vue";
import FileDropzone from "./FileDropzone.vue";

// Añadir o cambiar el reverso desde el detalle (spec 02, paso 2.10). Solo fotos; el anterior se borra.
const props = defineProps<{ modelValue: boolean; document: DocumentDetail; limits: UploadLimits }>();
const upload = useCancelUpload();
const emit = defineEmits<{ "update:modelValue": [open: boolean] }>();

const page = usePage<PageProps>();
const locale = computed(() => page.props.locale);
const form = useForm({ back: null as File | null });
const dropzone = ref<InstanceType<typeof FileDropzone> | null>(null);
const saveError = ref("");
const backLimits = computed(() => photoLimits(props.limits));
const fileError = computed(() => (form.errors as Record<string, string>)["back.back"]);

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
  form.back = file;
}

function close() {
  if (!form.processing) emit("update:modelValue", false);
}

function submit() {
  if (!form.back) {
    dropzone.value?.setError(_("Choose a file to upload."));
    return;
  }
  saveError.value = "";
  const log = timedLog("back", { doc: props.document.id, archivo: form.back.name, size: formatBytes(form.back.size, "en-us") });
  form.post(`/documents/${props.document.id}/back`, {
    onCancelToken: upload.onCancelToken,
    forceFormData: true,
    preserveScroll: true,
    onSuccess: (done) => {
      if (lostSession(done.url)) return log.error(SESSION_LOST_MESSAGE);
      if (page.props.flash.error) {
        saveError.value = page.props.flash.error;
        log.error("el servidor no pudo guardar el reverso", { mensaje: page.props.flash.error });
        return;
      }
      log.ok("reverso guardado", { mensaje: page.props.flash.success });
      emit("update:modelValue", false);
    },
    onError: (errors) => log.error("el servidor rechazó el reverso", { causa: Object.values(errors).join(" | ") }),
  });
}
</script>

<template>
  <AppModal :model-value="modelValue" :title="document.has_back ? _('Change back side') : _('Add back side')" :busy="form.processing" @update:model-value="close">
    <form class="space-y-4" novalidate @submit.prevent="submit">
      <p class="text-sm text-ink-2">{{ _("A photo of the back (for example, of an ID card). In the detail, tap the image to turn it over.") }}</p>
      <p v-if="saveError" class="rounded-lg border-2 border-danger bg-surface px-3 py-2 text-sm font-medium text-danger" role="alert">{{ saveError }}</p>
      <FileDropzone ref="dropzone" :file="form.back" :limits="backLimits" :error="fileError" :locale="locale" log-action="back" @select="onSelect" />
      <UploadProgress v-if="form.processing && form.progress" :percentage="form.progress.percentage ?? 0" @cancel="upload.cancel" />
      <div class="flex flex-col-reverse gap-2 pt-1 sm:flex-row sm:justify-end">
        <AppButton :disabled="form.processing" @click="close">{{ _("Cancel") }}</AppButton>
        <AppButton type="submit" variant="primary" :disabled="form.processing" :loading="form.processing">{{ form.processing ? _("Uploading…") : _("Save") }}</AppButton>
      </div>
    </form>
  </AppModal>
</template>
