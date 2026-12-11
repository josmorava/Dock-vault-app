<script setup lang="ts">
import { router, useForm, usePage } from "@inertiajs/vue3";
import { computed, ref, watch } from "vue";
import AppButton from "../Ui/AppButton.vue";
import AppInput from "../Ui/AppInput.vue";
import AppModal from "../Ui/AppModal.vue";
import AppSelect from "../Ui/AppSelect.vue";
import ConfirmDialog from "../Ui/ConfirmDialog.vue";
import Icon from "../Ui/Icon.vue";
import { _, interpolate, n_ } from "../../gettext";
import type { PageProps, ShareItem } from "../../types";
import { formatDateTime } from "../../utils/format";

// Compartir un documento con un enlace temporal: caducidad, descargas máximas y contraseña opcional. El enlace solo se
// muestra completo al crearlo (en el servidor solo queda su huella); para volver a darlo hay que crear otro.
const props = defineProps<{ modelValue: boolean; documentId: string; shares: ShareItem[]; created: { id: string; path: string } | null }>();
const emit = defineEmits<{ "update:modelValue": [open: boolean] }>();
const page = usePage<PageProps>();
const locale = computed(() => page.props.locale);

const form = useForm({ expires: "24h", max_downloads: "0", password: "" });
const expiries = computed(() => [
  { value: "1h", label: _("1 hour") },
  { value: "24h", label: _("24 hours") },
  { value: "7d", label: _("7 days") },
  { value: "30d", label: _("30 days") },
]);
const limits = computed(() => [
  { value: "0", label: _("No limit") },
  { value: "1", label: _("1 download") },
  { value: "5", label: _("5 downloads") },
]);

const url = computed(() => (props.created ? `${window.location.origin}${props.created.path}` : ""));
const copied = ref(false);
watch(
  () => props.created?.id,
  () => (copied.value = false),
);

function create() {
  form.transform((data) => ({ ...data, max_downloads: Number(data.max_downloads) })).post(`/documents/${props.documentId}/shares`, {
    preserveScroll: true,
    onSuccess: () => form.reset("password"),
  });
}

async function copy() {
  try {
    await navigator.clipboard.writeText(url.value);
    copied.value = true;
  } catch {
    copied.value = false;
  }
}

const revoking = ref<ShareItem | null>(null);
const busy = ref(false);
function revoke() {
  if (!revoking.value) return;
  busy.value = true;
  router.delete(`/documents/${props.documentId}/shares/${revoking.value.id}`, {
    preserveScroll: true,
    onFinish: () => {
      busy.value = false;
      revoking.value = null;
    },
  });
}

const describe = (share: ShareItem) =>
  [
    interpolate(_("Expires %(when)s"), { when: formatDateTime(share.expires_at, locale.value) }, true),
    share.max_downloads === null
      ? _("No limit")
      : interpolate(n_("%(used)s of %(max)s download used", "%(used)s of %(max)s downloads used", share.max_downloads), { used: share.downloads, max: share.max_downloads }, true),
    share.has_password ? _("Password") : "",
  ]
    .filter(Boolean)
    .join(" · ");
</script>

<template>
  <AppModal :model-value="modelValue" :title="_('Share with a link')" :busy="form.processing" @update:model-value="emit('update:modelValue', $event)">
    <div class="space-y-5" data-testid="share-modal">
      <p class="text-sm text-ink-2">{{ _("Anyone with the link can download this document until it expires or you revoke it. They do not need an account.") }}</p>

      <div v-if="created" class="space-y-2 rounded-xl border-2 border-edge bg-sunken p-3" data-testid="share-created">
        <p class="font-display text-sm font-semibold">{{ _("Your link is ready") }}</p>
        <p class="break-all rounded-lg border border-line-strong bg-surface px-3 py-2 text-xs" data-testid="share-url">{{ url }}</p>
        <div class="flex flex-wrap items-center gap-2">
          <AppButton variant="primary" data-testid="share-copy" @click="copy"><Icon :name="copied ? 'check' : 'copy'" />{{ copied ? _("Copied") : _("Copy link") }}</AppButton>
          <span class="text-xs text-ink-3">{{ _("It is shown only now. If you lose it, create another.") }}</span>
        </div>
      </div>

      <form class="space-y-4" novalidate @submit.prevent="create">
        <div class="grid gap-4 sm:grid-cols-2">
          <AppSelect v-model="form.expires" :label="_('Expires in')" :options="expiries" :error="page.props.errors['share.expires']" />
          <AppSelect v-model="form.max_downloads" :label="_('Download limit')" :options="limits" :error="page.props.errors['share.max_downloads']" />
        </div>
        <AppInput v-model="form.password" type="password" revealable :label="_('Password (optional)')" autocomplete="new-password" :hint="_('Whoever opens the link must type it.')" :error="page.props.errors['share.password']" />
        <AppButton type="submit" variant="primary" block :loading="form.processing" :disabled="form.processing" data-testid="share-create"><Icon name="link" />{{ _("Create link") }}</AppButton>
      </form>

      <div v-if="shares.length" class="space-y-2" data-testid="share-list">
        <h3 class="font-display text-sm font-semibold">{{ _("Active links") }}</h3>
        <ul class="divide-y divide-line rounded-xl border border-line">
          <li v-for="share in shares" :key="share.id" class="flex items-center gap-3 px-3 py-2.5 text-sm" data-testid="share-item">
            <span class="min-w-0 flex-1 text-xs text-ink-2">{{ describe(share) }}</span>
            <AppButton data-testid="share-revoke" @click="revoking = share">{{ _("Revoke") }}</AppButton>
          </li>
        </ul>
      </div>
    </div>
  </AppModal>
  <ConfirmDialog
    :model-value="revoking !== null"
    :title="_('Revoke this link?')"
    :message="_('Whoever has it will no longer be able to download the document.')"
    :confirm-label="_('Revoke')"
    :busy="busy"
    @update:model-value="!$event && (revoking = null)"
    @confirm="revoke"
  />
</template>
