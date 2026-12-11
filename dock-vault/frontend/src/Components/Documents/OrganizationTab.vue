<script setup lang="ts">
import { router, useForm, usePage } from "@inertiajs/vue3";
import { computed, ref } from "vue";
import { _, interpolate, n_ } from "../../gettext";
import type { OrgCategory, OrgMissingCategory, OrgTag, PageProps } from "../../types";
import { timedLog } from "../../utils/devlog";
import { lostSession, SESSION_LOST_MESSAGE } from "../../utils/session";
import AppButton from "../Ui/AppButton.vue";
import AppCard from "../Ui/AppCard.vue";
import AppInput from "../Ui/AppInput.vue";
import AppSelect from "../Ui/AppSelect.vue";
import AppSticker from "../Ui/AppSticker.vue";
import ColorPicker from "../Ui/ColorPicker.vue";
import ConfirmDialog from "../Ui/ConfirmDialog.vue";
import Icon from "../Ui/Icon.vue";

// Ajustes → Organización: las categorías de cada persona (las 8 base vienen con el candado cerrado y se pueden
// renombrar, bloquear, desbloquear o eliminar) y sus etiquetas.
const props = defineProps<{ categories: OrgCategory[]; missing: OrgMissingCategory[]; tags: OrgTag[]; colors: string[]; pinLimit: number }>();
const page = usePage<PageProps>();

// Los formularios no cambian de pestaña ni de posición al enviarse
const keep = { preserveScroll: true, preserveState: true } as const;
// El servidor devuelve los errores con prefijo («org_category.name»): se leen del formulario que envió la petición
const errorOf = (form: { errors: object }, key: string): string | undefined => (form.errors as Record<string, string>)[key];
const lastColor = () => props.colors[props.colors.length - 1] ?? "";

/** Registro de consola (solo desarrollo) del resultado de una operación; la causa exacta está en el servidor. */
function track(action: string, fields: Record<string, unknown>, done?: () => void) {
  const log = timedLog(action, fields);
  return {
    ...keep,
    onSuccess: (visit: { url: string }) => {
      if (lostSession(visit.url)) return log.error(SESSION_LOST_MESSAGE);
      if (page.props.flash.error) return log.error("el servidor rechazó la operación", { mensaje: page.props.flash.error });
      log.ok("hecho", { mensaje: page.props.flash.success });
      done?.();
    },
    onError: (errors: Record<string, string>) => log.error("el servidor rechazó los datos", { causa: Object.values(errors).join(" | ") }),
  };
}

// --- categorías ---
const hasOwnCategories = computed(() => props.categories.some((c) => !c.is_base));
const newCategory = useForm({ name: "", color: lastColor() });
function addCategory() {
  newCategory.post("/settings/categories", track("category-create", { name: newCategory.name }, () => newCategory.reset("name")));
}

const editingCategory = ref<string | null>(null);
const editCategory = useForm({ name: "", color: "" });
function startEditCategory(category: OrgCategory) {
  editCategory.clearErrors();
  editCategory.defaults({ name: category.name, color: category.color });
  editCategory.reset();
  editingCategory.value = category.id;
}
function saveCategory() {
  editCategory.put(`/settings/categories/${editingCategory.value}`, track("category-update", { id: editingCategory.value }, () => (editingCategory.value = null)));
}

const deletingCategory = ref<OrgCategory | null>(null);
const deleting = ref(false);
// Con documentos se eligen la categoría a la que pasan y se borra en un paso
const moveTo = ref("");
const moveOptions = computed(() => [
  { value: "", label: _("Choose a category…") },
  ...props.categories.filter((c) => c.id !== deletingCategory.value?.id).map((c) => ({ value: c.id, label: c.name })),
]);
function askDeleteCategory(category: OrgCategory) {
  moveTo.value = "";
  deletingCategory.value = category;
}
function removeCategory() {
  const target = deletingCategory.value;
  if (!target) return;
  deleting.value = true;
  const data = target.count > 0 ? { move_to: moveTo.value } : {};
  router.delete(`/settings/categories/${target.id}`, { data, ...track("category-delete", { id: target.id, name: target.name, move_to: moveTo.value || undefined }), onFinish: () => ((deleting.value = false), (deletingCategory.value = null)) });
}

// Candado: cerrado = no se puede eliminar. Cambia al instante en pantalla, por eso el servidor no manda aviso
function toggleLock(category: OrgCategory) {
  router.put(`/settings/categories/${category.id}/lock`, { locked: !category.locked }, track("category-lock", { id: category.id, locked: !category.locked }));
}

