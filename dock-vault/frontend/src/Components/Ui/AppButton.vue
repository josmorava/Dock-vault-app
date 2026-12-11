<script setup lang="ts">
import { Link } from "@inertiajs/vue3";
import { computed } from "vue";

const props = withDefaults(
  defineProps<{
    variant?: "primary" | "secondary" | "danger";
    href?: string;
    /** Enlace normal del navegador (descargas, pestañas nuevas): no navega con Inertia. */
    external?: boolean;
    newTab?: boolean;
    type?: "button" | "submit";
    disabled?: boolean;
    /** Ocupado: muestra un anillo girando, bloquea el botón y lo anuncia como «ocupado» a los lectores de pantalla. */
    loading?: boolean;
    block?: boolean;
  }>(),
  { variant: "secondary", type: "button" },
);

// Botón del estilo híbrido: borde grueso + sombra dura; al pasar se levanta y al pulsar se hunde.
const classes = computed(() => [
  "inline-flex h-11 select-none items-center justify-center gap-2 rounded-lg border-2 border-edge px-4",
  "font-display text-sm font-bold shadow-hard transition-all duration-100",
  "hover:-translate-x-0.5 hover:-translate-y-0.5 hover:shadow-hard-lg",
  "active:translate-x-[3px] active:translate-y-[3px] active:shadow-none",
  "motion-reduce:hover:translate-x-0 motion-reduce:hover:translate-y-0 motion-reduce:active:translate-x-0 motion-reduce:active:translate-y-0",
  "focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-[3px] focus-visible:outline-pop",
  "disabled:pointer-events-none disabled:opacity-60",
  props.loading ? "cursor-progress" : "",
  props.block ? "w-full" : "",
  { primary: "bg-brand text-brand-ink", secondary: "bg-surface text-ink", danger: "bg-surface text-danger" }[props.variant],
]);
</script>

<template>
  <a v-if="href && external" :href="href" :class="classes" :target="newTab ? '_blank' : undefined" :rel="newTab ? 'noopener noreferrer' : undefined"><slot /></a>
  <Link v-else-if="href" :href="href" :class="classes"><slot /></Link>
  <button v-else :type="type" :disabled="disabled || loading" :aria-busy="loading || undefined" :class="classes">
    <span v-if="loading" class="dv-ring h-4 w-4 shrink-0 rounded-full border-2 border-current border-t-transparent" aria-hidden="true" data-testid="button-spinner"></span>
    <!-- Cargando: el icono del botón se oculta y su lugar lo ocupa el anillo; el texto se queda -->
    <span class="inline-flex items-center gap-2" :class="loading ? '[&>svg]:hidden' : ''"><slot /></span>
  </button>
</template>
