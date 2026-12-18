// Offline use of the Hike Time Estimator (V132). A service worker has to sit beside the page it serves, so this is the
// one file next to index.html (Shainy allowed it on 2026-12-16 10:29). It answers:
// - the page: from the network when it answers within 4 s, else the copy kept from the last visit (cache page-v1);
// - Rudy Map region files, terrain tiles, MapLibre, pmtiles and JSZip: from what the page's "下載離線地圖" button
//   stored (caches rm-<region>), else from the network. A byte-range request for a stored .pmtiles gets its slice;
// - rudymap/manifest.json: network first, so new regions show up; a stored copy when there is no network;
// - the Barlow font stylesheet: given up after 4 s, so a weak signal does not hold the page blank;
// - V139: the navigation map's labels. rudymap/style-labels.json network first (a copy kept in glyph-v1); the font's
//   glyph ranges (rudymap/glyphs/) from any stored copy, else from the network and kept in glyph-v1, so a range read
//   once works offline; a range neither stored nor reachable gets an empty answer, so a tile draws without those
//   characters instead of failing whole.
// Requests made with cache: 'no-store' (the download itself, the update check) always go to the network.
var PAGE = 'page-v1', GLYPH = 'glyph-v1', WAIT = 4000;
var OWN = new URL('./', self.location).href;
var CDN = ['https://cdn.jsdelivr.net/npm/maplibre-gl@', 'https://cdn.jsdelivr.net/npm/pmtiles@',
  'https://cdnjs.cloudflare.com/ajax/libs/jszip/', 'https://osmhacktw.github.io/terrain-rgb/'];
var memo = {};

self.addEventListener('install', function () { self.skipWaiting(); });
self.addEventListener('activate', function (e) { e.waitUntil(self.clients.claim()); });
self.addEventListener('message', function (e) { if (e.data === 'drop') memo = {}; });   // the page is about to delete or replace a region

self.addEventListener('fetch', function (e) {
  var req = e.request, u = req.url.split('#')[0], path = u.split('?')[0];
  if (req.method !== 'GET' || req.cache === 'no-store') return;
  if (req.mode === 'navigate') {
    if (path === OWN || path === OWN + 'index.html') e.respondWith(fresh(e, PAGE, OWN));
    return;
  }
  if (path === OWN + 'rudymap/manifest.json') e.respondWith(fresh(e, null, u));
  else if (path === OWN + 'rudymap/style-labels.json') e.respondWith(fresh(e, GLYPH, u));
  else if (u.indexOf(OWN + 'rudymap/glyphs/') === 0) e.respondWith(glyph(req, u));
  else if (u.indexOf(OWN + 'rudymap/') === 0 || CDN.some(function (p) { return u.indexOf(p) === 0; })) e.respondWith(stored(req, u));
  else if (u.indexOf('https://fonts.googleapis.com/css2') === 0) e.respondWith(late(fetch(req), function () { return new Response('', { headers: { 'Content-Type': 'text/css' } }); }));
});

function glyph(req, u) {   // V139
  return caches.match(u, { ignoreVary: true }).then(function (hit) {
    return hit || fetch(req).then(function (r) {
      if (r.ok && r.type === 'basic') { var copy = r.clone(); caches.open(GLYPH).then(function (c) { return c.put(u, copy); }).catch(function () {}); }
      return r;
    });
  }).catch(function () { return new Response(new Uint8Array(0), { headers: { 'Content-Type': 'application/x-protobuf' } }); });
}

function late(p, alt) {   // p, or alt() once p fails or takes longer than WAIT
  return Promise.race([p, new Promise(function (ok) { setTimeout(ok, WAIT); }).then(alt)]).catch(alt);
}

function fresh(e, name, key) {   // network first; a copy kept under key (cache name) when it answers
  var put = null;
  var net = fetch(e.request).then(function (r) {
    if (name && r.ok && r.type === 'basic') { var copy = r.clone(); put = caches.open(name).then(function (c) { return c.put(key, copy); }); }
    return r;
  });
  e.waitUntil(net.then(function () { return put; }).catch(function () {}));
  var old = function () {
    return (name ? caches.open(name).then(function (c) { return c.match(key); }) : caches.match(key, { ignoreVary: true }))
      .then(function (hit) { return hit || net; });
  };
  return Promise.race([net.catch(old), new Promise(function (ok) { setTimeout(ok, WAIT); }).then(old)]);
}

function stored(req, u) {
  return caches.match(u, { ignoreVary: true }).then(function (hit) {
    if (!hit) return fetch(req);
    var range = req.headers.get('range');
    return range ? slice(u, hit, range) : hit;
  });
}

function slice(u, hit, range) {   // a 206 answer cut from the stored whole file (pmtiles reads tiles by byte range)
  var m = /bytes=(\d+)-(\d*)/.exec(range);
  var stamp = [hit.headers.get('content-length'), hit.headers.get('etag'), hit.headers.get('last-modified')].join('|');
  var got = memo[u] && memo[u].stamp === stamp ? Promise.resolve(memo[u].blob)
    : hit.blob().then(function (b) { memo[u] = { stamp: stamp, blob: b }; return b; });
  return got.then(function (b) {
    var n = b.size;
    if (!m) return new Response(b, { headers: { 'Content-Type': 'application/octet-stream', 'Content-Length': String(n) } });
    var a = +m[1], z = m[2] ? Math.min(+m[2], n - 1) : n - 1;
    if (a >= n || z < a) return new Response(null, { status: 416, headers: { 'Content-Range': 'bytes */' + n } });
    return new Response(b.slice(a, z + 1), { status: 206, headers: { 'Content-Type': 'application/octet-stream',
      'Content-Range': 'bytes ' + a + '-' + z + '/' + n, 'Content-Length': String(z - a + 1), 'Accept-Ranges': 'bytes' } });
  });
}