// Atajos del menú lateral: fijar o soltar una categoría o etiqueta (al llegar al máximo, el servidor avisa)
function togglePin(kind: "categories" | "tags", item: OrgCategory | OrgTag) {
  router.put(`/settings/${kind}/${item.id}/pin`, { pinned: !item.pinned }, track(kind === "categories" ? "category-pin" : "tag-pin", { id: item.id, pinned: !item.pinned }));
}
const pinLabel = (item: OrgCategory | OrgTag) => (item.pinned ? _("Pinned to the side menu. Click to unpin.") : _("Pin to the side menu"));
const pinnedCount = computed(() => props.categories.filter((c) => c.pinned).length + props.tags.filter((t) => t.pinned).length);

// Vuelve a añadir categorías base eliminadas: una (`code`) o todas
function restore(code?: string) {
  router.post("/settings/categories/restore", code ? { code } : {}, track("category-restore", { code: code ?? "todas" }));
}

const lockHint = (category: OrgCategory) => (category.locked ? _("Locked: open the padlock to delete it.") : "");
const deleteMessage = (category: OrgCategory | null) =>
  interpolate(
    category?.is_base
      ? _("Delete the category “%(name)s”? You can add it back later from this page.")
      : _("Delete the category “%(name)s”? This cannot be undone."),
    { name: category?.name ?? "" },
    true,
  );

const moveMessage = (category: OrgCategory | null) =>
  interpolate(n_("“%(name)s” has %(count)s document. Choose the category it moves to; then “%(name)s” is deleted.", "“%(name)s” has %(count)s documents. Choose the category they move to; then “%(name)s” is deleted.", category?.count ?? 0), { name: category?.name ?? "", count: category?.count ?? 0 }, true);

// --- etiquetas ---
const editingTag = ref<string | null>(null);
const editTag = useForm({ name: "" });
function startEditTag(tag: OrgTag) {
  editTag.clearErrors();
  editTag.defaults({ name: tag.name });
  editTag.reset();
  editingTag.value = tag.id;
}
function saveTag() {
  editTag.put(`/settings/tags/${editingTag.value}`, track("tag-update", { id: editingTag.value }, () => (editingTag.value = null)));
}

const deletingTag = ref<OrgTag | null>(null);
function removeTag() {
  const target = deletingTag.value;
  if (!target) return;
  deleting.value = true;
  router.delete(`/settings/tags/${target.id}`, { ...track("tag-delete", { id: target.id, name: target.name }), onFinish: () => ((deleting.value = false), (deletingTag.value = null)) });
}
// «Borrar las que no se usan»
const unusedTags = computed(() => props.tags.filter((tag) => tag.count === 0).length);
const deletingUnused = ref(false);
function removeUnusedTags() {
  deleting.value = true;
  router.delete("/settings/tags/unused", { ...track("tags-delete-unused", { count: unusedTags.value }), onFinish: () => ((deleting.value = false), (deletingUnused.value = false)) });
}
const countLabel = (count: number) => interpolate(n_("%s document", "%s documents", count), [count]);
</script>

