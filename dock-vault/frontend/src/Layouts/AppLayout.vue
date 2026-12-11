<script setup lang="ts">
import { Link, router, usePage } from "@inertiajs/vue3";
import { computed, onMounted } from "vue";
import FlashMessage from "../Components/FlashMessage.vue";
import LanguageSwitcher from "../Components/LanguageSwitcher.vue";
import ReminderBell from "../Components/ReminderBell.vue";
import ThemeToggle from "../Components/ThemeToggle.vue";
import AppLogo from "../Components/Ui/AppLogo.vue";
import Icon from "../Components/Ui/Icon.vue";
import { adoptServerTheme } from "../composables/useTheme";
import { _ } from "../gettext";
import type { PageProps } from "../types";

const page = usePage<PageProps>();

const nav = computed(() => [
  { href: "/documents/", label: _("Documents"), icon: "documents" as const },
  { href: "/notes/", label: _("Notes"), icon: "notes" as const },
  { href: "/trash/", label: _("Trash"), icon: "trash" as const },
  { href: "/settings", label: _("Settings"), icon: "settings" as const },
]);

const isActive = (href: string) => page.url.startsWith(href.replace(/\/$/, ""));

function logout() {
  router.post("/logout");
}

onMounted(() => adoptServerTheme(page.props.auth.user?.theme));
</script>

<template>
  <div class="flex min-h-screen flex-col md:flex-row">
    <aside class="hidden w-60 shrink-0 flex-col justify-between border-r border-line p-4 md:flex">
      <div class="space-y-1.5">
        <div class="flex items-center gap-2.5 px-2 pb-5 pt-1 font-display text-base font-bold">
          <AppLogo class="h-7 w-7" />
          DocVault
        </div>
        <Link
          v-for="item in nav"
          :key="item.href"
          :href="item.href"
          class="flex items-center gap-2.5 rounded-lg border-2 px-3 py-2.5 text-sm font-medium transition-colors"
          :class="isActive(item.href) ? 'border-edge bg-brand font-bold text-brand-ink shadow-hard' : 'border-transparent text-ink-2 hover:bg-sunken hover:text-ink'"
        >
          <Icon :name="item.icon" />
          {{ item.label }}
        </Link>
      </div>
      <button type="button" class="flex items-center gap-2.5 rounded-lg px-3 py-2.5 text-left text-sm text-ink-2 hover:bg-sunken hover:text-danger" @click="logout">
        <Icon name="logout" />
        {{ $_("Sign out") }}
      </button>
    </aside>

    <div class="flex min-w-0 flex-1 flex-col">
      <header class="flex items-center justify-between gap-2 px-4 py-4 md:justify-end">
        <div class="flex items-center gap-2 font-display text-base font-bold md:hidden">
          <AppLogo class="h-6 w-6" />
          DocVault
        </div>
        <div class="flex items-center gap-2">
          <ReminderBell />
          <LanguageSwitcher />
          <ThemeToggle />
        </div>
      </header>
      <main class="flex-1 px-4 pb-28 md:pb-8 md:pr-8">
        <FlashMessage />
        <slot />
      </main>
    </div>

    <nav class="fixed inset-x-0 bottom-0 flex justify-around border-t border-line bg-surface px-2 py-2 md:hidden" style="padding-bottom: calc(0.5rem + env(safe-area-inset-bottom))">
      <Link
        v-for="item in nav"
        :key="item.href"
        :href="item.href"
        class="flex min-w-[4.5rem] flex-col items-center gap-0.5 rounded-lg border-2 px-3 py-1.5 text-xs font-medium"
        :class="isActive(item.href) ? 'border-edge bg-brand font-bold text-brand-ink shadow-hard-sm' : 'border-transparent text-ink-2'"
      >
        <Icon :name="item.icon" />
        {{ item.label }}
      </Link>
    </nav>
  </div>
</template>
