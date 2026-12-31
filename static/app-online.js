// La cornice di un'app online, o dell'anteprima di un progetto di Code (_cornice, app/rotte_code.py). Nei browser piu' recenti l'app non puo'
// aprire niente verso l'esterno, nemmeno un collegamento toccato (pubblicate.da_aprire): lo chiede qui, e si apre in una scheda nuova, come
// negli altri. Solo dopo un tocco, e solo indirizzi che anche una pagina qualsiasi potrebbe aprire.
(() => {
  "use strict";
  const app = document.querySelector("iframe");
  // Un'anteprima: [come comincia l'indirizzo delle sue pagine, il progetto].
  const prova = /^\/code\/anteprima\/[\w-]+\.([\w-]+)\.\d+\.\w+(~?)\//.exec(location.pathname);
  // Dove non puo' stare, la cornice lascia il posto alla pagina da sola, che ricorda finche' resta aperta.
  const lascia = () => location.replace(location.href.replace(prova[0], (x) => x.slice(0, -1) + "~/"));
  if (prova && !prova[2] && self.origin === "null") return lascia(); // la scheda l'ha aperta una pagina isolata, e lo e' anche lei: qui non si vedrebbe niente
  // Un modulo o un rimando verso un altro sito qui si ferma, e il browser non dice dove andava. Il padrone, dalla sua scheda, ci e' sempre andato: riprovando ci va.
  if (prova && !document.querySelector(".barra")) addEventListener("securitypolicyviolation", (e) => { if (/^frame-src/.test(e.effectiveDirective)) lascia(); });
  addEventListener("message", (e) => {
    const chiesto = e.source === app.contentWindow && e.data && e.data.apri;
    if (typeof chiesto !== "string" || chiesto.length > 8000 || !navigator.userActivation?.isActive) return;
    let u;
    try { u = new URL(chiesto); } catch { return; }
    if (!/^(?:https?|mailto|tel|sms|geo|whatsapp):$/.test(u.protocol)) return;
    // Un indirizzo di Jack aperto da qui sembrerebbe chiesto da Jack: solo le pagine che sono di tutti.
    if (u.origin === location.origin && !/^\/(?:app|s)\//.test(u.pathname) && u.pathname + u.search !== "/") return;
    const a = document.createElement("a");
    a.href = u.href;
    a.rel = "noopener noreferrer";
    if (u.protocol.startsWith("http")) a.target = "_blank"; // una mail o una telefonata: ci pensa il telefono, senza una scheda vuota
    a.click();
  });

  // La memoria dell'app: isolata nel riquadro non puo' tenere niente, i suoi dati stanno qui (di la' c'e' _MEMORIA, app/pubblicate.py). Una
  // voce per app, col suo indirizzo: ognuna chiede e scrive solo la propria. Il nome non comincia con «jack», che uscendo da Jack si cancella:
  // sono i dati di chi usa l'app, che spesso Jack non ce l'ha. Un'anteprima e' una prova: una voce per progetto, che dura finche' questa scheda
  // resta aperta (la stessa di tieniRicordi, jackcode.js).
  if (!prova && !/^\/app\/[\w-]+$/.test(location.pathname)) return;
  const DELLE_APP = prova ? "jack-prova:" : "app-online:", MIA = DELLE_APP + (prova ? prova[1] : location.pathname.slice(5));
  const UNA = 500000, TUTTE = 1500000; // caratteri; UNA e' anche in _MEMORIA
  let punto = prova && location.hash; // il punto della pagina da mostrare: al server non arriva
  if (punto) app.src += punto;
  const cassetto = () => (prova ? sessionStorage : localStorage); // una funzione: dove il browser non tiene niente anche solo nominarlo e' un errore
  // L'indirizzo di chi chiede i dati, se e' una pagina di quest'app o di questo progetto. Una furba potrebbe scriverci dei «..»: conta dove porta davvero.
  const suo = (d) => {
    if (!prova) return d.ricordi === location.pathname + "/pagina";
    try {
      const u = new URL(d.ricordi + (d.resto || ""), location.origin);
      return u.origin === location.origin && u.pathname.startsWith(prova[0]) && u.href;
    } catch { return ""; }
  };
  let aperta = false;
  const manda = (cosa) => app.contentWindow.postMessage(cosa, "*"); // una pagina isolata non ha un indirizzo da scrivere: la' dentro puo' esserci solo lei
  const leggi = () => { try { return JSON.parse(cassetto().getItem(MIA).slice(13)); } catch { return []; } }; // 13 cifre: quando e' stata usata
  const scrivi = (coppie) => {
    const testo = JSON.stringify(coppie);
    if (testo.length > UNA) return;
    try {
      // Lo spazio del browser e' lo stesso di Jack. Se tutte insieme sono troppe restano le ultime usate che ci stanno: una grande non ne caccia tante piccole.
      let posto = TUTTE - testo.length;
      const tutte = cassetto(), altre = Object.keys(tutte).filter((k) => k.startsWith(DELLE_APP) && k !== MIA).map((k) => [k, tutte.getItem(k)]);
      for (const [k, v] of altre.sort((a, b) => b[1].slice(0, 13) - a[1].slice(0, 13))) if (v.length > posto) tutte.removeItem(k); else posto -= v.length;
      const metti = () => tutte.setItem(MIA, Date.now() + testo);
      try { metti(); } catch {
        tutte.removeItem("jack-cache-chat"); // spazio finito: quella di Jack e' solo una copia, si rifa' da sola (chat-messaggi.js)
        metti();
      }
    } catch { /* un browser che non tiene niente: l'app ricorda finche' resta aperta */ }
  };
  addEventListener("message", (e) => {
    const d = e.source === app.contentWindow && e.data;
    if (!d) return;
    const chi = d.ricordi && suo(d); // un'altra app aperta qui dentro non riceve i dati di questa, e i suoi non li lascia
    if (chi) {
      const coppie = leggi();
      if (coppie.length) scrivi(coppie); // usata adesso
      aperta = true;
      manda({ ricordi: coppie, apre: !!navigator.userActivation }); // apre: i collegamenti toccati li apre il pezzo qui sopra
      // Toccato un collegamento e' un'altra pagina del progetto: ricaricando si riapre lei. Su un computer lento la pagina chiede quando il punto non ce l'ha ancora: nella barra resta.
      if (prova && !(punto && chi === location.href.split("#")[0])) { history.replaceState(null, "", chi); punto = ""; }
    } else if (Array.isArray(d.ricorda) && typeof d.ricorda[0] === "string" && (d.ricorda[1] === null || typeof d.ricorda[1] === "string")) {
      const [k, v] = d.ricorda, dati = new Map(leggi());
      if (v === null) dati.delete(k); else dati.set(k, v);
      scrivi([...dati]);
    }
  });
  addEventListener("storage", (e) => { // un'altra scheda di Jack. Un telefono addormenta quelle dietro e l'avviso arriva tardi: conta com'e' adesso
    if (e.key !== MIA || !aperta) return;
    if (cassetto().getItem(MIA) !== null) return manda({ cambiati: leggi() }); // la stessa app: si aggiorna anche qui
    try { cassetto().setItem(MIA, Date.now() + e.oldValue.slice(13)); } catch { /* mandata via per fare posto, ma qui e' aperta: si rimette, se ci sta */ }
  });
})();
