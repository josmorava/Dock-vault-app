<script setup lang="ts">
type IconName = "documents" | "notes" | "settings" | "search" | "sun" | "moon" | "plus" | "logout" | "star" | "lock" | "alert" | "close" | "upload" | "file" | "calendar" | "chevron-down" | "download" | "arrow-left" | "external" | "edit" | "trash" | "replace" | "check" | "grid" | "list" | "tag" | "eye" | "eye-off" | "lock-open" | "chevron-left" | "chevron-right" | "bell" | "expand" | "flip" | "restore" | "history" | "device" | "key" | "install" | "more" | "rotate" | "zoom-in" | "zoom-out" | "share" | "undo" | "minus" | "sliders" | "shield" | "users" | "link" | "copy" | "mail" | "chart" | "command" | "home" | "pin";
defineProps<{ name: IconName }>();

// Iconos de trazo (24×24) incluidos en el código para no depender de un paquete ni de un CDN
const paths: Record<IconName, string> = {
  documents: "M7 3h7l5 5v13H7zM14 3v5h5M10 13h6M10 17h6",
  notes: "M4 20h4L19 9l-4-4L4 16zM13 7l4 4",
  settings: "M4 7h10M18 7h2M4 17h2M10 17h10M14 4v6M6 14v6",
  search: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4",
  sun: "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19M5 19l1.5-1.5M17.5 6.5L19 5",
  moon: "M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z",
  plus: "M12 5v14M5 12h14",
  logout: "M10 4H5v16h5M15 8l4 4-4 4M19 12H9",
  star: "M12 3l2.6 5.6 6 .7-4.5 4.1 1.2 6L12 16.5 6.7 19.4l1.2-6L3.4 9.3l6-.7z",
  lock: "M6 11h12v9H6zM8 11V8a4 4 0 0 1 8 0v3",
  "lock-open": "M6 11h12v9H6zM8 11V8a4 4 0 0 1 7.6-1.7",
  alert: "M12 3l10 18H2zM12 10v5M12 18v.5",
  close: "M6 6l12 12M18 6L6 18",
  upload: "M12 16V4M7 9l5-5 5 5M4 20h16",
  file: "M7 3h7l5 5v13H7zM14 3v5h5",
  calendar: "M4 6h16v14H4zM4 10h16M8 3v4M16 3v4",
  "chevron-down": "M6 9l6 6 6-6",
  "chevron-left": "M15 6l-6 6 6 6",
  "chevron-right": "M9 6l6 6-6 6",
  bell: "M6 16v-5a6 6 0 0 1 12 0v5l2 2H4zM10 21h4",
  expand: "M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5",
  flip: "M12 3v18M8 7l-4 5 4 5M16 7l4 5-4 5",
  restore: "M4 10h11a5 5 0 0 1 0 10h-4M8 6l-4 4 4 4",
  history: "M12 4a8 8 0 1 1-7.4 5M4 4v5h5M12 8v4l3 2",
  device: "M3 5h18v11H3zM8 20h8M12 16v4",
  key: "M8 16a4 4 0 1 1 3.5-6L21 10v4h-3v3h-3v-3h-3.5A4 4 0 0 1 8 16zM7 12h.01",
  install: "M12 3v11M7 9l5 5 5-5M5 15v5h14v-5",
  more: "M5 11.2a.8.8 0 1 0 0 1.6.8.8 0 0 0 0-1.6zM12 11.2a.8.8 0 1 0 0 1.6.8.8 0 0 0 0-1.6zM19 11.2a.8.8 0 1 0 0 1.6.8.8 0 0 0 0-1.6z",
  rotate: "M20 11a8 8 0 1 0-2.3 5.7M20 4v7h-7",
  "zoom-in": "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4M8 11h6M11 8v6",
  "zoom-out": "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4M8 11h6",
  share: "M18 8a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM6 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM18 22a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM8.6 13.5l6.8 4M15.4 6.5l-6.8 4",
  undo: "M9 14L4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3",
  minus: "M5 12h14",
  sliders: "M4 7h10M18 7h2M4 17h2M10 17h10M14 4v6M6 14v6",
  download: "M12 4v12M7 11l5 5 5-5M4 20h16",
  "arrow-left": "M19 12H5M11 6l-6 6 6 6",
  external: "M14 4h6v6M20 4l-9 9M18 14v6H4V6h6",
  edit: "M4 20h4L19 9l-4-4L4 16zM13 7l4 4",
  trash: "M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6",
  replace: "M20 12a8 8 0 1 1-2.3-5.7M20 4v5h-5",
  check: "M5 13l4 4L19 7",
  grid: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z",
  list: "M4 6h16M4 12h16M4 18h16",
  tag: "M3 12V4h8l10 10-8 8zM7.5 8.5h.01",
  eye: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z",
  shield: "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6zM9 12l2 2 4-4",
  users: "M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM2.5 20a6.5 6.5 0 0 1 13 0M16 4.3a3.5 3.5 0 0 1 0 6.4M18 14a6.5 6.5 0 0 1 3.5 6",
  link: "M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1",
  copy: "M9 9h11v11H9zM5 15V4h11",
  mail: "M3 6h18v12H3zM3 7l9 7 9-7",
  chart: "M4 20V4M4 20h16M8 16v-4M12 16V8M16 16v-6",
  command: "M9 6a3 3 0 1 0-3 3h12a3 3 0 1 0-3-3v12a3 3 0 1 0 3-3H6a3 3 0 1 0 3 3z",
  home: "M4 11l8-7 8 7M6 10v10h12V10",
  pin: "M9 4h6M10 4v6l-3 4h10l-3-4V4M12 14v6",
  "eye-off": "M3 3l18 18M10.6 5.1A9.7 9.7 0 0 1 12 5c6 0 10 7 10 7a17 17 0 0 1-3.2 3.9M6.6 6.6A17 17 0 0 0 2 12s4 7 10 7a9.6 9.6 0 0 0 4.4-1M9.9 9.9a3 3 0 0 0 4.2 4.2",
};
</script>

<template>
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="h-5 w-5 shrink-0" aria-hidden="true">
    <path :d="paths[name]" />
  </svg>
</template>
