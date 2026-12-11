<script setup lang="ts">
import { router, usePage } from "@inertiajs/vue3";
import { computed, nextTick, ref, watch } from "vue";
import { _, interpolate } from "../../gettext";
import type { PageProps } from "../../types";
import { type Command, filterCommands, moveIndex } from "../../utils/palette";
import AppModal from "./AppModal.vue";
import Icon from "./Icon.vue";

// Paleta de comandos (⌘/Ctrl+K): escribe y salta a cualquier sección, o busca en documentos y notas.
const open = defineModel<boolean>({ required: true });
const page = usePage<PageProps>();
const query = ref("");
const active = ref(0);
const input = ref<HTMLInputElement>();

const base = computed<Command[]>(() => {
  const list: Command[] = [
    { id: "documents", label: _("Documents"), keywords: "archivos files", href: "/documents/", hint: _("Go to") },
    { id: "notes", label: _("Notes"), keywords: "apuntes", href: "/notes/", hint: _("Go to") },
    { id: "trash", label: _("Trash"), keywords: "papelera borrados deleted", href: "/trash/", hint: _("Go to") },
    { id: "reminders", label: _("Reminders"), keywords: "avisos vencimientos", href: "/reminders/", hint: _("Go to") },
    { id: "settings", label: _("Settings"), keywords: "ajustes perfil", href: "/settings", hint: _("Go to") },
    { id: "security", label: _("Security"), keywords: "contrasena password dispositivos", href: "/settings?tab=security", hint: _("Settings") },
    { id: "data", label: _("Your data"), keywords: "descargar exportar eliminar cuenta export delete", href: "/settings?tab=data", hint: _("Settings") },
    { id: "appearance", label: _("Appearance"), keywords: "tema letra contraste density", href: "/settings?tab=appearance", hint: _("Settings") },
    { id: "upload", label: _("Upload document"), keywords: "subir nuevo", href: "/documents/?upload=1", hint: _("Action") },
    { id: "new-note", label: _("New note"), keywords: "crear nota", href: "/notes/?new=1", hint: _("Action") },
    { id: "favorites", label: _("Favorites"), keywords: "favoritos estrella", href: "/documents/?favorite=1", hint: _("Filter") },
    { id: "expiring", label: _("Expiring soon"), keywords: "vencer vencimiento", href: "/documents/?expiring=1", hint: _("Filter") },
  ];
  if (page.props.auth.user?.is_admin) {
    list.unshift({ id: "home", label: _("Home"), href: "/home/", hint: _("Go to") });
    list.push({ id: "admin", label: _("Administration"), keywords: "admin usuarios cuentas", href: "/admin-panel/", hint: _("Go to") });
  }
  return list;
});

const results = computed<Command[]>(() => {
  const found = filterCommands(base.value, query.value);
  const text = query.value.trim();
  if (!text) return found;
  const encoded = encodeURIComponent(text);
  return [
    ...found,
    { id: "search-docs", label: interpolate(_("Search documents for “%(text)s”"), { text }, true), href: `/documents/?q=${encoded}`, hint: _("Search") },
    { id: "search-notes", label: interpolate(_("Search notes for “%(text)s”"), { text }, true), href: `/notes/?q=${encoded}`, hint: _("Search") },
  ];
});

watch(open, async (isOpen) => {
  if (!isOpen) return;
  query.value = "";
  active.value = 0;
  await nextTick();
  // el <dialog> se abre justo después y enfoca su primer botón: el cursor se pone en el campo cuando ya está abierto
  setTimeout(() => input.value?.focus(), 30);
});
watch(query, () => (active.value = 0));

function run(command: Command | undefined) {
  if (!command) return;
  open.value = false;
  router.visit(command.href);
}

function onKey(event: KeyboardEvent) {
  if (event.key === "ArrowDown" || event.key === "ArrowUp") {
    event.preventDefault();
    active.value = moveIndex(active.value, event.key === "ArrowDown" ? 1 : -1, results.value.length);
    nextTick(() => document.getElementById(`palette-${active.value}`)?.scrollIntoView({ block: "nearest" }));
  } else if (event.key === "Enter") {
    event.preventDefault();
    run(results.value[active.value]);
  }
}
</script>

<template>
  <AppModal v-model="open" :title="_('Go to…')">
    <div class="space-y-3" data-testid="palette">
      <div class="relative">
        <Icon name="search" class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-3" />
        <input
          ref="input"
          v-model="query"
          type="text"
          role="combobox"
          aria-expanded="true"
          aria-controls="palette-list"
          :aria-activedescendant="results.length ? `palette-${active}` : undefined"
          :aria-label="_('Type a section or a search')"
          :placeholder="_('Type a section or a search')"
          autocomplete="off"
          autofocus
          class="h-11 w-full rounded-lg border border-line-strong bg-surface pl-10 pr-3 text-sm text-ink placeholder:text-ink-3 focus:border-2 focus:border-edge focus:pl-[39px] focus:shadow-hard-pop focus:outline-none"
          data-testid="palette-input"
          @keydown="onKey"
        />
      </div>
      <ul id="palette-list" role="listbox" class="max-h-[50vh] space-y-1 overflow-y-auto">
        <li v-for="(command, index) in results" :id="`palette-${index}`" :key="command.id" role="option" :aria-selected="index === active">
          <button
            type="button"
            class="flex min-h-11 w-full items-center justify-between gap-3 rounded-lg px-3 py-2 text-left text-sm"
            :class="index === active ? 'bg-pop font-semibold text-pop-ink' : 'hover:bg-sunken'"
            :data-testid="`palette-${command.id}`"
            @mousemove="active = index"
            @click="run(command)"
          >
            <span class="min-w-0 truncate">{{ command.label }}</span>
            <span v-if="command.hint" class="shrink-0 text-xs opacity-70">{{ command.hint }}</span>
          </button>
        </li>
        <li v-if="!results.length" class="px-3 py-4 text-sm text-ink-2">{{ _("Nothing matches.") }}</li>
      </ul>
      <p class="hidden text-xs text-ink-3 sm:block">{{ _("↑ ↓ to move · Enter to open · Esc to close") }}</p>
    </div>
  </AppModal>
</template>
