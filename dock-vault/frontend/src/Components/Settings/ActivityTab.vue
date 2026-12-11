<script setup lang="ts">
import { Link, router, usePage } from "@inertiajs/vue3";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import AppButton from "../Ui/AppButton.vue";
import AppCard from "../Ui/AppCard.vue";
import ConfirmDialog from "../Ui/ConfirmDialog.vue";
import EmptyState from "../Ui/EmptyState.vue";
import AppPager from "../Ui/AppPager.vue";
import Icon from "../Ui/Icon.vue";
import { _, interpolate, n_ } from "../../gettext";
import type { ActivityItem, DeviceItem, PageProps } from "../../types";
import { formatDateTime } from "../../utils/format";
import { clampPage, pageSizeFor, pageSlice } from "../../utils/pagination";

// Ajustes → Actividad: dispositivos con la sesión abierta y lo que pasó en la cuenta.
const props = defineProps<{ devices: DeviceItem[]; activity: ActivityItem[] }>();

const locale = computed(() => usePage<PageProps>().props.locale);
const others = computed(() => props.devices.filter((d) => !d.current));
const busy = ref(false);
const closing = ref<DeviceItem | null>(null);
const confirmingOthers = ref(false);

// El historial se muestra por páginas del tamaño que cabe en la pantalla, para no alargar la página con el scroll.
const page = ref(1);
const size = ref(pageSizeFor(window.innerHeight));
const visible = computed(() => pageSlice(props.activity, page.value, size.value));
const onResize = () => (size.value = pageSizeFor(window.innerHeight));
onMounted(() => window.addEventListener("resize", onResize));
onBeforeUnmount(() => window.removeEventListener("resize", onResize));
// Si cambia la lista o el tamaño, la página actual no puede quedar fuera de rango.
watch([() => props.activity.length, size], () => (page.value = clampPage(page.value, props.activity.length, size.value)));

const when = (iso: string) => formatDateTime(iso, locale.value);

function signOut() {
  const device = closing.value;
  if (!device) return;
  busy.value = true;
  router.post(`/settings/devices/${device.id}/signout`, {}, {
    preserveScroll: true,
    onFinish: () => {
      busy.value = false;
      closing.value = null;
    },
  });
}

function signOutOthers() {
  busy.value = true;
  router.post("/settings/devices/signout-others", {}, {
    preserveScroll: true,
    onFinish: () => {
      busy.value = false;
      confirmingOthers.value = false;
    },
  });
}
</script>

<template>
  <div class="grid max-w-5xl gap-4 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)] lg:items-start">
    <AppCard data-testid="devices">
      <div class="mb-1 flex items-center gap-2">
        <Icon name="device" class="text-ink-3" />
        <h2 class="font-display text-lg font-bold">{{ _("Connected devices") }}</h2>
      </div>
      <p class="mb-3 text-sm text-ink-2">{{ _("Browsers where your account is open. Sign out the ones you do not recognize.") }}</p>
      <ul class="divide-y divide-line">
        <li v-for="device in devices" :key="device.id" class="flex items-center gap-3 py-3" data-testid="device">
          <div class="min-w-0 flex-1">
            <p class="flex flex-wrap items-center gap-2 font-display font-semibold">
              <span class="truncate">{{ device.name }}</span>
              <span v-if="device.current" class="rounded-full border-[1.5px] border-edge bg-pop px-2 py-0.5 text-xs font-semibold text-pop-ink" data-testid="device-current">{{ _("This device") }}</span>
            </p>
            <p class="text-xs text-ink-3">
              <template v-if="device.ip">{{ device.ip }} · </template>{{ interpolate(_("Last active %(when)s"), { when: when(device.last_seen) }, true) }}
            </p>
          </div>
          <AppButton v-if="!device.current" class="shrink-0" :disabled="busy" data-testid="device-signout" @click="closing = device">{{ _("Sign out") }}</AppButton>
        </li>
      </ul>
      <AppButton v-if="others.length > 1" class="mt-3" block variant="danger" :disabled="busy" data-testid="devices-signout-others" @click="confirmingOthers = true">
        <Icon name="logout" />{{ _("Sign out all other devices") }}
      </AppButton>
    </AppCard>

    <AppCard data-testid="activity">
      <div class="mb-1 flex items-center gap-2">
        <Icon name="history" class="text-ink-3" />
        <h2 class="font-display text-lg font-bold">{{ _("Activity history") }}</h2>
      </div>
      <p class="mb-3 text-sm text-ink-2">{{ _("The latest 100 actions on your account. Older entries are removed after 180 days.") }}</p>
      <EmptyState v-if="!activity.length" kind="activity" :title="_('Nothing yet.')" />
      <ol v-else class="divide-y divide-line">
        <li v-for="entry in visible" :key="entry.id" class="py-2.5 text-sm" data-testid="activity-entry">
          <p :class="entry.action === 'login_failed' ? 'font-semibold text-danger' : ''">
            {{ entry.label }}<template v-if="entry.target">:
              <Link v-if="entry.url" :href="entry.url" class="font-semibold hover:underline">{{ entry.target }}</Link>
              <span v-else class="font-semibold">{{ entry.target }}</span>
            </template>
          </p>
          <p class="text-xs text-ink-3">
            <time :datetime="entry.at">{{ when(entry.at) }}</time><template v-if="entry.device"> · {{ entry.device }}</template><template v-if="entry.ip"> · {{ entry.ip }}</template>
          </p>
        </li>
      </ol>
      <AppPager v-model="page" :total="activity.length" :size="size" />
    </AppCard>

    <ConfirmDialog
      :model-value="closing !== null"
      :title="_('Sign out this device?')"
      :message="interpolate(_('%(device)s will go back to the sign-in page.'), { device: closing?.name ?? '' }, true)"
      :confirm-label="_('Sign out')"
      :busy="busy"
      @update:model-value="!$event && (closing = null)"
      @confirm="signOut"
    />
    <ConfirmDialog
      v-model="confirmingOthers"
      :title="_('Sign out all other devices?')"
      :message="interpolate(n_('%(count)s device will go back to the sign-in page. This one stays signed in.', '%(count)s devices will go back to the sign-in page. This one stays signed in.', others.length), { count: others.length }, true)"
      :confirm-label="_('Sign out all')"
      :busy="busy"
      @confirm="signOutOthers"
    />
  </div>
</template>
