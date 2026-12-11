<script setup lang="ts">
import { router, usePage } from "@inertiajs/vue3";
import { computed, ref, watch } from "vue";
import BackSideModal from "../../Components/Documents/BackSideModal.vue";
import DocumentFlip from "../../Components/Documents/DocumentFlip.vue";
import EditDocumentModal from "../../Components/Documents/EditDocumentModal.vue";
import ExpiryBadge from "../../Components/Documents/ExpiryBadge.vue";
import LoadingShimmer from "../../Components/Ui/LoadingShimmer.vue";
import FullscreenViewer from "../../Components/Documents/FullscreenViewer.vue";
import ReplaceFileModal from "../../Components/Documents/ReplaceFileModal.vue";
import ShareModal from "../../Components/Documents/ShareModal.vue";
import AppButton from "../../Components/Ui/AppButton.vue";
import Breadcrumbs from "../../Components/Ui/Breadcrumbs.vue";
import AppCard from "../../Components/Ui/AppCard.vue";
import AppChip from "../../Components/Ui/AppChip.vue";
import ConfirmDialog from "../../Components/Ui/ConfirmDialog.vue";
import AppSticker from "../../Components/Ui/AppSticker.vue";
import Icon from "../../Components/Ui/Icon.vue";
import AppLayout from "../../Layouts/AppLayout.vue";
import { _, interpolate } from "../../gettext";
import type { CategoryItem, DocumentDetail, PageProps, ShareItem, UploadLimits } from "../../types";
import { devLog, timedLog } from "../../utils/devlog";
import { formatBytes, formatDateTime, formatDay } from "../../utils/format";
import { recalledList } from "../../utils/listMemory";
import { markReturn } from "../../utils/scrollMemory";
import { lostSession, SESSION_LOST_MESSAGE } from "../../utils/session";
import { withViewTransition } from "../../utils/viewTransition";

const props = defineProps<{
  document: DocumentDetail;
  categories: CategoryItem[];
  tag_suggestions: string[];
  upload_limits: UploadLimits;
  shares: ShareItem[];
  new_share: { id: string; path: string } | null;
}>();
const page = usePage<PageProps>();
const locale = computed(() => page.props.locale);

// Todas son rutas autenticadas del propio servidor: el archivo solo se ve con la sesión del dueño
const fileUrl = computed(() => `/documents/${props.document.id}/file`);
const downloadUrl = computed(() => `/documents/${props.document.id}/download`);
const thumbnailUrl = computed(() => `/documents/${props.document.id}/thumbnail`);
// `updated_at` en la URL: al cambiar el reverso, el navegador no reutiliza la imagen anterior
const backSideUrl = computed(() => `/documents/${props.document.id}/back?v=${encodeURIComponent(props.document.updated_at)}`);
const backDownloadUrl = computed(() => `/documents/${props.document.id}/back?download=1`);
const flipsToBack = computed(() => props.document.preview === "image" && props.document.has_back);

// «Documentos › Nombre»: la miga vuelve a la lista con sus filtros y en el mismo punto de la página
const crumbs = computed(() => [{ label: _("Documents"), href: recalledList() }, { label: props.document.name }]);

// `?edit=1` (menú «⋯» de la lista): abre «Editar» de entrada y deja la URL limpia
const editing = ref(new URLSearchParams(window.location.search).get("edit") === "1");
if (editing.value) window.history.replaceState(window.history.state, "", window.location.pathname);
const replacing = ref(false);
// Al crear un enlace, el servidor devuelve la página con `new_share`: el diálogo sigue abierto para copiarlo
const sharing = ref(props.new_share !== null);
watch(
  () => props.new_share?.id,
  (id) => id && (sharing.value = true),
);
const confirmingDelete = ref(false);
const deleting = ref(false);
const editingBack = ref(false);
const confirmingBackRemoval = ref(false);
const removingBack = ref(false);
const fullscreen = ref(false);
// La imagen llega por una URL firmada y tarda: mientras tanto se ve una animación de carga
const previewLoaded = ref(false);
const previewLoading = computed(() => props.document.preview === "image" && !previewLoaded.value);
// Pantalla completa con una View Transition leve; el nombre compartido lo lleva uno solo a la vez
function openFullscreen() {
  withViewTransition(() => {
    fullscreen.value = true;
  });
}
const angle = ref(0); // cara visible (frente/reverso), compartida con la pantalla completa

