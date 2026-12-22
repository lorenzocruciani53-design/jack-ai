// Cambiare il nome quando cambia la logica di questo file: in "activate" vengono
// eliminate tutte le cache con un nome diverso.
const CACHE = "jack-v7";

self.addEventListener("install", () => self.skipWaiting());

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// Asset con "?v=<hash>": il contenuto per quell'indirizzo non cambia mai, quindi si
// servono subito dalla cache del dispositivo (apertura istantanea anche con rete lenta).
async function primaLaCache(request) {
  const cache = await caches.open(CACHE);
  const salvata = await cache.match(request);
  if (salvata) return salvata;
  const risposta = await fetch(request);
  if (risposta.ok) {
    await cache.put(request, risposta.clone());
    // Le versioni vecchie dello stesso file non servono piu': via, se no la cache cresce a ogni aggiornamento.
    const nuovo = new URL(request.url);
    for (const k of await cache.keys()) {
      const u = new URL(k.url);
      if (u.pathname === nuovo.pathname && u.search !== nuovo.search) cache.delete(k);
    }
  }
  return risposta;
}

// Pagine: sempre la versione nuova dalla rete; se sei offline, l'ultima vista.
async function primaLaRete(request) {
  const cache = await caches.open(CACHE);
  try {
    const risposta = await fetch(request);
    // Una risposta arrivata dopo un redirect (es. al login) non si puo' riusare per
    // una navigazione: il browser la rifiuterebbe.
    if (risposta.ok && !risposta.redirected) cache.put(request, risposta.clone());
    return risposta;
  } catch {
    return (await cache.match(request)) || Response.error();
  }
}

// Le pagine dell'app: si aprono anche senza rete (l'ultima versione vista).
const PAGINE_APP = new Set(["/", "/chat", "/code"]);

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith("/static/") && url.searchParams.has("v")) {
    event.respondWith(primaLaCache(req));
  } else if (req.mode === "navigate" && PAGINE_APP.has(url.pathname) && !url.searchParams.has("finestra")) {
    // (le chat nelle finestre no: un indirizzo per chat riempirebbe la cache del dispositivo)
    event.respondWith(primaLaRete(req));
  }
  // Tutto il resto (API, media, download, accesso con Google...) va in rete normalmente, senza passare di qui:
  // un video o un'app scaricata non deve finire nella cache del telefono.
});

// Notifica push di un promemoria (vedi app/push.py): arriva anche se Jack non è aperto.
self.addEventListener("push", (event) => {
  let dati = { titolo: "Jack", corpo: "", url: "/chat" };
  try {
    dati = { ...dati, ...event.data.json() };
  } catch {
    /* notifica senza un corpo JSON valido: va bene il testo predefinito */
  }
  if (dati.chiamata) {
    // «Jack ti chiama» (app/quotidiano.py): resta finché non la tocchi, vibra a lungo; con Jack aperto
    // davanti, la chiamata compare subito a tutto schermo (static/quotidiano.js).
    // Col codice (l'id del promemoria) il testo non viaggia nell'indirizzo: la pagina lo chiede al server.
    const url = "/chat?chiamata=" + encodeURIComponent(dati.codice || dati.corpo || "");
    event.waitUntil(Promise.all([
      self.registration.showNotification(dati.titolo, {
        body: dati.corpo, icon: "/static/icons/jack-192.png", tag: "jack-chiamata", renotify: true,
        requireInteraction: true, vibrate: [600, 300, 600, 300, 600, 300, 600], data: { url },
      }),
      self.clients.matchAll({ type: "window" }).then((lista) => lista.forEach((c) => c.postMessage({ tipo: "chiamata", testo: dati.corpo }))),
    ]));
    return;
  }
  event.waitUntil(
    self.registration.showNotification(dati.titolo, {
      body: dati.corpo,
      icon: "/static/icons/jack-192.png",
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
      // Una chiamata o un «interrogami» con Jack gia' aperto: si usa quella finestra.
      const aperta = url.includes("?") && lista.find((c) => "navigate" in c);
      if (aperta) return aperta.focus().then(() => aperta.navigate(url));
      return self.clients.openWindow(url);
    })
  );
});
