<script setup lang="ts">
import { useForm, usePage } from "@inertiajs/vue3";
import { computed, ref } from "vue";
import DocumentFlip from "../../Components/Documents/DocumentFlip.vue";
import FullscreenViewer from "../../Components/Documents/FullscreenViewer.vue";
import AppButton from "../../Components/Ui/AppButton.vue";
import AppInput from "../../Components/Ui/AppInput.vue";
import AppLogo from "../../Components/Ui/AppLogo.vue";
import Icon from "../../Components/Ui/Icon.vue";
import LoadingShimmer from "../../Components/Ui/LoadingShimmer.vue";
import AuthLayout from "../../Layouts/AuthLayout.vue";
import { _, interpolate } from "../../gettext";
import type { PageProps } from "../../types";
import { formatBytes, formatDateTime } from "../../utils/format";

// Página pública de un enlace temporal: enseña el documento y deja descargarlo. La foto se ve (con reverso, zoom y giro)
// como en el detalle; un PDF, en la propia página; Word, Excel y demás, con su icono y la descarga. Con contraseña,
// no se ve nada hasta escribirla.
const props = defineProps<{
  available: boolean;
  name?: string;
  extension?: string;
  size?: number;
  has_password?: boolean;
  locked?: boolean;
  expires_at?: string;
  preview?: "image" | "pdf" | null;
  has_back?: boolean;
}>();
const page = usePage<PageProps>();
const form = useForm({ password: "" });
const expires = computed(() => (props.expires_at ? interpolate(_("Available until %(when)s"), { when: formatDateTime(props.expires_at, page.props.locale) }, true) : ""));

// Todo cuelga de la dirección del enlace (`/s/<clave>`); no hay otras rutas del documento
const base = computed(() => page.url.split("?")[0]);
const viewUrl = computed(() => `${base.value}/view`);
const backUrl = computed(() => `${base.value}/back`);
const downloadUrl = computed(() => `${base.value}/file`);
const backDownloadUrl = computed(() => `${base.value}/back?download=1`);

const flips = computed(() => props.preview === "image" && !!props.has_back);
const angle = ref(0); // cara visible, compartida con la pantalla completa
const fullscreen = ref(false);
const loaded = ref(false);
const showPdf = ref(false);

function unlock() {
  form.post(`${base.value}/unlock`, { onFinish: () => form.reset("password") });
}

// PDF: en pantallas anchas se despliega aquí; en el móvil, el visor del navegador lo abre mejor en otra pestaña
function viewPdf(event: MouseEvent) {
  if (!window.matchMedia("(min-width: 768px)").matches) return;
  event.preventDefault();
  showPdf.value = !showPdf.value;
}
</script>

