<script setup lang="ts">
import { router, useForm, usePage } from "@inertiajs/vue3";
import { computed, ref, watch } from "vue";
import { clearErrorsOnEdit } from "../../composables/useFieldError";
import { _ } from "../../gettext";
import type { NoteItem, NoteLimits, PageProps } from "../../types";
import { devLog, timedLog } from "../../utils/devlog";
import { formatCount, isDirty, type NoteDraft, nearLimit, nowForInput } from "../../utils/notes";
import { lostSession, SESSION_LOST_MESSAGE } from "../../utils/session";
import DirtyHint from "../Ui/DirtyHint.vue";
import AppButton from "../Ui/AppButton.vue";
import DatePicker from "../Ui/DatePicker.vue";
import AppInput from "../Ui/AppInput.vue";
import AppModal from "../Ui/AppModal.vue";
import AppTextarea from "../Ui/AppTextarea.vue";
import ConfirmDialog from "../Ui/ConfirmDialog.vue";
import Icon from "../Ui/Icon.vue";

// Crear (note = null) o editar una nota. Si se cierra con cambios sin guardar, pregunta antes de descartarlos.
const props = defineProps<{ modelValue: boolean; note: NoteItem | null; limits: NoteLimits }>();
const emit = defineEmits<{ "update:modelValue": [open: boolean] }>();

const page = usePage<PageProps>();
const locale = computed(() => page.props.locale);
const EMPTY: NoteDraft = { title: "", content: "", due_date: "", remind_at: "" };
const form = useForm({ ...EMPTY });
clearErrorsOnEdit(form);
const initial = ref<NoteDraft>({ ...EMPTY });
const minReminder = ref(nowForInput());
const saveError = ref(""); // fallo del servidor sin error de campo (la causa está en su consola)
const confirmingDiscard = ref(false);
const confirmingDelete = ref(false);
const deleting = ref(false);

// El servidor devuelve los errores con el prefijo «note.» (ver apps/notes/views.py)
const errorOf = (field: string): string | undefined => (form.errors as Record<string, string>)[`note.${field}`];
const summaryError = computed(() => (form.hasErrors ? _("Please fix the errors below.") : saveError.value));
const dirty = computed(() => isDirty(initial.value, { title: form.title, content: form.content, due_date: form.due_date, remind_at: form.remind_at }));
const counter = computed(() => formatCount(form.content.length, props.limits.content, locale.value));
const busy = computed(() => form.processing || deleting.value);
// «Guardado» tras editar una nota (se apaga solo al seguir escribiendo)
const saved = computed(() => form.recentlySuccessful && !dirty.value);

// Al abrir: el formulario parte de la nota (o en blanco si es nueva)
watch(
  () => props.modelValue,
  (open) => {
    if (!open) return;
    form.clearErrors();
    saveError.value = "";
    confirmingDiscard.value = false;
    confirmingDelete.value = false;
    const note = props.note;
    initial.value = { title: note?.title ?? "", content: note?.content ?? "", due_date: note?.due_date ?? "", remind_at: note?.remind_at ?? "" };
    minReminder.value = nowForInput();
    form.defaults({ ...initial.value });
    form.reset();
  },
  { immediate: true },
);

function close() {
  emit("update:modelValue", false);
}

// X, Esc o clic fuera: con cambios sin guardar pregunta primero
function requestClose() {
  if (busy.value) return;
  if (dirty.value) confirmingDiscard.value = true;
  else close();
}

function discard() {
  confirmingDiscard.value = false;
  close();
}

function submit() {
  saveError.value = "";
  const editing = props.note;
  const action = editing ? "note-edit" : "note-create";
  const log = timedLog(action, { note: editing?.id, chars: form.content.length });
  const options = {
    preserveScroll: true,
    onSuccess: (done: { url: string }) => {
      if (lostSession(done.url)) return log.error(SESSION_LOST_MESSAGE);
      if (page.props.flash.error) {
        saveError.value = page.props.flash.error;
        log.error("el servidor no pudo guardar la nota", { mensaje: page.props.flash.error });
        return;
      }
      log.ok("nota guardada", { mensaje: page.props.flash.success });
      if (!editing) return close();
      // Al editar la ventana sigue abierta: queda «Guardado» y lo escrito pasa a ser lo nuevo de partida
      initial.value = { title: form.title, content: form.content, due_date: form.due_date, remind_at: form.remind_at };
      form.defaults({ ...initial.value });
      form.reset();
    },
    onError: (errors: Record<string, string>) => {
      const causes = Object.entries(errors).map(([field, message]) => `${field.replace("note.", "")}: ${message}`);
      log.error("el servidor rechazó la nota", { causa: causes.join(" | ") });
    },
  };
  // fecha vacía = sin fecha
  const request = form.transform((data) => ({ ...data, due_date: data.due_date || null, remind_at: data.remind_at || null }));
  if (editing) request.put(`/notes/${editing.id}/`, options);
  else request.post("/notes/", options);
}

