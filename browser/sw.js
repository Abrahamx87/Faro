/* Faro: service worker de la edición web. Guarda la aplicación y el motor para
   usarlos sin conexión. Nunca guarda ni intercepta archivos del usuario: los
   análisis ocurren en un Web Worker y no pasan por la red. */
const VERSION = '__FARO_VERSION__';
const ASSETS = __FARO_ASSETS__;
const CACHE = `faro-${VERSION}`;

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(ASSETS)));
});

self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(
    keys.filter(key => key.startsWith('faro-') && key !== CACHE).map(key => caches.delete(key)))));
});

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET' || new URL(request.url).origin !== self.location.origin) return;
  event.respondWith(caches.open(CACHE).then(async cache => {
    const cached = await cache.match(request, {ignoreSearch: true});
    if (cached) return cached;
    if (request.mode === 'navigate') {
      try { return await fetch(request); }
      catch (_) { return (await cache.match('./index.html')) || Response.error(); }
    }
    return fetch(request);
  }));
});
