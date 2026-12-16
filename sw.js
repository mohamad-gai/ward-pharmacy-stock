// Offline cache for the app shell. Bump VERSION whenever you upload new files.
const VERSION = 'ward-stock-v10';
const ASSETS = [
  './',
  'index.html',
  'manifest.webmanifest',
  'vendor/xlsx.full.min.js',
  'vendor/html5-qrcode.min.js',
  'catalog/drugs.json',
  'icons/icon-192.png',
  'icons/icon-512.png',
  'icons/icon-maskable-512.png'
];

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(VERSION).then((cache) => cache.addAll(ASSETS)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith('ward-stock-') && k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== self.location.origin) return;

  // Pages: network first so updates show up, fall back to cache when offline.
  if (req.mode === 'navigate') {
    // Only the app page itself is stored as the offline copy (not he/ or 404 pages).
    const path = new URL(req.url).pathname;
    const scope = new URL(self.registration.scope).pathname;
    const isApp = path === scope || path === scope + 'index.html';
    event.respondWith(
      fetch(req)
        .then((res) => {
          if (isApp && res.ok) {
            const copy = res.clone();
            caches.open(VERSION).then((c) => c.put('index.html', copy));
          }
          return res;
        })
        .catch(() => caches.match(isApp ? 'index.html' : req).then((hit) => hit || caches.match('index.html')))
    );
    return;
  }

  // Everything else: cache first.
  event.respondWith(caches.match(req).then((hit) => hit || fetch(req)));
});