function remove() {
  const editing = props.note;
  if (!editing) return;
  deleting.value = true;
  const log = timedLog("note-delete", { note: editing.id });
  router.delete(`/notes/${editing.id}/`, {
    preserveScroll: true,
    onSuccess: (done) => {
      if (lostSession(done.url)) return log.error(SESSION_LOST_MESSAGE);
      log.ok("nota eliminada", { mensaje: page.props.flash.success });
      close();
    },
    onError: () => {
      log.error("no se pudo eliminar la nota");
      devLog("error", "note-delete", "revisa la consola del servidor para ver la causa", { note: editing.id });
    },
    onFinish: () => {
      deleting.value = false;
      confirmingDelete.value = false;
    },
  });
}
</script>

<template>
  <AppModal :model-value="modelValue" :title="note ? _('Edit note') : _('New note')" :busy="busy" @update:model-value="requestClose">
    <form class="space-y-4" novalidate @submit.prevent="submit">
      <p v-if="summaryError" class="rounded-lg border-2 border-danger bg-surface px-3 py-2 text-sm font-medium text-danger" role="alert">{{ summaryError }}</p>
      <AppInput v-model="form.title" :label="_('Title')" :error="errorOf('title')" :maxlength="limits.title" required data-testid="note-title" />
      <div>
        <AppTextarea v-model="form.content" :label="_('Content (optional)')" :rows="8" :maxlength="limits.content" :error="errorOf('content')" data-testid="note-content" />
        <p class="mt-1 text-right text-xs" :class="nearLimit(form.content.length, limits.content) ? 'font-semibold text-danger' : 'text-ink-3'" aria-live="polite" data-testid="note-counter">{{ counter }}</p>
      </div>
      <div class="grid gap-4 sm:grid-cols-2">
        <DatePicker v-model="form.due_date" :label="_('Due date (optional)')" :error="errorOf('due_date')" data-testid="note-due" />
        <AppInput v-model="form.remind_at" type="datetime-local" :min="minReminder" :label="_('Remind me on (optional)')" :error="errorOf('remind_at')" data-testid="note-remind" />
      </div>
      <p class="-mt-2 text-xs text-ink-3">{{ _("You will get a notice in the app and, if you turn them on in Settings, a notification on this device.") }}</p>
      <div class="flex flex-col-reverse gap-2 pt-1 sm:flex-row sm:items-center">
        <AppButton v-if="note" variant="danger" class="sm:mr-auto" :disabled="busy" data-testid="note-delete" @click="confirmingDelete = true"><Icon name="trash" />{{ _("Delete") }}</AppButton>
        <DirtyHint :class="note ? '' : 'sm:mr-auto'" :dirty="dirty" :saved="saved" />
        <AppButton :disabled="busy" @click="requestClose">{{ _("Cancel") }}</AppButton>
        <AppButton type="submit" variant="primary" :disabled="busy" :loading="form.processing" data-testid="note-save">{{ form.processing ? _("Saving…") : note ? _("Save changes") : _("Create note") }}</AppButton>
      </div>
    </form>
  </AppModal>

  <ConfirmDialog v-model="confirmingDelete" :title="_('Move to the trash?')" :message="_('The note will go to the trash. You can restore it for 30 days.')" :confirm-label="_('Move to trash')" :busy="deleting" @confirm="remove" />
  <ConfirmDialog v-model="confirmingDiscard" :title="_('Discard changes?')" :message="_('You have unsaved changes. If you close this window, they will be lost.')" :confirm-label="_('Discard')" @confirm="discard" />
</template>
