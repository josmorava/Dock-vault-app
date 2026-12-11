<script setup lang="ts">
import AppButton from "../../Components/Ui/AppButton.vue";
import AuthLayout from "../../Layouts/AuthLayout.vue";
</script>

<template>
  <AuthLayout>
    <div class="rounded-2xl border-2 border-edge bg-raised p-8 text-center shadow-hard-xl">
      <h1 class="font-display text-xl font-bold">{{ $_("Too many attempts") }}</h1>
      <p class="mb-6 mt-2 text-sm text-ink-2">{{ $_("Too many failed sign-in attempts. Try again in 1 hour.") }}</p>
      <AppButton href="/login">{{ $_("Back to sign in") }}</AppButton>
    </div>
  </AuthLayout>
</template>
