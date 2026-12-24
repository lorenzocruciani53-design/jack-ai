// Cambiare il nome quando cambia la logica di questo file: in "activate" vengono
// eliminate tutte le cache con un nome diverso.
const CACHE = "jack-v9";

self.addEventListener("install", () => self.skipWaiting());

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => caches.open(CACHE)).then((c) => c.delete("/")) // la pagina di accesso non si tiene piu' (vedi primaLaRete)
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

// Senza rete e senza una copia (la prima volta, o dopo «Esci»): lo dice una pagina di Jack, non quella del browser. Si riapre
// da sola quando torna la rete. Le scritte sono nella lingua dell'app, se il dispositivo ne ha gia' il dizionario.
const SENZA_RETE = `<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><title>Jack</title>
<style>:root{color-scheme:light dark;--b:#fdfdfc;--c:#fff;--t:#1b1b1a;--m:#6b6b66;--r:#e5e4df}@media (prefers-color-scheme:dark){:root{--b:#1b1b1b;--c:#242424;--t:#ececec;--m:#a3a3a0;--r:#363636}}
body{display:grid;place-items:center;min-height:100vh;min-height:100dvh;margin:0;padding:24px;box-sizing:border-box;background:var(--b);color:var(--t);font:16px/1.45 Inter,-apple-system,"Segoe UI",system-ui,sans-serif}
main{display:grid;justify-items:center;gap:20px;max-width:300px;text-align:center;text-wrap:balance}
svg{width:30px;height:30px;padding:17px;border-radius:50%;background:var(--c);border:1px solid var(--r);color:var(--m);fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round}
p{margin:0}button{min-height:46px;padding:0 24px;border:0;border-radius:999px;background:var(--t);color:var(--b);font:inherit;font-weight:600;cursor:pointer}</style></head>
<body><main><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2.5 9a14 14 0 0 1 4-2.6M9.8 5.3A14 14 0 0 1 21.5 9M5.8 12.6a9 9 0 0 1 3-1.8M14.4 10.6a9 9 0 0 1 3.8 2M9 16.1a4.4 4.4 0 0 1 6 0M12 19.5h.01M4 3l16 18"/></svg><p dir="auto"></p><button type="button"></button></main>
<script>const p=document.querySelector("p"),b=document.querySelector("button"),scrivi=(d)=>{const f=navigator.onLine?"Connessione assente: riprova tra poco.":"Sei senza rete: Jack risponde quando torna.";p.textContent=d[f]||f;b.textContent=d.Riprova||"Riprova"};
scrivi({});b.onclick=()=>location.reload();addEventListener("online",()=>location.reload());
let l;try{l=localStorage.getItem("jack-lingua-app")}catch{}l=l||navigator.language.split("-")[0];
caches.open("${CACHE}").then((c)=>c.keys()).then((k)=>{const f=k.find((r)=>new URL(r.url).pathname==="/static/lingue/"+l+".js");if(f){const s=document.createElement("script");s.src=f.url;s.onload=()=>scrivi(window.JACK_LINGUA||{});document.head.append(s)}}).catch(()=>{});</script></body></html>`;

// Pagine: sempre la versione nuova dalla rete; se sei offline, l'ultima vista.
async function primaLaRete(request) {
  const cache = await caches.open(CACHE);
  const pagina = new URL(request.url).pathname; // una copia sola per pagina, non una per ogni chat aperta (?c=...)
  try {
    const risposta = await fetch(request);
    if (risposta.status >= 502 && risposta.status <= 504) throw risposta; // il server riparte: la copia, non la pagina grigia di chi lo ospita
    // Una risposta arrivata dopo un redirect (es. al login) non si puo' riusare per
    // una navigazione: il browser la rifiuterebbe.
    // La pagina di accesso («/») no: riaperta senza rete da chi e' dentro, ripuliva il dispositivo come se fosse uscito.
    if (risposta.ok && !risposta.redirected && pagina !== "/") cache.put(pagina, risposta.clone());
    return risposta;
  } catch {
    return (await cache.match(pagina)) || new Response(SENZA_RETE, { status: 503, headers: { "Content-Type": "text/html; charset=utf-8" } });
  }
}

// Le pagine dell'app: si aprono anche senza rete (l'ultima versione vista).
const PAGINE_APP = new Set(["/", "/chat", "/code"]);

