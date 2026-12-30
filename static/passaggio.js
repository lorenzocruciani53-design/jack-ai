// Da Chat a Code e ritorno: il selettore in alto nel menu e il passaggio da una pagina all'altra.
// Sono due pagine vere (/chat e /code), ma non si deve sentire:
// - la pagina di arrivo e' gia' pronta sul dispositivo (la prepara sw.js mentre usi questa), quindi niente rete;
// - sul telefono al tocco si vede subito la schermata di arrivo, disegnata qui (facciata): la pagina vera ci si siede
//   sopra identica qualche decimo dopo, quando il telefono ha finito di caricarla;
// - al computer il menu resta fermo, la pastiglia scorre sulla scheda scelta, la casella scivola al suo posto e il
//   contenuto entra di lato (transizioni tra pagine, in moto.css; l'arrivo lo segna aspetto.js).
const Passaggio = (() => {
  const FACCIATA = "jack-facciata-code";
  const QUI = APP_CODE ? "/code" : "/chat";
  const DI_LA = APP_CODE ? "/chat" : "/code";

  // ------------------------------------------------------------------ il selettore: Chat | Code (| Team)
  const cambia = document.createElement("div");
  cambia.className = "cambia-app";
  cambia.id = "cambia-app";
  cambia.setAttribute("role", "tablist");
  const scheda = (href, icona, nome, attiva, altro = "") =>
    `<a href="${href}" role="tab" class="${attiva ? "attiva" : ""}" aria-selected="${attiva}"${altro}>${icona}<span>${nome}</span></a>`;
  cambia.innerHTML = '<i class="cambia-pastiglia" aria-hidden="true"></i>' +
    scheda("/chat", svg('<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>'), "Chat", !APP_CODE) +
    scheda("/code", IC.codice, "Code", APP_CODE) +
    scheda("/team", svg('<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.8-3.6 3.4-5.5 6.5-5.5s5.7 1.9 6.5 5.5"/><path d="M16 4.6a3.5 3.5 0 0 1 0 6.8M18 14.8c1.8.7 3 2.4 3.5 5.2"/>'), "Team", false, " data-team");
  const voceCode = cambia.querySelector('a[href="/code"]');
  const voceTeam = cambia.querySelector("a[data-team]");

  // La pastiglia sta sotto la scheda attiva: si muove da sola con una transizione quando cambi.
  function segnaPastiglia() {
    const viste = [...cambia.querySelectorAll("a:not([hidden])")];
    cambia.style.setProperty("--quante", viste.length || 1);
    cambia.style.setProperty("--quale", Math.max(0, viste.findIndex((a) => a.classList.contains("attiva"))));
  }
  // Code solo a chi ha Jack Code, Team solo a chi e' in un Team; il selettore se c'e' almeno una delle due. Vale quello
  // dell'ultima volta finche' non arriva il piano (jackcode.js, aggiornaAccount): niente salti del menu all'apertura.
  function voci(code, inTeam) {
    voceCode.hidden = !code && !APP_CODE;
    voceTeam.hidden = !inTeam;
    cambia.hidden = voceCode.hidden && voceTeam.hidden;
    segnaPastiglia();
    if (!voceCode.hidden) conCalma(prepara, 4000);
  }
  document.querySelector(".sidebar-riga-alta")?.after(cambia);

  // ------------------------------------------------------------------ la pagina di la', gia' pronta
  // Si chiede al service worker di tenere pronta l'altra pagina, presa adesso: stessa versione di questa.
  let pronta = false, chiesta = false;
  function prepara() {
    const sw = navigator.serviceWorker;
    if (chiesta || !sw || document.documentElement.classList.contains("finestra")) return;
    chiesta = true;
    sw.ready.then(() => {
      if (!sw.controller) { chiesta = false; return; }
      const filo = new MessageChannel();
      filo.port1.onmessage = (e) => { pronta = !!e.data?.pronta; if (!pronta) chiesta = false; };
      sw.controller.postMessage({ tipo: "prepara", pagina: DI_LA }, [filo.port2]);
    }).catch(() => { chiesta = false; });
  }

  // ------------------------------------------------------------------ la facciata (telefono)
  const barra = document.querySelector(".barra-inferiore");
  // Com'e' fatta la schermata iniziale di Code: la salva Code stessa, cosi' e' sempre uguale a quella vera.
  function salvaFacciata() {
    if (!APP_CODE || !document.body.classList.contains("code-home")) return;
    const pezzo = (s) => document.querySelector(s)?.outerHTML || "";
    try {
      localStorage.setItem(FACCIATA, JSON.stringify({
        testa: pezzo(".code-testa"), modo: pezzo("#form-invio .code-modo"), luogo: pezzo("#code-luogo"),
        titolo: document.querySelector("header .marchio")?.textContent || "Jack Code", segnaposto: inputEl.placeholder,
      }));
    } catch { /* memoria piena: la prossima volta si passa senza */ }
  }
  function versoCode() {
    let f = null;
    try { f = JSON.parse(localStorage.getItem(FACCIATA) || "null"); } catch { /* quella di base */ }
    // La prima volta non c'e' ancora: il minimo, uguale a come la disegna jackcode.js.
    if (!f?.testa) {
      f = {
        testa: `<div class="code-testa"><div class="code-logo">${IC.codice}</div><div class="code-nome">Jack Code</div>
          <div class="code-sotto">Jack lavora sui file del tuo computer: legge, modifica e prova. Tu guardi e decidi.</div></div>`,
        modo: "", luogo: "", titolo: "Jack Code", segnaposto: "Cosa programmiamo?",
      };
    }
    messaggiEl.replaceChildren();
    document.getElementById("benvenuto").insertAdjacentHTML("beforeend", f.testa);
    formEl.querySelector(".piu-wrap")?.insertAdjacentHTML("afterend", f.modo);
    barra?.insertAdjacentHTML("beforeend", f.luogo);
    document.body.classList.remove("con-titolo");
    document.body.classList.add("app-code", "code-home", "chat-vuota", "code-facciata");
    const marchio = document.querySelector("header .marchio");
    if (marchio) marchio.textContent = f.titolo;
    inputEl.placeholder = f.segnaposto;
    return document.querySelector("#benvenuto .code-testa");
  }
  function versoChat() {
    const salvato = leggiCache().elenco;
    if (!salvato) return false;
    const dentroCode = new Set((salvato.projects || []).filter((p) => p.tipo === "codice").map((p) => p.id));
    const buona = (c) => !c.nascosta && !c.archived && !dentroCode.has(c.project_id);
    const conv = (salvato.conversations || []).find((c) => buona(c) && !c.project_id) || (salvato.conversations || []).find(buona);
    const msg = conv && messaggiDallaCache(conv.id);
    if (!msg) return false;
    for (const s of [".code-testa", ".code-modo", "#code-luogo"]) document.querySelector(s)?.remove();
    document.body.classList.remove("app-code", "code-home", "code-sessione");
    messaggiEl.replaceChildren();
    // Bastano gli ultimi, quelli che riempiono lo schermo: il resto lo disegna la pagina vera.
    let quanti = 0;
    for (let lettere = 0; quanti < msg.messaggi.length && lettere < 2600; quanti++) lettere += 160 + String(msg.messaggi.at(-1 - quanti).content || "").length;
    disegnaMessaggiInBlocco(msg.messaggi.slice(-quanti), true, 0);
    aggiornaPulsantiRigenera();
    const titolo = document.querySelector("#titolo-chat");
    if (titolo && conv.title) {
      titolo.firstElementChild.textContent = conv.title;
      titolo.hidden = false;
      document.body.classList.add("con-titolo");
    } else document.querySelector("header .marchio")?.replaceChildren("Jack");
    inputEl.placeholder = "Scrivi a Jack...";
    return messaggiEl;
  }

  // ------------------------------------------------------------------ il passaggio
  let partito = false;
  async function vai(href) {
    if (partito) return;
    partito = window.JACK_IN_PARTENZA = true;
    salvaFacciata();
    for (const a of cambia.querySelectorAll("a")) a.classList.toggle("attiva", a.getAttribute("href") === href);
    segnaPastiglia();
    const naviga = () => {
      if (pronta) navigator.serviceWorker?.controller?.postMessage({ tipo: "usa", pagina: href });
      // Il menu aperto aveva aggiunto un passo alla cronologia (Indietro lo chiude, chat-avvio.js): la pagina nuova
      // prende quel posto, cosi' Indietro torna qui con un tocco solo.
      if (history.state?.jackRiquadro) location.replace(href);
      else location.href = href;
      // La pagina di la' non arriva (rete ferma): dopo un po' si vede che sta lavorando, e si puo' riprovare.
      setTimeout(() => { document.body.classList.add("cambio-app"); partito = window.JACK_IN_PARTENZA = false; }, 1500);
    };
    if (senzaMoto()) return naviga();
    if (isMobile()) {
      chiudiSidebar();
      // Il menu si chiude e il velo sparisce; appena e' andato, sotto c'e' la schermata di arrivo.
      await new Promise((ok) => setTimeout(ok, 150));
      try {
        const nuova = href === "/code" ? versoCode() : href === "/chat" ? versoChat() : null;
        // Affiora, e solo quando si vede bene si cambia pagina: durante il cambio lo schermo resta com'e' in quel momento.
        if (nuova) {
          nuova.animate?.([{ opacity: 0, transform: "translateY(6px)" }, { opacity: 1, transform: "none" }], { duration: 170, easing: "ease-out" });
          await new Promise((ok) => setTimeout(ok, 180));
        }
      } catch { /* si passa senza */ }
      return naviga();
    }
    // Computer: la pagina nuova arriva con la transizione. Glielo si dice prima (aspetto.js la prepara nell'altra pagina).
    try { sessionStorage.setItem("jack-passa", href === "/chat" ? "indietro" : "avanti"); } catch { /* arriva senza */ }
    document.documentElement.classList.add("passa");
    document.documentElement.dataset.verso = href === "/chat" ? "indietro" : "avanti";
    setTimeout(naviga, 110); // la pastiglia arriva sulla scheda nuova prima che il browser fermi questa pagina
  }
  cambia.addEventListener("click", (e) => {
    const a = e.target.closest("a");
    if (!a || e.ctrlKey || e.metaKey || e.shiftKey) return; // con Ctrl si apre in un'altra scheda, come ogni link
    e.preventDefault();
    if (a.classList.contains("attiva")) { if (APP_CODE) apriHomeCode(); return; }
    vai(a.getAttribute("href"));
  });
  cambia.addEventListener("pointerdown", prepara, { passive: true });
  // Tornando con Indietro la pagina puo' riapparire com'era, con la facciata addosso: si riprende da capo.
  addEventListener("pageshow", (e) => { if (e.persisted && (partito || document.body.classList.contains("cambio-app"))) location.reload(); });

  voci(localStorage.getItem("jack_code_ok") === "1", localStorage.getItem("jack_team_ok") === "1");
  return { voci, vai, salvaFacciata, qui: QUI };
})();
