// Jack si aggiorna da solo.
// 1. La pagina: le app (telefono, PC, Mac) mostrano il sito, quindi prendono ogni novità appena la
//    pagina si ricarica. Chi la tiene aperta per giorni (l'app sul telefono resta in memoria) non se ne
//    accorgerebbe: qui la pagina si ricarica da sola quando c'e' un Jack nuovo, nel momento giusto
//    (mentre non la guardi, mai mentre scrivi o Jack risponde), sulla stessa chat.
// 2. Il guscio dell'app: cio' che sta dentro il file installato (icona, permessi). Su Android con
//    l'app nuova basta un tocco su «Aggiorna» (resta tutto com'è); il PC e il Mac si aggiornano da soli.
(() => {
  // ------------------------------------------------------------------ 1. la pagina
  const pagina = { mia: null, nuova: false, ultimo: 0 };

  async function versioneSito() {
    try {
      const r = await fetch("/api/versione-sito", { cache: "no-store" });
      return r.ok ? (await r.json()).v : null;
    } catch { return null; }
  }

  // La galleria, i file o la fotocamera del telefono aperti da qui: la pagina risulta nascosta, ma sta aspettando la foto.
  // Ricaricandola in quel momento la foto scelta si perdeva. Se il telefono non dice com'e' finita, vale dieci minuti.
  let sceltaAperta = 0;
  const sceglie = (e) => e.target instanceof HTMLInputElement && e.target.type === "file";
  addEventListener("click", (e) => { if (sceglie(e)) sceltaAperta = Date.now(); }, true);
  for (const ev of ["change", "cancel"]) addEventListener(ev, (e) => { if (sceglie(e)) sceltaAperta = 0; }, true);

  // Si ricarica solo se non si perde niente: niente testo a meta', Jack fermo, nessun pannello aperto.
  function libera() {
    if (typeof inviandoOra !== "undefined" && inviandoOra) return false;
    if (Date.now() - sceltaAperta < 10 * 60e3) return false;
    // File gia' scelti da allegare o messaggi in coda: ricaricando andrebbero persi.
    if (typeof fileInAttesa !== "undefined" && fileInAttesa.length) return false;
    if (typeof codaMessaggi !== "undefined" && codaMessaggi.length) return false;
    if (window.PannelloCode?.aspetta?.()) return false; // lo stesso per i comandi in fila nel Terminale di Jack Code
    const b = document.body.classList;
    if (b.contains("scrivendo") || b.contains("voce-attiva") || b.contains("trascinando")) return false;
    if (b.contains("file-da-salvare")) return false; // un file non salvato in Jack Code (jackcode.js)
    // La lavagna aperta (dentro puo' esserci testo cambiato), un messaggio che stai correggendo, una chat che rinomini.
    if (b.contains("lavagna-aperta") || document.querySelector("#messaggi .in-modifica, .input-rinomina")) return false;
    if (document.getElementById("input-messaggio")?.value.trim()) return false;
    if (window.JackFinestre?.liberi() === false) return false; // lo stesso nelle chat accanto a questa (finestre.js)
    const imp = document.getElementById("imp");
    if (imp && !imp.hidden) return false;
    // Finestre e fogli aperti (alcuni stanno sempre nella pagina, nascosti: contano solo quelli che si vedono). Anche
    // una chiamata che squilla: ricaricando sparirebbe.
    const aperti = document.querySelectorAll(".cam, .overlay-conferma, .imp-foglio, .novita, .chiamata, dialog[open]");
    if ([...aperti].some((el) => !el.hidden && el.getClientRects().length)) return false;
    const attivo = document.activeElement;
    if (attivo && /^(INPUT|TEXTAREA)$/.test(attivo.tagName) && attivo.value) return false;
    return true;
  }

  function ricarica() {
    const u = new URL(location.href);
    // (con piu' chat aperte ognuna torna al suo posto da sola)
    if (typeof conversazioneAttivaId !== "undefined" && conversazioneAttivaId && !window.JackFinestre?.aperti()) u.searchParams.set("c", conversazioneAttivaId);
    location.replace(u.toString());
  }

  async function guardaSito() {
    if (Date.now() - pagina.ultimo < 60e3) return;
    pagina.ultimo = Date.now();
    const v = await versioneSito();
    if (!v) return;
    if (pagina.mia === null) pagina.mia = v;
    else if (v !== pagina.mia) pagina.nuova = true;
  }

  document.addEventListener("visibilitychange", async () => {
    if (document.visibilityState === "hidden") {
      if (pagina.nuova && libera()) ricarica(); // mentre non la guardi: al ritorno e' gia' nuova
      return;
    }
    // Al ritorno si guarda solo se c'e' un Jack nuovo: si ricarica la prossima volta che esci dall'app, mai
    // davanti ai tuoi occhi (21/12: la pagina che si ricaricava da sola sembrava una chat che cambia da sola).
    await guardaSito();
  });
  // Ogni tanto anche a pagina aperta; se arriva un Jack nuovo si aspetta un momento tranquillo.
  let ultimoTocco = 0;
  for (const ev of ["pointerdown", "keydown"]) {
    addEventListener(ev, () => { ultimoTocco = Date.now(); }, { passive: true, capture: true });
  }
  setInterval(async () => {
    if (document.visibilityState !== "visible") return;
    await guardaSito();
    // A pagina aperta solo dopo 30 minuti senza toccarla (computer lasciato acceso): li' nessuno la sta guardando.
    if (pagina.nuova && libera() && Date.now() - ultimoTocco > 30 * 60e3) ricarica();
  }, 10 * 60e3);
  versioneSito().then((v) => { if (pagina.mia === null) pagina.mia = v; });

  // ------------------------------------------------------------------ 2. il guscio dell'app
  const CHIAVE = "jack_app_nuova_rimandata";
  const RIMANDA_GIORNI = 1;

  function rimandata() {
    try { return Date.now() - Number(localStorage.getItem(CHIAVE) || 0) < RIMANDA_GIORNI * 86400e3; } catch { return false; }
  }

  async function versioneApp() {
    try {
      const r = await fetch("/api/versione-app");
      return r.ok ? await r.json() : null;
    } catch { return null; }
  }

  // Telefono Android. L'app nuova sa dire con quale versione e' compilata e si aggiorna da sola
  // (un tocco: Android chiede solo conferma). Quella vecchia ha la firma di prova: va tolta una volta.
  async function telefono() {
    const C = window.Capacitor;
    if (!C?.isNativePlatform?.() || C.getPlatform?.() !== "android") return null;
    let mia = {};
    try { mia = (await C.Plugins.IconaApp.versione()) || {}; } catch { mia = {}; }
    if (mia.firma === "negozio") return null; // presa dal Play Store: gli aggiornamenti li da' lui
    const sito = await versioneApp();
    if (!sito) return null;
    // Con un tocco solo se l'app installata e quella nuova hanno la stessa firma fissa di Jack.
    if (mia.firma === "jack" && sito.android_firma === "jack") {
      if (!sito.android_versione || sito.android_versione === mia.app || mia.app === "sviluppo") return null;
      return {
        titolo: "C'è Jack nuovo",
        sotto: "Un tocco e si aggiorna: chat, accesso e impostazioni restano come sono.",
        bottone: "Aggiorna",
        azione: aggiornaTelefono,
      };
    }
    if (sito.android_firma === "jack" && mia.firma !== "jack") {
      return {
        titolo: "L'ultima volta a mano",
        sotto: "Disinstalla questa app e installa quella nuova: da lì in poi Jack si aggiorna da solo, con un tocco.",
        bottone: "Scarica",
        link: sito.scarica_android,
      };
    }
    if (!mia.icone || mia.icone === sito.android) return null;
    return {
      titolo: "C'è l'app nuova di Jack",
      sotto: "Col logo nuovo. Disinstalla quella che hai, poi apri il file scaricato: ritrovi tutto entrando.",
      bottone: "Scarica",
      link: sito.scarica_android,
    };
  }

  async function aggiornaTelefono(scheda) {
    const plugin = window.Capacitor?.Plugins?.IconaApp;
    const testo = scheda.querySelector(".avviso-app-testi span");
    const bottone = scheda.querySelector(".avviso-app-scarica");
    const prova = async (ritentato) => {
      inCorso(bottone);
      try {
        const r = await plugin.aggiorna();
        inCorso(bottone, false);
        if (r?.stato === "permesso") {
          testo.textContent = "Consenti a Jack di installare gli aggiornamenti, poi torna qui: riparte da solo.";
          bottone.textContent = "Aggiorna";
          if (!ritentato) {
            const torna = () => {
              if (document.visibilityState !== "visible") return;
              document.removeEventListener("visibilitychange", torna);
              prova(true);
            };
            document.addEventListener("visibilitychange", torna);
          }
          return;
        }
        testo.textContent = "Tocca «Aggiorna» nella finestra di Android: Jack si riapre nuovo.";
        bottone.textContent = "Fatto";
        setTimeout(() => scheda.querySelector(".avviso-app-dopo")?.click(), 6000);
      } catch (e) {
        // Due pezzi di testo, non una frase unita: cosi' il traduttore della pagina li riconosce tutti e due.
        testo.textContent = e?.message || "Non sono riuscito a scaricarlo.";
        testo.append(" ", "Riprova tra poco.");
        inCorso(bottone, false);
        bottone.textContent = "Riprova";
      }
    };
    await prova(false);
  }

  // Computer: il nuovo Jack.exe si aggiorna da solo; il vecchio non sa nemmeno dire la sua versione.
  function computer() {
    return new Promise((fine) => {
      const prova = async () => {
        const api = window.pywebview?.api;
        if (!api || typeof api.versione_app === "function") return fine(null);
        const sito = await versioneApp();
        fine(sito && {
          titolo: "C'è il nuovo Jack per Windows",
          sotto: "Col logo nuovo, e da ora si aggiorna da solo. Usa il file scaricato al posto di questo.",
          bottone: "Scarica",
          link: sito.scarica_windows,
          fuori: true,
        });
      };
      if (!window.pywebview) return fine(null);
      if (window.pywebview.api && Object.keys(window.pywebview.api).length) prova();
      else {
        window.addEventListener("pywebviewready", prova, { once: true });
        setTimeout(() => fine(null), 8000);
      }
    });
  }

  function mostra({ titolo, sotto, bottone, link, fuori, azione }) {
    if (document.querySelector(".avviso-app")) return;
    const scheda = document.createElement("div");
    scheda.className = "avviso-app";
    scheda.setAttribute("role", "status");
    const testi = document.createElement("div");
    testi.className = "avviso-app-testi";
    const t = document.createElement("strong");
    t.textContent = titolo;
    const s = document.createElement("span");
    s.textContent = sotto;
    testi.append(t, s);
    const chiudi = () => {
      try { localStorage.setItem(CHIAVE, String(Date.now())); } catch { /* modalita' privata */ }
      scheda.classList.add("via");
      setTimeout(() => scheda.remove(), 200);
    };
    const dopo = document.createElement("button");
    dopo.type = "button";
    dopo.className = "avviso-app-dopo";
    dopo.textContent = "Più tardi";
    dopo.onclick = chiudi;
    let fai;
    if (azione) {
      fai = document.createElement("button");
      fai.type = "button";
      fai.onclick = () => azione(scheda);
    } else {
      fai = document.createElement("a");
      fai.href = link;
      if (fuori) { fai.target = "_blank"; fai.rel = "noopener"; }
      fai.onclick = () => setTimeout(chiudi, 300);
    }
    fai.className = "avviso-app-scarica";
    fai.textContent = bottone;
    const azioni = document.createElement("div");
    azioni.className = "avviso-app-azioni";
    azioni.append(dopo, fai);
    scheda.append(testi, azioni);
    document.body.appendChild(scheda);
  }

  // Mai insieme al giro delle Novità (due riquadri alla volta sono troppi), a una chiamata, alla conversazione a voce o
  // alla scelta della voce: l'avviso coprirebbe la chiamata appena risposta, e un tocco su «Aggiorna» porterebbe fuori
  // da Jack nel mezzo (piattaforme-b8). Si guarda ogni secondo; quando e' tutto chiuso, ancora un momento.
  const occupato = () => !!document.querySelector(".novita, .chiamata, .voce-galleria:not([hidden])") || document.body.classList.contains("voce-attiva");
  const quandoLibero = (fai) => {
    if (!occupato()) return fai();
    const guarda = setInterval(() => {
      if (occupato()) return;
      clearInterval(guarda);
      setTimeout(() => quandoLibero(fai), 1500);
    }, 1000);
  };

  async function controlla() {
    if (rimandata()) return;
    const avviso = (await telefono()) || (await computer());
    if (avviso && !rimandata()) quandoLibero(() => mostra(avviso));
  }

  // --- app Android: notifiche e chiamate anche ad app chiusa ---------------------------------------------
  // L'app nuova ha il suo indirizzo per le notifiche (Firebase): lo si manda al server una volta al giorno (e
  // subito se cambia), cosi' promemoria e «Jack ti chiama» arrivano anche con l'app chiusa.
  async function notificheApp() {
    const C = window.Capacitor;
    const plugin = C?.Plugins?.IconaApp;
    if (!C?.isNativePlatform?.() || C.getPlatform?.() !== "android" || !plugin?.tokenNotifiche) return;
    try {
      const avvisi = C.Plugins.LocalNotifications;  // Android 13+: il permesso delle notifiche si chiede una volta
      if (avvisi?.checkPermissions && (await avvisi.checkPermissions()).display !== "granted") await avvisi.requestPermissions?.();
    } catch { /* senza permesso le notifiche non si vedono, ma il resto va */ }
    let token = "";
    try { token = (await plugin.tokenNotifiche())?.token || ""; } catch { return; }  // app senza Firebase
    if (!token) return;
    const oggi = new Date().toISOString().slice(0, 10);
    const CHIAVE = "jack-token-app";
    try {
      const fatto = JSON.parse(localStorage.getItem(CHIAVE) || "{}");
      if (fatto.t === token && fatto.g === oggi) return;
    } catch { /* si rimanda */ }
    try {
      const r = await fetch("/api/push/app", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token }) });
      if (r.ok) localStorage.setItem(CHIAVE, JSON.stringify({ t: token, g: oggi }));
    } catch { /* riprova alla prossima apertura */ }
    schermoChiamate(plugin);
  }

  window.notificheAppJack = notificheApp; // rientrando, o dopo aver chiuso gli altri dispositivi (avvisi.js)

  // Android 14+: senza questo permesso «Jack ti chiama» arriva come notifica e non a tutto schermo. Lo si chiede
  // una volta a settimana al massimo, e solo se manca davvero.
  async function schermoChiamate(plugin) {
    if (!plugin.permessoChiamate) return;
    const CHIESTO = "jack-permesso-chiamate";
    const CHIESTO_BLOCCO = "jack-permesso-blocco";
    try {
      if (Date.now() - Number(localStorage.getItem(CHIESTO) || 0) < 7 * 86400e3) return;
      const stato = await plugin.permessoChiamate({ apri: false });
      if (!stato?.serve) {
        // Xiaomi, Redmi, POCO: la chiamata a telefono bloccato ha bisogno di un loro permesso in piu'. Si dice una volta.
        if (!/xiaomi|redmi|poco/.test(String(stato?.marca || "")) || localStorage.getItem(CHIESTO_BLOCCO)) return;
        localStorage.setItem(CHIESTO_BLOCCO, "1");
        quandoLibero(() => mostra({
          titolo: "Jack ti chiama anche a telefono bloccato",
          sotto: "Su questo telefono serve un permesso in più: in «Altre autorizzazioni» attiva «Mostra sulla schermata di blocco».",
          bottone: "Apri",
          azione: (scheda) => { plugin.permessoChiamate({ pagina: "blocco" }).catch(() => {}); scheda.remove(); },
        }));
        return;
      }
      localStorage.setItem(CHIESTO, String(Date.now()));
    } catch { return; }
    quandoLibero(() => mostra({
      titolo: "Jack ti chiama a schermo intero",
      sotto: "Attiva il permesso, così le chiamate di Jack squillano come una telefonata.",
      bottone: "Attiva",
      azione: (scheda) => { plugin.permessoChiamate({ apri: true }).catch(() => {}); scheda.remove(); },
    }));
  }

  // Dopo l'apertura, quando la pagina e' gia' ferma: non deve rubare niente al primo colpo d'occhio.
  const via = () => { setTimeout(controlla, 4000); setTimeout(notificheApp, 3000); };
  if (document.readyState === "complete") via();
  else window.addEventListener("load", via, { once: true });
})();