// Da Chat a Code e ritorno senza aspettare la rete (static/passaggio.js). La pagina aperta chiede di tenere pronta
// l'altra: la si prende adesso, quindi e' della sua stessa versione. Al passaggio la pagina dice «usa»: solo allora, e
// solo per quella navigazione, si da' la copia pronta. Aprendo o ricaricando l'app resta sempre prima la rete.
const PRONTA = "/__pronta";
let daUsare = null; // {pagina, finoA}
self.addEventListener("message", (event) => {
  const { tipo, pagina } = event.data || {};
  if (tipo === "usa") {
    daUsare = { pagina, finoA: Date.now() + 5000 };
  } else if (tipo === "prepara" && PAGINE_APP.has(pagina)) {
    event.waitUntil((async () => {
      let pronta = false;
      try {
        const risposta = await fetch(pagina, { credentials: "same-origin", cache: "no-cache" });
        if (risposta.ok && !risposta.redirected) {
          await (await caches.open(CACHE)).put(PRONTA + pagina, risposta);
          pronta = true;
        }
      } catch { /* senza rete: si passa come sempre */ }
      event.ports[0]?.postMessage({ pronta });
    })());
  } else if (tipo === "dimentica") { // uscita dall'account
    event.waitUntil(caches.open(CACHE).then((c) => Promise.all([...PAGINE_APP].flatMap((p) => [c.delete(p), c.delete(PRONTA + p)]))));
  }
});
async function giaPronta(request, pagina) {
  const cache = await caches.open(CACHE);
  const copia = await cache.match(PRONTA + pagina);
  if (!copia) return primaLaRete(request);
  cache.delete(PRONTA + pagina); // vale una volta: la pagina che si apre preparera' la sua
  return copia;
}

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith("/static/") && url.searchParams.has("v")) {
    event.respondWith(primaLaCache(req));
  } else if (req.mode === "navigate" && PAGINE_APP.has(url.pathname) && !url.searchParams.has("finestra") && req.destination !== "iframe") {
    // (le chat nei riquadri no: un indirizzo per chat riempirebbe la cache del dispositivo)
    const pronta = daUsare && daUsare.pagina === url.pathname && Date.now() < daUsare.finoA;
    if (pronta) daUsare = null;
    event.respondWith(pronta ? giaPronta(req, url.pathname) : primaLaRete(req));
  }
  // Tutto il resto (API, media, download, accesso con un altro account...) va in rete normalmente, senza passare di qui:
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
    // Toccare la notifica e' gia' rispondere (risposto=1): la pagina non squilla una seconda volta (piattaforme-b10).
    const url = "/chat?chiamata=" + encodeURIComponent(dati.codice || dati.corpo || "") + "&risposto=1";
    event.waitUntil(Promise.all([
      self.registration.showNotification(dati.titolo, {
        body: dati.corpo, icon: "/static/icons/jack-192.png", tag: "jack-chiamata", renotify: true,
        requireInteraction: true, vibrate: [600, 300, 600, 300, 600, 300, 600], data: { url },
      }),
      pagineAperte().then((lista) => lista.forEach((c) => c.postMessage({ tipo: "chiamata", testo: dati.corpo }))),
    ]));
    return;
  }
  event.waitUntil(
    self.registration.showNotification(dati.titolo, {
      body: dati.corpo,
      icon: "/static/icons/jack-192.png",
      data: { url: dati.url },
      ...(dati.tag ? { tag: dati.tag, renotify: true } : {}), // la seconda prende il posto della prima, non si ammucchiano
    })
  );
});

// Le pagine di Jack aperte, senza le chat nei riquadri accanto (finestre.js): stanno in una cornice dentro la loro pagina.
const pagineAperte = () => self.clients.matchAll({ type: "window" }).then((lista) => lista.filter((c) => c.frameType !== "nested"));

// Una finestra di Jack ha gia' la chiamata davanti (squilla, o sei gia' in linea)? Lo chiede alla pagina
// (static/quotidiano.js), che risponde subito; una pagina addormentata o senza chiamate non risponde: dopo mezzo
// secondo vale «no».
function chiamataGiaQui(client) {
  return new Promise((fatto) => {
    const canale = new MessageChannel();
    const basta = setTimeout(() => fatto(false), 500);
    canale.port1.onmessage = (e) => { clearTimeout(basta); fatto(e.data === true); };
    try {
      client.postMessage({ tipo: "chiamata?" }, [canale.port2]);
    } catch {
      clearTimeout(basta);
      fatto(false);
    }
  });
}

// Una finestra di Jack puo' aprire da sola quella chat, senza ricaricarsi? (static/attese.js risponde subito.)
function apreLaChat(client, url) {
  return new Promise((fatto) => {
    const canale = new MessageChannel();
    const basta = setTimeout(() => fatto(false), 500);
    canale.port1.onmessage = (e) => { clearTimeout(basta); fatto(e.data === true); };
    try {
      client.postMessage({ tipo: "apri-chat", url }, [canale.port2]);
    } catch {
      clearTimeout(basta);
      fatto(false);
    }
  });
}

// Al tap sulla notifica, apre (o porta davanti) una finestra di Jack già aperta.
self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = event.notification.data?.url || "/chat";
  event.waitUntil(
    pagineAperte().then(async (lista) => {
      // La chiamata che sta gia' squillando in una finestra: si porta davanti quella, senza ricaricarla (piattaforme-b10).
      if (url.includes("chiamata=")) {
        const gia = await Promise.all(lista.map(chiamataGiaQui));
        const qui = lista.find((c, i) => gia[i] && "focus" in c);
        if (qui) return qui.focus();
      }
      if (url.includes("?c=")) {
        const pagina = url.split("?")[0];
        const qui = lista.find((c) => "focus" in c && [pagina, pagina === "/chat" ? "/" : pagina].includes(new URL(c.url).pathname));
        if (qui && await apreLaChat(qui, url)) return qui.focus();
      }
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
