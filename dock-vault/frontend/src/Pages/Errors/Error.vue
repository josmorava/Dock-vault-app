<script setup lang="ts">
import AppButton from "../../Components/Ui/AppButton.vue";
import AuthLayout from "../../Layouts/AuthLayout.vue";

defineProps<{ status: number; title: string; message: string }>();
</script>

<template>
  <AuthLayout>
    <div class="rounded-2xl border-2 border-edge bg-raised p-8 text-center shadow-hard-xl">
      <p class="font-display text-6xl font-bold tracking-tight">{{ status }}</p>
      <h1 class="mt-2 font-display text-xl font-bold">{{ title }}</h1>
      <p class="mb-6 mt-2 text-sm text-ink-2">{{ message }}</p>
      <AppButton href="/documents/" variant="primary">{{ $_("Back to Documents") }}</AppButton>
    </div>
  </AuthLayout>
</template>
