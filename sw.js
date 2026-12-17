/* Keeps the page and the cut-out tool on the phone after the first visit,
   so it still works with weak or no mobile data. Nothing is ever uploaded. */
const V = 'uhk-v3';
const CORE = ['./', 'index.html', 'logo.png', 'mp/selfie_segmentation.js', 'mp/selfie_segmentation.binarypb', 'mp/selfie_segmentation.tflite'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(V).then(c => c.addAll(CORE)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== V).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
/* The page sends the list of files it loaded the first time (including whichever
   cut-out engine this phone uses), so they are saved for next time. */
self.addEventListener('message', e => {
  const urls = (e.data && e.data.cache) || [];
  e.waitUntil(caches.open(V).then(c => Promise.all(urls.map(u => c.match(u).then(hit => hit || c.add(u).catch(() => {}))))));
});
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  const isPage = req.mode === 'navigate' || url.pathname.endsWith('/index.html');
  if (url.origin === location.origin) {
    if (isPage) {
      /* page: try the network first so updates arrive, fall back to the saved copy */
      e.respondWith(fetch(req).then(r => { const c = r.clone(); caches.open(V).then(x => x.put(req, c)); return r; })
        .catch(() => caches.match(req).then(r => r || caches.match('./'))));
    } else {
      /* everything else: use the saved copy if we have it */
      e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(r => {
        if (r.ok) { const c = r.clone(); caches.open(V).then(x => x.put(req, c)); }
        return r;
      })));
    }
  } else if (/fonts\.(googleapis|gstatic)\.com$/.test(url.hostname)) {
    /* fonts: saved copy first; if offline and never saved, the page falls back to system fonts */
    e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(r => {
      const c = r.clone(); caches.open(V).then(x => x.put(req, c)); return r;
    })));
  }
});
