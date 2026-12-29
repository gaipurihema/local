const CACHE_NAME = 'local-vizag-v13';
const APP_ASSETS = [
  './',
  './index.html',
  './local-voices.html',
  './travel-agent.html',
  './saved.html',
  './story-detail.html',
  './voice-assistant.html',
  './contributor-recorder.html',
  './manifest.json',
  './assets/icons/icon.svg',
  './assets/css/responsive.css',
  './assets/js/data.js',
  './assets/js/app.js',
  './assets/images/yarada-headland.jpg',
  './assets/images/kurupam-spice-merchant.jpg',
  './assets/images/etikoppaka-artisan.jpg',
  './assets/images/rk-beach-kursura.jpg',
  './assets/images/punugulu-street-food.jpg'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE_NAME).then(function (cache) {
      return cache.addAll(APP_ASSETS).catch(function () {
        return Promise.resolve();
      });
    })
  );
  self.skipWaiting();
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(
        keys
          .filter(function (key) { return key !== CACHE_NAME; })
          .map(function (key) { return caches.delete(key); })
      );
    })
  );
  self.clients.claim();
});

self.addEventListener('fetch', function (event) {
  if (event.request.method !== 'GET') return;
  const url = event.request.url;
  // Always hit the live backend for API requests
  if (url.indexOf('/api/') !== -1) return;

  // Network-first for all same-origin pages & assets so navigation and updates always work,
  // with ignoreSearch: true fallback so ?id=... and ?from=... routes work offline too.
  event.respondWith(
    fetch(event.request)
      .then(function (response) {
        if (response && response.status === 200 && response.type === 'basic') {
          const copy = response.clone();
          caches.open(CACHE_NAME).then(function (cache) {
            cache.put(event.request, copy);
          });
        }
        return response;
      })
      .catch(function () {
        return caches.match(event.request, { ignoreSearch: true }).then(function (cached) {
          if (cached) return cached;
          if (event.request.mode === 'navigate') {
            return caches.match('./index.html');
          }
          return Response.error();
        });
      })
  );
});
