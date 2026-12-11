{% load static %}/* DocVault · service worker (spec 03 D12–D13, spec 04 PWA).
   - Avisos: muestra las notificaciones push y abre la nota o el documento al tocarlas.
   - App instalable: si una página no carga por falta de conexión, muestra «Sin conexión».
   Solo se guarda en caché esa página (y su icono): nunca documentos, notas ni respuestas de la app. */

const CACHE = "docvault-offline-v1";
const OFFLINE_URL = "/offline";
const OFFLINE_ASSETS = [OFFLINE_URL, "{% static 'favicon/icon-192.png' %}", "{% static 'favicon/favicon.svg' %}"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches
      .open(CACHE)
      .then((cache) => cache.addAll(OFFLINE_ASSETS.map((url) => new Request(url, { cache: "reload" }))))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((key) => key.startsWith("docvault-") && key !== CACHE).map((key) => caches.delete(key))))
      .then(() => self.clients.claim()),
  );
});

// Solo las navegaciones (abrir una página): siempre de la red; si no hay red, la página guardada.
self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;
  if (request.mode === "navigate") {
    event.respondWith(fetch(request).catch(() => caches.match(OFFLINE_URL)));
    return;
  }
  // El icono de la página sin conexión, cuando no hay red
  if (OFFLINE_ASSETS.includes(new URL(request.url).pathname)) {
    event.respondWith(fetch(request).catch(() => caches.match(request)));
  }
});

self.addEventListener("push", (event) => {
  let data = {};
  try {
    data = event.data ? event.data.json() : {};
  } catch {
    data = { title: "DocVault", body: event.data ? event.data.text() : "" };
  }
  event.waitUntil(
    self.registration.showNotification(data.title || "DocVault", {
      body: data.body || "",
      icon: "{% static 'favicon/icon-192.png' %}",
      badge: "{% static 'favicon/favicon-32.png' %}",
      data: { url: data.url || "/reminders/" },
    }),
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = new URL(event.notification.data?.url || "/reminders/", self.location.origin).href;
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((windows) => {
      const open = windows.find((w) => new URL(w.url).origin === self.location.origin);
      if (open) return open.focus().then((w) => (w ? w.navigate(url) : self.clients.openWindow(url)));
      return self.clients.openWindow(url);
    }),
  );
});
