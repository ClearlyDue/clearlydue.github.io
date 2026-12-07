/* ClearlyDue 2.1.1: keeps the app working offline. Website pages are always loaded from the network. */
const CACHE = 'clearlydue-2.1.1';
const CORE = ['/app/', '/assets/poppins-700.woff', '/manifest.webmanifest', '/icon-192.png', '/icon-512.png', '/favicon.svg', '/apple-touch-icon.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(CORE)).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== 'GET' || u.origin !== location.origin) return;
  if (u.pathname === '/app/' || u.pathname === '/app/index.html') { e.respondWith(fetch(r).then(res => { const c = res.clone(); caches.open(CACHE).then(x => x.put('/app/', c)); return res; }).catch(() => caches.match('/app/'))); return; }
  if (CORE.includes(u.pathname)) e.respondWith(caches.match(u.pathname).then(m => m || fetch(r)));
});
