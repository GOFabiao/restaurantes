// Service worker: faz a lista abrir sem rede, depois da primeira visita.
//
// dados.json vai primeiro à rede, para apanhar alterações; se não houver rede,
// usa a cópia guardada. Tudo o resto sai da cache primeiro, que é mais rápido.

const CACHE = "restaurantes-v1";

const ESSENCIAIS = [
  "./",
  "./index.html",
  "./dados.json",
  "./manifest.webmanifest",
  "./icon-180.png",
  "./icon-192.png",
  "./icon-512.png",
];

self.addEventListener("install", (ev) => {
  ev.waitUntil(
    caches.open(CACHE)
      // addAll falha toda se um falhar; um a um aguenta a ausência de algum
      .then((c) => Promise.allSettled(ESSENCIAIS.map((u) => c.add(u))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (ev) => {
  ev.waitUntil(
    caches.keys()
      .then((ns) => Promise.all(ns.filter((n) => n !== CACHE).map((n) => caches.delete(n))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (ev) => {
  const req = ev.request;
  if (req.method !== "GET") return;

  const url = new URL(req.url);
  const ehDados = url.pathname.endsWith("dados.json");

  if (ehDados) {
    // rede primeiro, cache como rede de emergência
    ev.respondWith(
      fetch(req)
        .then((res) => {
          const copia = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copia)).catch(() => {});
          return res;
        })
        .catch(() => caches.match(req).then((r) => r || Promise.reject(new Error("sem rede e sem cópia"))))
    );
    return;
  }

  // cache primeiro; o que vier da rede fica guardado para a próxima
  ev.respondWith(
    caches.match(req).then((guardado) => {
      if (guardado) return guardado;
      return fetch(req).then((res) => {
        // só guardar o que valeu a pena: respostas boas, e os tipos de letra
        if (res && (res.ok || res.type === "opaque")) {
          const copia = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copia)).catch(() => {});
        }
        return res;
      });
    })
  );
});
