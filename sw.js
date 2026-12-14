const CACHE_NAME = "kite-rga-v1";
const ASSETS = ["./", "./index.html", "./manifest.json"];

self.addEventListener("install", event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => cache.addAll(ASSETS))
  );
  self.skipWaiting();
});

self.addEventListener("activate", event => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", event => {
  // Siempre pedir en vivo las observaciones, pronósticos y mareas
  if (
    event.request.url.includes("earg-weather-proxy") ||
    event.request.url.includes("metar.json") ||
    event.request.url.includes("open-meteo.com") ||
    event.request.url.includes("tides.json")
  ) {
    return;
  }
  event.respondWith(
    fetch(event.request).catch(() => caches.match(event.request))
  );
});