<template>
  <AuthLayout wide>
    <div class="rounded-2xl border-2 border-edge bg-raised p-5 shadow-hard-xl sm:p-6" data-testid="share-page">
      <div class="mb-4 flex items-center gap-2.5 font-display text-2xl font-bold tracking-tight"><AppLogo class="h-8 w-8" /> DocVault</div>

      <div v-if="!available" class="flex items-start gap-3 rounded-xl border-2 border-edge bg-sunken p-4" role="alert" data-testid="share-unavailable">
        <Icon name="alert" class="mt-0.5 shrink-0 text-danger" />
        <div class="space-y-1">
          <h1 class="font-display text-lg font-semibold">{{ $_("This link is not available") }}</h1>
          <p class="text-sm text-ink-2">{{ $_("It may have expired, been used up or been revoked. Ask the person who shared it for a new one.") }}</p>
        </div>
      </div>

      <template v-else>
        <p class="text-sm text-ink-2">{{ $_("Someone shared a document with you:") }}</p>
        <h1 class="mt-1 break-words font-display text-2xl font-bold tracking-tight" data-testid="share-name">{{ name }}</h1>
        <p class="mb-4 mt-1 text-xs text-ink-3">{{ formatBytes(size ?? 0, page.props.locale) }} · {{ expires }}</p>

        <!-- Con contraseña: hasta escribirla bien no se enseña ni se descarga nada -->
        <form v-if="locked" class="space-y-4" novalidate data-testid="share-locked" @submit.prevent="unlock">
          <div class="flex items-start gap-3 rounded-xl border-2 border-edge bg-sunken p-4">
            <Icon name="lock" class="mt-0.5 shrink-0" />
            <p class="text-sm text-ink-2">{{ $_("This document is protected with a password.") }}</p>
          </div>
          <AppInput v-model="form.password" type="password" revealable :label="$_('Password')" autocomplete="off" :error="page.props.errors['share.password']" required />
          <AppButton type="submit" variant="primary" block :loading="form.processing" :disabled="form.processing" data-testid="share-unlock"><Icon name="lock-open" />{{ $_("Unlock document") }}</AppButton>
        </form>

        <template v-else>
          <div class="mb-4 flex flex-wrap gap-3">
            <AppButton variant="primary" :href="downloadUrl" external data-testid="share-download"><Icon name="download" />{{ $_("Download") }}</AppButton>
            <AppButton v-if="preview === 'pdf'" :href="viewUrl" external new-tab data-testid="share-view-pdf" @click="viewPdf">
              <Icon :name="showPdf ? 'eye-off' : 'eye'" />{{ showPdf ? $_("Hide the preview") : $_("View on this page") }}
            </AppButton>
          </div>

          <!-- Foto: la misma vista que el detalle (voltear, pantalla completa con zoom y giro) -->
          <div v-if="preview === 'image'" class="relative overflow-hidden rounded-xl border border-line bg-thumb" :class="loaded ? '' : 'min-h-[40vh]'" :aria-busy="!loaded" data-testid="share-image">
            <LoadingShimmer v-if="!loaded" />
            <DocumentFlip v-if="flips" v-model:angle="angle" :front="viewUrl" :back="backUrl" :alt="name ?? ''" hint img-class="mx-auto max-h-[70vh] w-full object-contain" class="transition-opacity duration-300" :class="loaded ? 'opacity-100' : 'opacity-0'" @loaded="loaded = true" />
            <img v-else :src="viewUrl" :alt="name" class="mx-auto max-h-[70vh] w-full object-contain transition-opacity duration-300" :class="loaded ? 'opacity-100' : 'opacity-0'" @load="loaded = true" @error="loaded = true" />
            <button type="button" class="absolute bottom-3 right-3 inline-flex h-11 w-11 items-center justify-center rounded-full border-2 border-edge bg-surface/90 text-ink shadow-sm backdrop-blur hover:bg-surface" :title="$_('Full screen')" :aria-label="$_('Full screen')" data-testid="share-fullscreen" @click="fullscreen = true">
              <Icon name="expand" />
            </button>
          </div>

          <!-- PDF desplegado en la página -->
          <div v-else-if="preview === 'pdf' && showPdf" class="overflow-hidden rounded-xl border border-line bg-thumb" data-testid="share-pdf">
            <iframe :src="viewUrl" :title="name" class="h-[72vh] w-full border-0"></iframe>
          </div>

          <!-- PDF, Word, Excel y demás: un icono discreto con la extensión -->
          <div v-else class="flex flex-col items-center gap-2 rounded-xl border border-line bg-thumb px-6 py-10 text-center" data-testid="share-file-icon">
            <Icon name="file" class="!h-12 !w-12 text-ink-3" />
            <span v-if="extension" class="rounded-md border-2 border-edge bg-surface px-2 py-0.5 font-display text-xs font-bold">{{ extension }}</span>
            <p v-if="!preview" class="max-w-xs text-sm text-ink-2">{{ $_("There is no preview for this file type. Download it to open it.") }}</p>
          </div>

        </template>
      </template>
    </div>

    <FullscreenViewer v-if="preview === 'image' && !locked" v-model="fullscreen" v-model:angle="angle" kind="image" :src="viewUrl" :back="flips ? backUrl : undefined" :title="name ?? ''" :download="downloadUrl" :back-download="flips ? backDownloadUrl : undefined" />
  </AuthLayout>
</template>
