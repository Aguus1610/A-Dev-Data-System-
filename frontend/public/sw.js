// Service worker mínimo: cachea el shell para abrir sin conexión. Los POST pendientes viven en IndexedDB (src/outbox.ts).
const CACHE = "asv-shell-v1";
self.addEventListener("install", (e) => e.waitUntil(caches.open(CACHE).then((c) => c.addAll([self.registration.scope, self.registration.scope + "manifest.webmanifest"]))));
self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET" || new URL(e.request.url).pathname.includes("/api/")) return;
  e.respondWith(fetch(e.request).then((r) => { const k = r.clone(); caches.open(CACHE).then((c) => c.put(e.request, k)); return r; }).catch(() => caches.match(e.request).then((m) => m ?? Response.error())));
});
