// NEX Launcher mobile PWA service worker
var CACHE = 'nex-mobile-v4.0.16';
var CORE = [
  './',
  'mobile.html',
  'index.html',
  'market.html',
  'skin.html',
  'feedback.html',
  'faq.html',
  'manifest.webmanifest',
  'icon-192.png',
  'icon-512.png',
  'skins/steve.png',
  'skins/alex.png',
  'skins/nex.png',
  'skins/shadow.png',
  'skins/star.png',
  'skins/lava.png',
  'skins/jade.png',
  'skins/ice.png',
  'skins/gold.png'
];

self.addEventListener('install', function (e) {
  e.waitUntil(
    caches.open(CACHE).then(function (c) {
      return Promise.all(CORE.map(function (u) {
        return c.add(u).catch(function () { /* ignore single failure */ });
      }));
    }).then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (e) {
  e.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.filter(function (k) { return k !== CACHE; })
        .map(function (k) { return caches.delete(k); }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (e) {
  var url = new URL(e.request.url);
  if (e.request.method !== 'GET') return;
  // same-origin: cache-first, refresh in background
  if (url.origin === location.origin) {
    e.respondWith(
      caches.match(e.request).then(function (hit) {
        var fetching = fetch(e.request).then(function (res) {
          if (res && res.status === 200) {
            var copy = res.clone();
            caches.open(CACHE).then(function (c) { c.put(e.request, copy); });
          }
          return res;
        }).catch(function () { return hit; });
        return hit || fetching;
      })
    );
    return;
  }
  // cross-origin (jsdelivr CDN etc.): network-first with cache fallback
  e.respondWith(
    fetch(e.request).then(function (res) {
      if (res && (res.status === 200 || res.type === 'opaque')) {
        var copy = res.clone();
        caches.open(CACHE).then(function (c) { c.put(e.request, copy); });
      }
      return res;
    }).catch(function () {
      return caches.match(e.request);
    })
  );
});