<template>
  <div class="grid max-w-5xl gap-6 lg:grid-cols-2">
    <section :aria-label="_('Categories')" class="space-y-4">
      <AppCard>
        <h2 class="font-display text-lg font-bold">{{ _("Categories") }}</h2>
        <p class="mt-1 text-sm text-ink-2">{{ _("Your categories start from a predefined set. Rename, recolor, lock or delete them as you need. A locked category cannot be deleted.") }}</p>

        <p class="mt-2 text-sm text-ink-2" data-testid="pin-hint">{{ interpolate(_("Pin up to %(max)s categories or tags to get them as shortcuts in the side menu (%(used)s used)."), { max: pinLimit, used: pinnedCount }, true) }}</p>

        <ul class="mt-4 divide-y divide-line">
          <li v-for="category in categories" :key="category.id" class="py-3">
            <form v-if="editingCategory === category.id" novalidate class="space-y-3" @submit.prevent="saveCategory">
              <AppInput v-model="editCategory.name" :label="_('Name')" :error="errorOf(editCategory, 'org_category.name')" required />
              <ColorPicker v-model="editCategory.color" :colors="colors" :label="_('Color')" />
              <p v-if="errorOf(editCategory, 'org_category.color')" class="text-sm text-danger" role="alert">{{ errorOf(editCategory, 'org_category.color') }}</p>
              <div class="flex gap-2">
                <AppButton type="submit" variant="primary" :disabled="editCategory.processing" :loading="editCategory.processing">{{ _("Save") }}</AppButton>
                <AppButton :disabled="editCategory.processing" @click="editingCategory = null">{{ _("Cancel") }}</AppButton>
              </div>
            </form>
            <div v-else class="flex flex-wrap items-center gap-x-3 gap-y-2">
              <div class="flex min-w-[9rem] flex-1 items-center gap-2">
                <AppSticker :color="category.color">{{ category.name }}</AppSticker>
                <span class="text-xs text-ink-2">{{ countLabel(category.count) }}</span>
              </div>
              <div class="flex gap-1.5">
                <AppButton
                  :variant="category.pinned ? 'primary' : 'secondary'"
                  class="!h-9 !w-9 !px-0 max-md:!h-11 max-md:!w-11"
                  data-testid="toggle-pin"
                  :aria-pressed="category.pinned"
                  :aria-label="pinLabel(category)"
                  :title="pinLabel(category)"
                  @click="togglePin('categories', category)"
                >
                  <Icon name="pin" class="!h-4 !w-4" />
                </AppButton>
                <AppButton
                  :variant="category.locked ? 'primary' : 'secondary'"
                  class="!h-9 !w-9 !px-0 max-md:!h-11 max-md:!w-11"
                  data-testid="toggle-lock"
                  :aria-pressed="category.locked"
                  :aria-label="category.locked ? _('Locked. Click to unlock.') : _('Unlocked. Click to lock.')"
                  :title="category.locked ? _('Locked. Click to unlock.') : _('Unlocked. Click to lock.')"
                  @click="toggleLock(category)"
                >
                  <Icon :name="category.locked ? 'lock' : 'lock-open'" class="!h-4 !w-4" />
                </AppButton>
                <AppButton class="!h-9 !px-3 max-md:!h-11" data-testid="edit-category" @click="startEditCategory(category)"><Icon name="edit" class="!h-4 !w-4" />{{ _("Edit") }}</AppButton>
                <AppButton
                  variant="danger"
                  class="!h-9 !px-3 max-md:!h-11"
                  data-testid="delete-category"
                  :disabled="category.locked"
                  :title="category.locked ? lockHint(category) : undefined"
                  @click="askDeleteCategory(category)"
                >
                  <Icon name="trash" class="!h-4 !w-4" />{{ _("Delete") }}
                </AppButton>
              </div>
            </div>
          </li>
        </ul>
        <p v-if="!hasOwnCategories" class="mt-3 text-sm text-ink-2">{{ _("You have not created your own categories yet.") }}</p>
      </AppCard>

      <AppCard v-if="missing.length" data-testid="removed-categories">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h3 class="font-display text-base font-bold">{{ _("Removed predefined categories") }}</h3>
          <AppButton v-if="missing.length > 1" class="!h-9 !px-3 max-md:!h-11" data-testid="restore-all" @click="restore()">{{ _("Restore all") }}</AppButton>
        </div>
        <ul class="mt-3 space-y-2">
          <li v-for="item in missing" :key="item.code" class="flex flex-wrap items-center justify-between gap-2">
            <AppSticker :color="item.color">{{ item.name }}</AppSticker>
            <AppButton class="!h-9 !px-3 max-md:!h-11" data-testid="restore-one" @click="restore(item.code)"><Icon name="replace" class="!h-4 !w-4" />{{ _("Restore") }}</AppButton>
          </li>
        </ul>
      </AppCard>

      <AppCard>
        <form novalidate class="space-y-3" @submit.prevent="addCategory">
          <h3 class="font-display text-base font-bold">{{ _("New category") }}</h3>
          <AppInput v-model="newCategory.name" :label="_('Name')" :error="errorOf(newCategory, 'org_category.name')" data-testid="new-category-name" required />
          <ColorPicker v-model="newCategory.color" :colors="colors" :label="_('Color')" />
          <p v-if="errorOf(newCategory, 'org_category.color')" class="text-sm text-danger" role="alert">{{ errorOf(newCategory, 'org_category.color') }}</p>
          <AppButton type="submit" variant="primary" :disabled="newCategory.processing" :loading="newCategory.processing"><Icon name="plus" />{{ _("Add category") }}</AppButton>
        </form>
      </AppCard>
    </section>

    <section :aria-label="_('Tags')">
      <AppCard>
        <h2 class="font-display text-lg font-bold">{{ _("Tags") }}</h2>
        <p class="mt-1 text-sm text-ink-2">{{ _("Tags are created when you upload or edit a document. Deleting one only removes it from your documents.") }}</p>
        <AppButton v-if="unusedTags" variant="danger" class="mt-3 !h-9 !px-3 max-md:!h-11" data-testid="delete-unused-tags" @click="deletingUnused = true">
          <Icon name="trash" class="!h-4 !w-4" />{{ interpolate(n_("Delete %s unused tag", "Delete %s unused tags", unusedTags), [unusedTags]) }}
        </AppButton>
        <p v-if="tags.length === 0" class="mt-4 text-sm text-ink-2">{{ _("You have no tags yet.") }}</p>
        <ul v-else class="mt-4 divide-y divide-line">
          <li v-for="tag in tags" :key="tag.id" class="py-3">
            <form v-if="editingTag === tag.id" novalidate class="space-y-3" @submit.prevent="saveTag">
              <AppInput v-model="editTag.name" :label="_('Name')" :error="errorOf(editTag, 'org_tag.name')" required />
              <div class="flex gap-2">
                <AppButton type="submit" variant="primary" :disabled="editTag.processing" :loading="editTag.processing">{{ _("Save") }}</AppButton>
                <AppButton :disabled="editTag.processing" @click="editingTag = null">{{ _("Cancel") }}</AppButton>
              </div>
            </form>
            <div v-else class="flex flex-wrap items-center gap-x-3 gap-y-2">
              <div class="flex min-w-[9rem] flex-1 items-center gap-2">
                <Icon name="tag" class="!h-4 !w-4 text-ink-3" />
                <span class="min-w-0 truncate font-medium">{{ tag.name }}</span>
                <span class="shrink-0 text-xs text-ink-2">{{ countLabel(tag.count) }}</span>
              </div>
              <div class="flex gap-1.5">
                <AppButton
                  :variant="tag.pinned ? 'primary' : 'secondary'"
                  class="!h-9 !w-9 !px-0 max-md:!h-11 max-md:!w-11"
                  data-testid="toggle-pin-tag"
                  :aria-pressed="tag.pinned"
                  :aria-label="pinLabel(tag)"
                  :title="pinLabel(tag)"
                  @click="togglePin('tags', tag)"
                >
                  <Icon name="pin" class="!h-4 !w-4" />
                </AppButton>
                <AppButton class="!h-9 !px-3 max-md:!h-11" data-testid="edit-tag" @click="startEditTag(tag)"><Icon name="edit" class="!h-4 !w-4" />{{ _("Rename") }}</AppButton>
                <AppButton variant="danger" class="!h-9 !px-3 max-md:!h-11" data-testid="delete-tag" @click="deletingTag = tag"><Icon name="trash" class="!h-4 !w-4" />{{ _("Delete") }}</AppButton>
              </div>
            </div>
          </li>
        </ul>
      </AppCard>
    </section>

    <ConfirmDialog
      :model-value="deletingCategory !== null"
      :title="_('Delete category')"
      :message="deletingCategory && deletingCategory.count > 0 ? moveMessage(deletingCategory) : deleteMessage(deletingCategory)"
      :confirm-label="deletingCategory && deletingCategory.count > 0 ? _('Move and delete') : _('Delete')"
      :confirm-disabled="Boolean(deletingCategory && deletingCategory.count > 0 && !moveTo)"
      :busy="deleting"
      @update:model-value="deletingCategory = null"
      @confirm="removeCategory"
    >
      <AppSelect v-if="deletingCategory && deletingCategory.count > 0" v-model="moveTo" class="mt-4" :label="_('Move its documents to')" :options="moveOptions" data-testid="move-to" />
    </ConfirmDialog>
    <ConfirmDialog
      :model-value="deletingTag !== null"
      :title="_('Delete tag')"
      :message="interpolate(n_('Delete the tag “%(name)s”? It will be removed from %(count)s document, which stays in your library.', 'Delete the tag “%(name)s”? It will be removed from %(count)s documents, which stay in your library.', deletingTag?.count ?? 0), { name: deletingTag?.name ?? '', count: deletingTag?.count ?? 0 }, true)"
      :confirm-label="_('Delete')"
      :busy="deleting"
      @update:model-value="deletingTag = null"
      @confirm="removeTag"
    />
    <ConfirmDialog
      :model-value="deletingUnused"
      :title="_('Delete unused tags')"
      :message="interpolate(n_('Delete %s tag that no document uses?', 'Delete %s tags that no document uses?', unusedTags), [unusedTags])"
      :confirm-label="_('Delete')"
      :busy="deleting"
      @update:model-value="deletingUnused = false"
      @confirm="removeUnusedTags"
    />
  </div>
</template>
