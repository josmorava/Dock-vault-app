<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref } from "vue";
import type { MenuItem } from "../../types";
import Icon from "./Icon.vue";

// Menú «⋯» (popover): se abre bajo el botón, se cierra con Esc, al pulsar fuera, al hacer scroll o al elegir, y se maneja
// con flechas. Va en el <body> (Teleport) para que el recuadro de la tarjeta (overflow oculto) no lo recorte.
const props = defineProps<{ items: MenuItem[]; label: string }>();
const emit = defineEmits<{ select: [id: string] }>();

const open = ref(false);
const trigger = ref<HTMLButtonElement | null>(null);
const menu = ref<HTMLElement | null>(null);
const style = ref<Record<string, string>>({});
const ITEM_HEIGHT = 44;

function place() {
  const rect = trigger.value!.getBoundingClientRect();
  const height = props.items.length * ITEM_HEIGHT + 12;
  const right = `${Math.max(8, window.innerWidth - rect.right)}px`;
  // Si no cabe debajo, se abre hacia arriba
  style.value =
    rect.bottom + height + 8 > window.innerHeight ? { bottom: `${window.innerHeight - rect.top + 6}px`, right } : { top: `${rect.bottom + 6}px`, right };
}

// Al hacer scroll el menú acompaña a su botón; si el botón sale de la pantalla, se cierra
function follow() {
  const rect = trigger.value?.getBoundingClientRect();
  if (!rect || rect.bottom < 0 || rect.top > window.innerHeight) close();
  else place();
}

function onOutside(event: Event) {
  const target = event.target as Node;
  if (!menu.value?.contains(target) && !trigger.value?.contains(target)) close();
}
function onKey(event: KeyboardEvent) {
  if (event.key === "Escape") {
    close();
    trigger.value?.focus();
  } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
    event.preventDefault();
    const buttons = [...(menu.value?.querySelectorAll<HTMLButtonElement>("[role=menuitem]") ?? [])];
    const at = buttons.indexOf(document.activeElement as HTMLButtonElement);
    const next = event.key === "ArrowDown" ? (at + 1) % buttons.length : (at - 1 + buttons.length) % buttons.length;
    buttons[next]?.focus();
  } else if (event.key === "Tab") {
    close();
  }
}

async function toggle() {
  if (open.value) return close();
  place();
  open.value = true;
  document.addEventListener("pointerdown", onOutside, true);
  document.addEventListener("keydown", onKey);
  window.addEventListener("scroll", follow, true);
  window.addEventListener("resize", place); // un cambio de tamaño (barra del navegador móvil) recoloca, no cierra
  await nextTick();
  menu.value?.querySelector<HTMLButtonElement>("[role=menuitem]")?.focus();
}

function close() {
  open.value = false;
  document.removeEventListener("pointerdown", onOutside, true);
  document.removeEventListener("keydown", onKey);
  window.removeEventListener("scroll", follow, true);
  window.removeEventListener("resize", place);
}

function choose(id: string) {
  close();
  trigger.value?.focus();
  emit("select", id);
}

onBeforeUnmount(close);
</script>

<template>
  <!-- Una sola raíz: así `class` (posición en la tarjeta) llega al botón -->
  <span class="inline-flex">
  <button
    ref="trigger"
    type="button"
    class="relative z-10 inline-flex h-11 w-11 items-center justify-center rounded-lg border-2 border-transparent text-ink-2 hover:border-edge hover:bg-surface hover:text-ink md:h-9 md:w-9"
    :class="open ? 'border-edge bg-surface text-ink' : ''"
    aria-haspopup="menu"
    :aria-expanded="open"
    :aria-label="label"
    :title="label"
    data-testid="action-menu"
    @click="toggle"
  >
    <Icon name="more" />
  </button>
  <Teleport to="body">
    <Transition enter-active-class="transition duration-150 ease-out motion-reduce:transition-none" enter-from-class="scale-95 opacity-0" leave-active-class="transition duration-100 motion-reduce:transition-none" leave-to-class="opacity-0">
      <div v-if="open" ref="menu" role="menu" :aria-label="label" class="fixed z-[60] min-w-48 origin-top-right rounded-xl border-2 border-edge bg-surface p-1.5 shadow-hard-lg" :style="style" data-testid="action-menu-list">
        <button
          v-for="item in items"
          :key="item.id"
          type="button"
          role="menuitem"
          class="flex h-11 w-full items-center gap-2.5 rounded-lg px-3 text-left text-sm font-medium hover:bg-sunken focus-visible:bg-sunken md:h-10"
          :class="item.danger ? 'text-danger' : 'text-ink'"
          :data-testid="`menu-${item.id}`"
          @click="choose(item.id)"
        >
          <Icon v-if="item.icon" :name="item.icon as never" class="!h-4 !w-4" />{{ item.label }}
        </button>
      </div>
    </Transition>
  </Teleport>
  </span>
</template>