function removeBack() {
  removingBack.value = true;
  const log = timedLog("back", { doc: props.document.id });
  router.delete(`/documents/${props.document.id}/back`, {
    preserveScroll: true,
    onSuccess: (done) => {
      if (lostSession(done.url)) return log.error(SESSION_LOST_MESSAGE);
      angle.value = 0;
      log.ok("reverso quitado");
    },
    onError: () => log.error("no se pudo quitar el reverso"),
    onFinish: () => {
      removingBack.value = false;
      confirmingBackRemoval.value = false;
    },
  });
}

function toggleFavorite() {
  const log = timedLog("favorite", { doc: props.document.id });
  router.post(`/documents/${props.document.id}/favorite`, {}, {
    preserveScroll: true,
    onSuccess: (done) => (lostSession(done.url) ? log.error(SESSION_LOST_MESSAGE) : log.ok("favorito cambiado")),
    onError: () => log.error("no se pudo cambiar el favorito"),
  });
}

function remove() {
  deleting.value = true;
  const log = timedLog("delete", { doc: props.document.id, name: props.document.name });
  router.delete(`/documents/${props.document.id}/`, {
    onSuccess: (done) => (lostSession(done.url) ? log.error(SESSION_LOST_MESSAGE) : log.ok("documento eliminado", { mensaje: page.props.flash.success })),
    onError: () => {
      log.error("no se pudo eliminar");
      devLog("error", "delete", "revisa la consola del servidor para ver la causa", { doc: props.document.id });
    },
    onFinish: () => {
      deleting.value = false;
      confirmingDelete.value = false;
    },
  });
}
</script>

