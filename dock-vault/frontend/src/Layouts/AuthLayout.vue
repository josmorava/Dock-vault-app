<script setup lang="ts">
import FlashMessage from "../Components/FlashMessage.vue";
import LanguageSwitcher from "../Components/LanguageSwitcher.vue";
import ThemeToggle from "../Components/ThemeToggle.vue";
</script>

<template>
  <div class="flex min-h-screen items-center justify-center px-4 py-10">
    <div class="w-full max-w-sm">
      <div class="mb-5 flex items-center justify-end gap-2">
        <LanguageSwitcher />
        <ThemeToggle />
      </div>
      <FlashMessage />
      <slot />
    </div>
  </div>
</template>
