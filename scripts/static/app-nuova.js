// «C'è l'app nuova di Jack». Le app del telefono (APK) e del PC (Jack.exe) mostrano il sito, quindi
// si aggiornano da sole, tranne cio' che sta dentro il file installato: l'icona sulla schermata Home
// e, sul PC, la finestra stessa. Quando quello e' vecchio lo diciamo, con calma e una volta ogni tanto.
(() => {
  const CHIAVE = "jack_app_nuova_rimandata";
  const RIMANDA_GIORNI = 3;

  function rimandata() {
    try { return Date.now() - Number(localStorage.getItem(CHIAVE) || 0) < RIMANDA_GIORNI * 86400e3; } catch { return false; }
  }

  async function versioneSito() {
    try {
      const r = await fetch("/api/versione-app");
      return r.ok ? await r.json() : null;
    } catch { return null; }
  }

  // Telefono: l'app nuova sa dire con quale logo e' stata compilata; quella vecchia no.
  async function telefono() {
    const C = window.Capacitor;
    if (!C?.isNativePlatform?.() || C.getPlatform?.() !== "android") return null;
    let mia = null;
    try { mia = (await C.Plugins.IconaApp.versione())?.icone || null; } catch { mia = null; }
    const sito = await versioneSito();
    if (!sito || (mia && mia === sito.android)) return null;
    return {
      titolo: "C'è l'app nuova di Jack",
      sotto: "Col logo nuovo. Disinstalla quella che hai, poi apri il file scaricato: ritrovi tutto entrando.",
      link: sito.scarica_android,
      fuori: false, // nell'app del telefono un link a un altro sito si apre gia' nel browser
    };
  }

  // Computer: il nuovo Jack.exe si aggiorna da solo; il vecchio non sa nemmeno dire la sua versione.
  function computer() {
    return new Promise((fine) => {
      const prova = async () => {
        const api = window.pywebview?.api;
        if (!api || typeof api.versione_app === "function") return fine(null);
        const sito = await versioneSito();
        fine(sito && {
          titolo: "C'è il nuovo Jack per Windows",
          sotto: "Col logo nuovo, e da ora si aggiorna da solo. Usa il file scaricato al posto di questo.",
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

  function mostra({ titolo, sotto, link, fuori }) {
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
    const scarica = document.createElement("a");
    scarica.className = "avviso-app-scarica";
    scarica.href = link;
    if (fuori) { scarica.target = "_blank"; scarica.rel = "noopener"; }
    scarica.textContent = "Scarica";
    scarica.onclick = () => setTimeout(chiudi, 300);
    const azioni = document.createElement("div");
    azioni.className = "avviso-app-azioni";
    azioni.append(dopo, scarica);
    scheda.append(testi, azioni);
    document.body.appendChild(scheda);
  }

  // Mai insieme al giro delle Novità: due riquadri alla volta sono troppi. Si aspetta che sia chiuso.
  const giroAperto = () => !!document.querySelector(".novita");
  const quandoLibero = (fai) => {
    if (!giroAperto()) return fai();
    const guarda = setInterval(() => { if (!giroAperto()) { clearInterval(guarda); setTimeout(fai, 1500); } }, 1000);
  };

  async function controlla() {
    if (rimandata()) return;
    const avviso = (await telefono()) || (await computer());
    if (avviso && !rimandata()) quandoLibero(() => mostra(avviso));
  }

  // Dopo l'apertura, quando la pagina e' gia' ferma: non deve rubare niente al primo colpo d'occhio.
  const via = () => setTimeout(controlla, 4000);
  if (document.readyState === "complete") via();
  else window.addEventListener("load", via, { once: true });
})();