<template>
  <AppLayout>
    <Breadcrumbs :items="crumbs" @navigate="markReturn()" />

    <header class="mb-5">
      <div class="flex items-start gap-3">
        <h1 class="min-w-0 flex-1 break-words font-display text-3xl font-bold tracking-tight md:text-4xl">{{ document.name }}</h1>
        <span v-if="document.is_favorite" class="mt-1.5"><Icon name="star" class="!h-7 !w-7 fill-fav stroke-edge" /><span class="sr-only">{{ _("Favorite") }}</span></span>
      </div>
      <div class="mt-3 flex flex-wrap items-center gap-2">
        <AppSticker :color="document.category.color">{{ document.category.name }}</AppSticker>
        <ExpiryBadge v-if="document.expiry_status && document.expiration_date" :status="document.expiry_status" :date="document.expiration_date" />
      </div>
    </header>

    <div class="grid gap-6 lg:grid-cols-[minmax(0,1fr)_21rem]">
      <section :aria-label="_('Preview')" class="min-w-0">
        <div
          class="relative overflow-hidden rounded-xl border border-line bg-thumb"
          :class="previewLoading ? 'min-h-[45vh]' : ''"
          :style="document.preview === 'image' && !fullscreen ? { viewTransitionName: 'doc-preview' } : undefined"
          :aria-busy="previewLoading"
        >
          <LoadingShimmer v-if="previewLoading" />
          <DocumentFlip v-if="flipsToBack" v-model:angle="angle" :front="fileUrl" :back="backSideUrl" :alt="document.name" hint img-class="mx-auto max-h-[75vh] w-full object-contain" class="transition-opacity duration-300" :class="previewLoaded ? 'opacity-100' : 'opacity-0'" @loaded="previewLoaded = true" />
          <img v-else-if="document.preview === 'image'" :src="fileUrl" :alt="document.name" class="mx-auto max-h-[75vh] w-full object-contain transition-opacity duration-300" :class="previewLoaded ? 'opacity-100' : 'opacity-0'" @load="previewLoaded = true" @error="previewLoaded = true" />

          <template v-else-if="document.preview === 'pdf'">
            <!-- Visor incrustado solo en pantallas anchas; en móvil, miniatura y botón «Abrir» -->
            <iframe :src="fileUrl" :title="document.name" class="hidden h-[75vh] w-full border-0 md:block" />
            <div class="flex flex-col items-center gap-4 p-6 md:hidden">
              <img v-if="document.has_thumbnail" :src="thumbnailUrl" alt="" class="max-h-72 rounded-lg border border-line" />
              <AppButton :href="fileUrl" external new-tab><Icon name="external" />{{ _("Open PDF") }}</AppButton>
            </div>
          </template>

          <div v-else class="flex flex-col items-center gap-3 px-6 py-16 text-center">
            <Icon name="file" class="!h-12 !w-12 text-ink-3" />
            <span class="rounded-md border-2 border-edge bg-surface px-2 py-0.5 font-display text-xs font-bold">{{ document.extension }}</span>
            <p class="max-w-xs text-sm text-ink-2">{{ _("There is no preview for this file type. Download it to open it.") }}</p>
          </div>

          <!-- Pantalla completa (en móvil el PDF ya tiene «Abrir PDF») -->
          <button
            v-if="document.preview"
            type="button"
            class="absolute bottom-3 right-3 h-10 w-10 items-center justify-center rounded-full border-2 border-edge bg-surface/90 text-ink shadow-sm backdrop-blur hover:bg-surface focus-visible:outline focus-visible:outline-2 focus-visible:outline-edge"
            :class="document.preview === 'pdf' ? 'hidden md:inline-flex' : 'inline-flex'"
            :title="_('Full screen')"
            :aria-label="_('Full screen')"
            data-testid="fullscreen-open"
            @click="openFullscreen"
          >
            <Icon name="expand" />
          </button>
        </div>
      </section>

      <aside class="min-w-0 space-y-4" :aria-label="_('Document details')">
        <!-- Acciones: una columna en móvil y en la barra lateral; dos columnas ordenadas en tamaños intermedios -->
        <div class="grid gap-3 sm:grid-cols-2 md:grid-cols-1 [&_a]:w-full [&_a]:justify-center [&_button]:w-full [&_button]:justify-center" data-testid="doc-actions">
        <div class="contents">
          <AppButton variant="primary" :href="downloadUrl" external><Icon name="download" />{{ _("Download") }}</AppButton>
          <!-- En móvil, el PDF ya trae su propio botón «Abrir PDF» en la vista previa -->
          <span v-if="document.preview" :class="document.preview === 'pdf' ? 'hidden md:block' : 'block'">
            <AppButton :href="fileUrl" external new-tab><Icon name="external" />{{ _("Open in a new tab") }}</AppButton>
          </span>
        </div>
        <div class="contents">
          <AppButton data-testid="share" @click="sharing = true"><Icon name="link" />{{ _("Share with a link") }}<span v-if="shares.length" class="rounded-full border-[1.5px] border-edge bg-pop px-1.5 text-xs text-pop-ink">{{ shares.length }}</span></AppButton>
          <AppButton data-testid="edit" @click="editing = true"><Icon name="edit" />{{ _("Edit") }}</AppButton>
          <AppButton data-testid="replace" @click="replacing = true"><Icon name="replace" />{{ _("Replace file") }}</AppButton>
          <AppButton data-testid="favorite" :aria-pressed="document.is_favorite" @click="toggleFavorite">
            <Icon name="star" :class="document.is_favorite ? 'fill-fav stroke-edge' : ''" />{{ document.is_favorite ? _("Remove from favorites") : _("Add to favorites") }}
          </AppButton>
        </div>
        <div v-if="document.can_have_back" class="contents">
          <AppButton data-testid="back-edit" @click="editingBack = true"><Icon name="flip" />{{ document.has_back ? _("Change back side") : _("Add back side") }}</AppButton>
          <template v-if="document.has_back">
            <AppButton :href="backDownloadUrl" external><Icon name="download" />{{ _("Download back side") }}</AppButton>
            <AppButton data-testid="back-remove" @click="confirmingBackRemoval = true"><Icon name="trash" />{{ _("Remove back side") }}</AppButton>
          </template>
        </div>
        <div class="contents">
          <AppButton variant="danger" class="sm:col-span-2 md:col-span-1" data-testid="delete" @click="confirmingDelete = true"><Icon name="trash" />{{ _("Delete") }}</AppButton>
        </div>
        </div>

        <AppCard>
          <dl class="space-y-3 text-sm">
            <div>
              <dt class="font-display font-semibold">{{ _("Tags") }}</dt>
              <dd class="mt-1.5 flex flex-wrap gap-1.5">
                <AppChip v-for="tag in document.tags" :key="tag.id">{{ tag.name }}</AppChip>
                <span v-if="!document.tags.length" class="text-ink-2">{{ _("No tags") }}</span>
              </dd>
            </div>
            <div>
              <dt class="font-display font-semibold">{{ _("Expiration date") }}</dt>
              <dd class="mt-1 text-ink-2">{{ document.expiration_date ? formatDay(document.expiration_date, locale) : _("No expiration date") }}</dd>
            </div>
            <div>
              <dt class="font-display font-semibold">{{ _("Size") }}</dt>
              <dd class="mt-1 text-ink-2">{{ formatBytes(document.file_size, locale) }}</dd>
            </div>
            <div>
              <dt class="font-display font-semibold">{{ _("Uploaded") }}</dt>
              <dd class="mt-1 text-ink-2">{{ formatDateTime(document.created_at, locale) }}</dd>
            </div>
            <div>
              <dt class="font-display font-semibold">{{ _("Original file") }}</dt>
              <dd class="mt-1 break-all text-ink-2">{{ document.original_filename }}</dd>
            </div>
          </dl>
          <!-- Datos que casi nadie necesita: plegados para no confundir -->
          <details class="group mt-3 border-t border-line pt-3 text-sm" data-testid="technical-details">
            <summary class="flex cursor-pointer list-none items-center gap-1 font-display font-semibold text-ink-2 hover:text-ink [&::-webkit-details-marker]:hidden">
              <Icon name="chevron-right" class="!h-4 !w-4 transition-transform group-open:rotate-90" />{{ _("Technical details") }}
            </summary>
            <dl class="mt-2 space-y-3">
              <div>
                <dt class="font-display font-semibold">{{ _("File type") }}</dt>
                <dd class="mt-1 break-all text-ink-2">{{ document.file_type }}</dd>
              </div>
              <div>
                <dt class="font-display font-semibold">{{ _("SHA-256 fingerprint") }}</dt>
                <dd class="mt-1 break-all font-mono text-xs text-ink-2">{{ document.sha256 }}</dd>
                <dd class="mt-1 text-xs text-ink-3">{{ _("A unique code calculated from the file's content: the same file always gives the same code. It is used to detect duplicates and to check that the file has not changed.") }}</dd>
              </div>
            </dl>
          </details>
        </AppCard>

        <AppCard>
          <h2 class="mb-1.5 font-display text-sm font-semibold">{{ _("Note") }}</h2>
          <p v-if="document.note" class="whitespace-pre-wrap break-words text-sm">{{ document.note }}</p>
          <p v-else class="text-sm text-ink-2">{{ _("No note") }}</p>
        </AppCard>
      </aside>
    </div>

    <EditDocumentModal v-model="editing" :document="document" :categories="categories" :tag-suggestions="tag_suggestions" />
    <ReplaceFileModal v-model="replacing" :document="document" :limits="upload_limits" />
    <ShareModal v-model="sharing" :document-id="document.id" :shares="shares" :created="new_share" />
    <BackSideModal v-model="editingBack" :document="document" :limits="upload_limits" />
    <FullscreenViewer
      v-if="document.preview"
      v-model="fullscreen"
      v-model:angle="angle"
      :kind="document.preview"
      :src="fileUrl"
      :back="flipsToBack ? backSideUrl : undefined"
      :title="document.name"
      :download="downloadUrl"
      :back-download="backDownloadUrl"
    />
    <ConfirmDialog
      v-model="confirmingBackRemoval"
      :title="_('Remove back side')"
      :message="_('Remove the back side of this document? The front stays.')"
      :confirm-label="_('Remove')"
      :busy="removingBack"
      @confirm="removeBack"
    />
    <ConfirmDialog
      v-model="confirmingDelete"
      :title="_('Move to the trash?')"
      :message="interpolate(_('“%(name)s” will go to the trash. You can restore it for 30 days.'), { name: document.name }, true)"
      :confirm-label="_('Move to trash')"
      :busy="deleting"
      @confirm="remove"
    />
  </AppLayout>
</template>
