const CACHE = "jack-v2";
const ASSET_SHELL = [
  "/static/style.css",
  "/static/chat.js",
  "/static/aspetto.js",
  "/static/icons/icon-192.png",
  "/static/icons/icon-512.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(ASSET_SHELL)));
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

// Rete prima di tutto (le pagine/API sono dinamiche); se offline, usa la cache
// solo per gli asset statici dell'app shell.
self.addEventListener("fetch", (event) => {
  if (event.request.method !== "GET") return;
  event.respondWith(
    fetch(event.request).catch(() => caches.match(event.request))
  );
});

// Notifica push di un promemoria (vedi app/push.py): arriva anche se Jack non è aperto.
self.addEventListener("push", (event) => {
  let dati = { titolo: "Jack", corpo: "", url: "/chat" };
  try {
    dati = { ...dati, ...event.data.json() };
  } catch {
    /* notifica senza un corpo JSON valido: va bene il testo predefinito */
  }
  event.waitUntil(
    self.registration.showNotification(dati.titolo, {
      body: dati.corpo,
      icon: "/static/icons/icon-192.png",
      data: { url: dati.url },
    })
  );
});

// Al tap sulla notifica, apre (o porta davanti) una finestra di Jack già aperta.
self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = event.notification.data?.url || "/chat";
  event.waitUntil(
    self.clients.matchAll({ type: "window" }).then((lista) => {
      for (const client of lista) {
        if (client.url.includes(url) && "focus" in client) return client.focus();
      }
      return self.clients.openWindow(url);
    })
  );
});
