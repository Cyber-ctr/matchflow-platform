const CACHE = 'mekwok-v6';
const APP_SHELL = [
  '/',
  '/static/css/styles.css',
  '/static/css/enhancements.css',
  '/static/js/app.js',
  '/static/manifest.webmanifest',
  '/static/images/branding/mekwok-favicon.png',
  '/static/images/branding/mekwok-app-icon.png',
  '/static/images/branding/mekwok-logo-on-light.png',
  '/static/images/branding/mekwok-logo-on-navy.png',
  '/static/images/branding/mekwok-monochrome-light.png',
  '/static/icons/icon-512.png'
];

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(APP_SHELL)));
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(
      keys.filter((key) => key !== CACHE).map((key) => caches.delete(key))
    ))
  );
  self.clients.claim();
});

self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;
  const url = new URL(event.request.url);
  if (url.origin !== self.location.origin) return;

  if (url.pathname.startsWith('/static/')) {
    event.respondWith(
      caches.match(event.request).then((cached) =>
        cached || fetch(event.request).then((response) => {
          const copy = response.clone();
          caches.open(CACHE).then((cache) => cache.put(event.request, copy));
          return response;
        })
      )
    );
    return;
  }

  if (event.request.mode === 'navigate') {
    event.respondWith(
      fetch(event.request).catch(() => caches.match('/'))
    );
  }
});
