<script setup lang="ts">
import { computed } from "vue";
import { _, interpolate, n_ } from "../../gettext";
import { daysUntil } from "../../utils/format";
import Icon from "../Ui/Icon.vue";

// Aviso de vencimiento de una tarjeta: «Vencido» o «Vence en N días» (el servidor ya decidió el estado).
const props = defineProps<{ status: "expired" | "soon"; date: string }>();

const label = computed(() => {
  if (props.status === "expired") return _("Expired");
  const days = daysUntil(props.date);
  if (days <= 0) return _("Expires today");
  return interpolate(n_("Expires in %s day", "Expires in %s days", days), [days]);
});
</script>

<template>
  <span
    class="inline-flex items-center gap-1 rounded-full border-[1.5px] px-2 py-0.5 font-display text-xs font-semibold"
    :class="status === 'expired' ? 'border-danger bg-surface text-danger' : 'border-edge bg-brand text-brand-ink'"
  >
    <Icon name="alert" class="!h-3.5 !w-3.5" />
    {{ label }}
  </span>
</template>
