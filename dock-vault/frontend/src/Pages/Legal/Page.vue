<script setup lang="ts">
import { Link, usePage } from "@inertiajs/vue3";
import { computed } from "vue";
import FlashMessage from "../../Components/FlashMessage.vue";
import LanguageSwitcher from "../../Components/LanguageSwitcher.vue";
import ThemeToggle from "../../Components/ThemeToggle.vue";
import AppLogo from "../../Components/Ui/AppLogo.vue";
import { legalDoc, type LegalKind } from "../../legal/content";
import type { PageProps } from "../../types";

// Términos y privacidad: páginas públicas (se leen antes de crear la cuenta).
const props = defineProps<{ doc: LegalKind; version: string; contact?: string }>();
const page = usePage<PageProps>();
const content = computed(() => legalDoc(props.doc, page.props.locale));
const other = computed<LegalKind>(() => (props.doc === "terms" ? "privacy" : "terms"));
const otherTitle = computed(() => legalDoc(other.value, page.props.locale).title);
</script>

<template>
  <div class="mx-auto min-h-screen max-w-3xl px-4 py-6 md:py-10">
    <header class="mb-6 flex items-center justify-between gap-2">
      <Link href="/login" class="flex items-center gap-2.5 font-display text-lg font-bold"><AppLogo class="h-7 w-7" /> DocVault</Link>
      <div class="flex items-center gap-2"><LanguageSwitcher /><ThemeToggle /></div>
    </header>
    <FlashMessage />
    <article class="rounded-2xl border-2 border-edge bg-raised p-5 shadow-hard-lg sm:p-8" :data-testid="`legal-${doc}`">
      <h1 class="font-display text-3xl font-bold tracking-tight">{{ content.title }}</h1>
      <p class="mt-1 text-xs text-ink-3">{{ $_("Version") }} {{ version }}</p>
      <p class="mt-4 text-ink-2">{{ content.intro }}</p>
      <section v-for="(section, i) in content.sections" :key="i" class="mt-6">
        <h2 class="font-display text-lg font-bold">{{ i + 1 }}. {{ section.heading }}</h2>
        <p v-for="(paragraph, j) in section.body" :key="j" class="mt-2 text-sm leading-relaxed text-ink-2">{{ paragraph }}</p>
      </section>
      <p v-if="contact" class="mt-6 text-sm text-ink-2">{{ $_("Contact") }}: <a :href="`mailto:${contact}`" class="font-semibold underline">{{ contact }}</a></p>
    </article>
    <p class="mt-4 flex flex-wrap justify-between gap-2 text-sm">
      <Link :href="`/${other}`" class="font-medium text-ink-2 underline-offset-2 hover:underline">{{ otherTitle }}</Link>
      <Link href="/login" class="font-medium text-ink-2 underline-offset-2 hover:underline">{{ $_("Back to sign in") }}</Link>
    </p>
  </div>
</template>
