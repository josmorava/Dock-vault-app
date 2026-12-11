<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from "vue";

// Comprobación anti-robots de Cloudflare Turnstile. Solo se monta si el servidor trae la clave del sitio; el widget
// entrega un token que viaja con el formulario. `reset()` lo renueva tras un envío fallido.
const props = defineProps<{ siteKey: string }>();
const emit = defineEmits<{ "update:modelValue": [token: string] }>();

interface TurnstileApi {
  render: (el: HTMLElement, options: Record<string, unknown>) => string;
  reset: (id?: string) => void;
  remove: (id?: string) => void;
}
const host = ref<HTMLElement>();
let widgetId: string | undefined;
const SCRIPT = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";

function api(): TurnstileApi | undefined {
  return (window as unknown as { turnstile?: TurnstileApi }).turnstile;
}

function load(): Promise<void> {
  if (api()) return Promise.resolve();
  return new Promise((resolve, reject) => {
    const existing = document.querySelector<HTMLScriptElement>(`script[src="${SCRIPT}"]`);
    const script = existing ?? Object.assign(document.createElement("script"), { src: SCRIPT, async: true });
    script.addEventListener("load", () => resolve());
    script.addEventListener("error", () => reject(new Error("turnstile")));
    if (!existing) document.head.appendChild(script);
  });
}

function reset() {
  emit("update:modelValue", "");
  if (widgetId) api()?.reset(widgetId);
}
defineExpose({ reset });

onMounted(async () => {
  try {
    await load();
    if (!host.value) return;
    widgetId = api()?.render(host.value, {
      sitekey: props.siteKey,
      callback: (token: string) => emit("update:modelValue", token),
      "expired-callback": () => emit("update:modelValue", ""),
      "error-callback": () => emit("update:modelValue", ""),
    });
  } catch {
    emit("update:modelValue", "");
  }
});
onBeforeUnmount(() => {
  if (widgetId) api()?.remove(widgetId);
});
</script>

<template>
  <div ref="host" data-testid="turnstile" />
</template>
