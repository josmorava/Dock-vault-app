<script setup lang="ts">
import { _ } from "../../gettext";
import ListSkeleton from "./ListSkeleton.vue";

// Esqueleto de una pantalla entera mientras llega la siguiente (cabecera + lista), con destello suave.
</script>

<template>
  <div role="status" aria-busy="true" data-testid="page-skeleton">
    <span class="sr-only">{{ _("Loading…") }}</span>
    <div class="dv-shimmer mb-6 space-y-2.5" aria-hidden="true">
      <div class="h-9 w-56 max-w-full rounded-lg bg-sunken"></div>
      <div class="h-3.5 w-32 rounded bg-sunken"></div>
    </div>
    <div class="dv-shimmer mb-5 h-11 rounded-lg bg-sunken" aria-hidden="true"></div>
    <ListSkeleton view="list" :count="5" />
  </div>
</template>
