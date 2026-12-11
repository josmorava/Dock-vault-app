<script setup lang="ts">
import { Link, router, usePage } from "@inertiajs/vue3";
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import FlashMessage from "../Components/FlashMessage.vue";
import LanguageSwitcher from "../Components/LanguageSwitcher.vue";
import ReminderBell from "../Components/ReminderBell.vue";
import ThemeToggle from "../Components/ThemeToggle.vue";
import AppLogo from "../Components/Ui/AppLogo.vue";
import PageSkeleton from "../Components/Ui/PageSkeleton.vue";
import CommandPalette from "../Components/Ui/CommandPalette.vue";
import ShortcutsHelp from "../Components/Ui/ShortcutsHelp.vue";
import Icon from "../Components/Ui/Icon.vue";
import { adoptServerTheme } from "../composables/useTheme";
import { _ } from "../gettext";
import { loadCollapsed, saveCollapsed } from "../utils/sidebarPreference";
import { isPageVisit, SKELETON_DELAY_MS } from "../utils/navigation";
import { shortcutActive, shortcutHref } from "../utils/pinned";
import { SHORTCUT_EVENT, type ShortcutAction, shortcutFor } from "../utils/shortcuts";
import type { PageProps } from "../types";

const page = usePage<PageProps>();

const isAdmin = computed(() => !!page.props.auth.user?.is_admin);
const pinned = computed(() => page.props.pinned ?? []);

const nav = computed(() => [
  // El resumen de Inicio es del administrador; las demás cuentas entran directo a sus documentos
  ...(isAdmin.value ? [{ href: "/home/", label: _("Home"), icon: "home" as const, admin: false }] : []),
  { href: "/documents/", label: _("Documents"), icon: "documents" as const, admin: false },
  { href: "/notes/", label: _("Notes"), icon: "notes" as const, admin: false },
  { href: "/trash/", label: _("Trash"), icon: "trash" as const, admin: false },
  { href: "/settings", label: _("Settings"), icon: "settings" as const, admin: false },
  // Solo las cuentas de administrador ven este acceso; lleva el color propio de la administración
  ...(isAdmin.value ? [{ href: "/admin-panel", label: _("Administration"), icon: "shield" as const, admin: true, short: _("Admin") }] : []),
]);

// Panel lateral: abierto (iconos y texto) o reducido a iconos; se recuerda en este navegador.
const collapsed = ref(loadCollapsed());
function toggleSidebar() {
  collapsed.value = !collapsed.value;
  saveCollapsed(collapsed.value);
}

const isActive = (href: string) => page.url.startsWith(href.replace(/\/$/, ""));

function logout() {
  router.post("/logout");
}

// Atajos de teclado: la paleta y la ayuda son de todas las páginas; lo demás lo atiende la página que esté abierta
// (si ninguna lo atiende, se lleva a la sección donde sí funciona)
const palette = ref(false);
const help = ref(false);
const FALLBACK: Partial<Record<ShortcutAction, string>> = { upload: "/documents/?upload=1", "new-note": "/notes/?new=1" };

function onKey(event: KeyboardEvent) {
  const action = shortcutFor(event);
  if (!action || document.querySelector("dialog[open]")) return;
  event.preventDefault();
  if (action === "palette") palette.value = true;
  else if (action === "help") help.value = true;
  else {
    const handled = !window.dispatchEvent(new CustomEvent(SHORTCUT_EVENT, { detail: action, cancelable: true }));
    const fallback = FALLBACK[action];
    if (!handled && fallback) router.visit(fallback);
  }
}
// Esqueleto de carga: si cambiar de pantalla tarda más de un instante, se ve la forma de la página en vez de la anterior
const loadingPage = ref(false);
let skeletonTimer: ReturnType<typeof setTimeout> | undefined;
const stopSkeleton = () => {
  clearTimeout(skeletonTimer);
  skeletonTimer = undefined;
  loadingPage.value = false;
};
const offStart = router.on("start", (event) => {
  stopSkeleton();
  if (isPageVisit(event.detail.visit)) skeletonTimer = setTimeout(() => (loadingPage.value = true), SKELETON_DELAY_MS);
});
const offFinish = router.on("finish", stopSkeleton);

onMounted(() => {
  adoptServerTheme(page.props.auth.user?.theme);
  window.addEventListener("keydown", onKey);
});
onBeforeUnmount(() => {
  window.removeEventListener("keydown", onKey);
  offStart();
  offFinish();
  stopSkeleton();
});
</script>

<template>
  <div class="flex min-h-screen flex-col md:flex-row" :class="isAdmin ? 'border-t-4 border-pop' : ''" :data-admin="isAdmin">
    <aside
      :aria-label="$_('Main menu')"
      class="hidden shrink-0 flex-col justify-between gap-4 overflow-y-auto border-r border-line p-4 transition-[width] duration-200 motion-reduce:transition-none md:sticky md:top-0 md:flex md:h-screen md:self-start"
      :class="collapsed ? 'w-[4.5rem] items-center px-2' : 'w-60'"
      data-testid="sidebar"
      :data-collapsed="collapsed"
    >
      <div class="space-y-1.5" :class="collapsed ? 'flex flex-col items-center' : ''">
        <div class="flex items-center gap-2.5 px-2 pb-5 pt-1 font-display text-base font-bold" :class="collapsed ? 'justify-center px-0' : ''">
          <AppLogo class="h-7 w-7" />
          <span v-if="!collapsed">DocVault</span>
          <span v-if="isAdmin && !collapsed" class="rounded-full border-[1.5px] border-edge bg-pop px-2 py-0.5 text-[0.65rem] font-bold uppercase tracking-wide text-pop-ink" data-testid="admin-badge">{{ $_("Admin") }}</span>
        </div>
        <Link
          v-for="item in nav"
          :key="item.href"
          :href="item.href"
          class="flex items-center gap-2.5 rounded-lg border-2 py-2.5 text-sm font-medium transition-colors"
          :class="[
            collapsed ? 'justify-center px-2.5' : 'px-3',
            isActive(item.href)
              ? item.admin
                ? 'border-edge bg-pop font-bold text-pop-ink shadow-hard'
                : 'border-edge bg-brand font-bold text-brand-ink shadow-hard'
              : item.admin
                ? 'border-pop/60 text-ink hover:bg-sunken'
                : 'border-transparent text-ink-2 hover:bg-sunken hover:text-ink',
          ]"
          :title="collapsed ? item.label : undefined"
          :aria-label="collapsed ? item.label : undefined"
        >
          <Icon :name="item.icon" />
          <span v-if="!collapsed">{{ item.label }}</span>
        </Link>
        <!-- Categorías y etiquetas fijadas en Ajustes → Organización -->
        <nav v-if="pinned.length && !collapsed" :aria-label="$_('Shortcuts')" class="space-y-1 pt-4" data-testid="pinned-shortcuts">
          <p class="px-3 pb-1 font-display text-xs font-bold uppercase tracking-wide text-ink-3">{{ $_("Shortcuts") }}</p>
          <Link
            v-for="item in pinned"
            :key="`${item.kind}-${item.id}`"
            :href="shortcutHref(item)"
            class="flex min-h-10 items-center gap-2.5 rounded-lg border-2 px-3 py-2 text-sm font-medium transition-colors"
            :class="shortcutActive(item, page.url) ? 'border-edge bg-sunken font-bold text-ink' : 'border-transparent text-ink-2 hover:bg-sunken hover:text-ink'"
            :aria-current="shortcutActive(item, page.url) ? 'page' : undefined"
            :title="item.name"
            data-testid="pinned-shortcut"
          >
            <span v-if="item.kind === 'category'" class="h-3.5 w-3.5 shrink-0 rounded-full border-[1.5px] border-edge" :style="{ backgroundColor: item.color }" aria-hidden="true"></span>
            <Icon v-else name="tag" class="!h-4 !w-4 shrink-0" />
            <span class="min-w-0 truncate">{{ item.name }}</span>
          </Link>
        </nav>
      </div>
      <div class="space-y-1" :class="collapsed ? 'flex flex-col items-center' : ''">
        <button
          type="button"
          class="flex items-center gap-2.5 rounded-lg py-2.5 text-left text-sm text-ink-2 hover:bg-sunken hover:text-ink"
          :class="collapsed ? 'justify-center px-2.5' : 'w-full px-3'"
          :title="collapsed ? $_('Expand menu') : undefined"
          :aria-label="collapsed ? $_('Expand menu') : $_('Collapse menu')"
          :aria-expanded="!collapsed"
          data-testid="sidebar-toggle"
          @click="toggleSidebar"
        >
          <Icon :name="collapsed ? 'chevron-right' : 'chevron-left'" />
          <span v-if="!collapsed">{{ $_("Collapse menu") }}</span>
        </button>
        <button
          type="button"
          class="flex items-center gap-2.5 rounded-lg py-2.5 text-left text-sm text-ink-2 hover:bg-sunken hover:text-danger"
          :class="collapsed ? 'justify-center px-2.5' : 'w-full px-3'"
          :title="collapsed ? $_('Sign out') : undefined"
          :aria-label="collapsed ? $_('Sign out') : undefined"
          @click="logout"
        >
          <Icon name="logout" />
          <span v-if="!collapsed">{{ $_("Sign out") }}</span>
        </button>
      </div>
    </aside>

    <div class="flex min-w-0 flex-1 flex-col">
      <header class="flex items-center justify-between gap-2 px-4 py-4 md:justify-end">
        <div class="flex items-center gap-2 font-display text-base font-bold md:hidden">
          <AppLogo class="h-6 w-6" />
          <span :class="isAdmin ? 'hidden sm:inline' : ''">DocVault</span>
          <span v-if="isAdmin" class="rounded-full border-[1.5px] border-edge bg-pop px-2 py-0.5 text-[0.65rem] font-bold uppercase tracking-wide text-pop-ink sm:hidden" data-testid="admin-badge-mobile">{{ $_("Admin") }}</span>
        </div>
        <div class="flex items-center gap-2">
          <span v-if="isAdmin" class="hidden h-11 items-center gap-1.5 rounded-lg border-2 border-edge bg-pop px-3 sm:inline-flex font-display text-xs font-bold uppercase tracking-wide text-pop-ink md:h-10" data-testid="admin-chip"><Icon name="shield" class="!h-4 !w-4" />{{ $_("Admin") }}</span>
          <ReminderBell />
          <LanguageSwitcher />
          <ThemeToggle />
        </div>
      </header>
      <main class="flex-1 px-4 pb-28 md:pb-8 md:pr-8">
        <FlashMessage />
        <PageSkeleton v-if="loadingPage" />
        <slot v-else />
      </main>
    </div>

    <CommandPalette v-model="palette" />
    <ShortcutsHelp v-model="help" />

    <nav class="fixed inset-x-0 bottom-0 flex justify-around border-t border-line bg-surface px-2 py-2 md:hidden" style="padding-bottom: calc(0.5rem + env(safe-area-inset-bottom))">
      <Link
        v-for="item in nav"
        :key="item.href"
        :href="item.href"
        class="flex min-w-0 flex-1 flex-col items-center gap-0.5 rounded-lg border-2 px-0.5 py-1.5 text-[0.65rem] font-medium leading-tight tracking-tight"
        :class="isActive(item.href) ? (item.admin ? 'border-edge bg-pop font-bold text-pop-ink shadow-hard-sm' : 'border-edge bg-brand font-bold text-brand-ink shadow-hard-sm') : 'border-transparent text-ink-2'"
      >
        <Icon :name="item.icon" />
        <span class="max-w-full truncate">{{ item.short ?? item.label }}</span>
      </Link>
    </nav>
  </div>
</template>
