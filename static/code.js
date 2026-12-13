// Jack Code: pannello laterale con tre schede.
// - PC: collega il tuo computer a Jack (anche da telefono o da un altro PC con lo stesso account).
// - Browser: un browser dentro l'app, accanto alla chat.
// - Attività: le sessioni di codice su cui Jack sta lavorando (continuano anche se chiudi l'app).
(function () {
  "use strict";
  if (!document.body.classList.contains("modo-code")) return;

  const pannello = document.getElementById("pannello-code");
  const viste = pannello.querySelectorAll(".pc-vista");
  const tab = pannello.querySelector(".pc-tab");
  const vistaPc = pannello.querySelector('[data-vista="pc"]');
  const vistaAtt = pannello.querySelector('[data-vista="attivita"]');
  const iframe = document.getElementById("pc-iframe");
  const urlEl = document.getElementById("pc-url");
  const esterno = document.getElementById("pc-url-esterno");
  let timer = null;
  let browserPronto = false;

  document.querySelector(".benvenuto-testo").textContent = "Cosa programmiamo oggi?";

  function mostra(nome) {
    for (const v of viste) v.hidden = v.dataset.vista !== nome;
    for (const b of tab.children) b.classList.toggle("attivo", b.dataset.val === nome);
    localStorage.setItem("jack_code_tab", nome);
    if (nome === "pc") aggiornaPc();
    if (nome === "attivita") aggiornaAttivita();
    if (nome === "browser" && !iframe.srcdoc && !browserPronto) {
      browserPronto = true;
      vaiA(localStorage.getItem("jack_code_url") || "https://it.wikipedia.org", { storia: false });
    }
  }
  function apri(si) {
    pannello.hidden = !si;
    document.body.classList.toggle("pannello-code-aperto", si);
    localStorage.setItem("jack_code_pannello", si ? "1" : "0");
    clearInterval(timer);
    if (si) {
      mostra(localStorage.getItem("jack_code_tab") || "pc");
      timer = setInterval(() => {
        if (document.hidden) return;
        const t = localStorage.getItem("jack_code_tab");
        if (t === "pc") aggiornaPc();
        else if (t === "attivita") aggiornaAttivita();
      }, 8000);
    }
  }

  // --- PC -------------------------------------------------------------------------------
  function el(tag, cls, testo) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (testo != null) e.textContent = testo;
    return e;
  }

  const postJson = (url, corpo) => fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) });

  async function aggiornaPc() {
    // Non ridisegnare mentre si sta scrivendo nel modulo (nome e password).
    if (vistaPc.contains(document.activeElement) && document.activeElement.tagName === "INPUT") return;
    let s;
    try {
      s = await (await fetch("/api/pc/collegamento")).json();
    } catch {
      return;
    }
    const pezzi = [];
    const ag = s.agente || {};
    const ok = s.pc_qui ? s.controllo : s.collegato;
    const stato = el("div", "pc-stato " + (ok ? "ok" : "no"));
    stato.append(el("span", "pc-pallino"), el("strong", "", s.pc_qui
      ? (s.controllo ? "Jack può usare questo PC" : "Il controllo di questo PC è spento")
      : s.collegato ? `PC collegato: ${s.nome}` : "Nessun PC acceso e collegato"));
    pezzi.push(stato);

    if (s.pc_qui) {
      if (!s.controllo) {
        pezzi.push(el("p", "pc-testo", "Finché è spento, da qui Jack non vede lo schermo e non può toccare niente. Accendilo solo se vuoi che lo usi: le azioni che cambiano qualcosa ti chiedono conferma."));
        const acceso = el("button", "pc-btn primario", "Attiva");
        acceso.onclick = async () => {
          acceso.disabled = true;
          await fetch("/api/preferenze", { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ controllo_pc: true }) });
          aggiornaPc();
        };
        pezzi.push(acceso);
      }
      if (ag.configurato) {
        pezzi.push(el("p", "pc-testo", `Collegato all'account «${ag.utente}». Da telefono o da un altro computer, in Jack Code, Jack può lavorare su questo PC. Resta collegato anche se chiudi questa finestra, e si ricollega da solo quando accendi il PC.`));
        if (ag.errore && !ag.attivo) pezzi.push(el("p", "pc-errore", "Ultimo problema: " + ag.errore + " (riprovo da solo)"));
        const b = el("button", "pc-btn", "Scollega questo PC");
        b.onclick = async () => { await postJson("/api/pc/collega-a-server", { scollega: true }); aggiornaPc(); };
        pezzi.push(b);
      } else {
        pezzi.push(el("p", "pc-testo", "Di solito si collega da solo quando entri nell'app con il tuo account. Se non è successo (per esempio perché online hai una password diversa), collegalo qui una volta: poi resta collegato sempre, anche a finestra chiusa e dopo un riavvio. Nome e password non vengono salvati."));
        const f = el("form", "pc-form");
        const srv = el("input"); srv.value = "https://jack-ai-koka.onrender.com"; srv.setAttribute("aria-label", "Indirizzo di Jack online");
        const nome = el("input"); nome.placeholder = "Nome utente"; nome.autocomplete = "username";
        const pw = el("input"); pw.type = "password"; pw.placeholder = "Password"; pw.autocomplete = "current-password";
        const err = el("p", "pc-errore"); err.hidden = true;
        const vai = el("button", "pc-btn primario", "Collega questo PC");
        f.append(nome, pw, err, vai, el("small", "pc-testo", "Jack online: "), srv);
        f.onsubmit = async (e) => {
          e.preventDefault();
          vai.disabled = true;
          vai.textContent = "Mi collego… (può volerci un minuto)";
          const r = await postJson("/api/pc/collega-a-server", { server: srv.value, username: nome.value, password: pw.value });
          pw.value = "";
          vai.disabled = false;
          vai.textContent = "Collega questo PC";
          if (!r.ok) { err.textContent = (await r.json()).error || "Non riuscito"; err.hidden = false; return; }
          document.activeElement?.blur();
          setTimeout(aggiornaPc, 2500);
        };
        pezzi.push(f);
      }
      pezzi.push(el("p", "pc-testo", "Il controllo si accende e si spegne anche in Impostazioni → Dispositivi."));
    } else if (!s.sviluppatore) {
      pezzi.push(el("p", "pc-testo", "Il controllo del PC è riservato agli account sviluppatore. Puoi comunque scrivere e correggere codice qui in chat."));
    } else if (s.collegato) {
      pezzi.push(el("p", "pc-testo", "Chiedi a Jack quello che vuoi fare sul PC, qui o in qualsiasi chat: file, documenti, comandi, programmi, schermo. Le azioni che cambiano qualcosa ti chiedono conferma (lo scegli in Impostazioni → Dispositivi)."));
    } else {
      pezzi.push(el("p", "pc-testo", "Il tuo PC non risponde: deve essere acceso e collegato a Internet. Se non l'hai mai collegato:"));
      const ol = el("ol", "pc-passi");
      ["Sul PC apri l'app Jack ed entra con il tuo account: si collega da solo.", "Da lì in poi resta collegato sempre, anche ad app chiusa e dopo un riavvio."].forEach((t) => ol.append(el("li", "", t)));
      pezzi.push(ol);
    }
    vistaPc.replaceChildren(...pezzi);
  }

  // --- Browser ---------------------------------------------------------------------------
  // La pagina la scarica il server (/api/code/pagina) e arriva senza script: cosi' si aprono
  // anche i siti che vietano di essere mostrati dentro un'altra app. Link e ricerche dentro
  // la pagina ripassano da qui.
  const caricamento = document.getElementById("pc-caricamento");
  const cronologia = [];
  let richiesta = 0;

  function normalizza(testo) {
    let url = (testo || "").trim();
    if (!url) return "";
    if (/^https?:\/\//i.test(url) || url.startsWith("cerca:")) return url;
    if (/^[\w-]+(\.[\w-]+)+(:\d+)?(\/|$)/.test(url)) return "https://" + url;
    return "cerca:" + url;
  }

  async function vaiA(testo, { storia = true } = {}) {
    const url = normalizza(testo);
    if (!url) return;
    const mia = ++richiesta;
    const ricerca = url.startsWith("cerca:") ? url.slice(6) : "";
    const esternoUrl = ricerca ? "https://duckduckgo.com/?q=" + encodeURIComponent(ricerca) : url;
    urlEl.value = ricerca || url;
    esterno.href = esternoUrl;
    caricamento.hidden = false;
    caricamento.textContent = "Carico la pagina…";
    try {
      const r = await fetch("/api/code/pagina?" + (ricerca ? "q=" + encodeURIComponent(ricerca) : "url=" + encodeURIComponent(url)));
      const d = await r.json();
      if (mia !== richiesta) return;
      if (!r.ok) throw new Error(d.error || "Pagina non disponibile.");
      const dove = d.url || url;
      if (storia && localStorage.getItem("jack_code_url") && localStorage.getItem("jack_code_url") !== dove) {
        cronologia.push(localStorage.getItem("jack_code_url"));
      }
      urlEl.value = d.url || ricerca;
      esterno.href = d.url || esternoUrl;
      localStorage.setItem("jack_code_url", dove);
      iframe.srcdoc = d.html;
      caricamento.hidden = true;
    } catch (e) {
      if (mia !== richiesta) return;
      caricamento.textContent = e.message + " Puoi aprirla con ↗.";
    }
  }

  iframe.addEventListener("load", () => {
    const doc = iframe.contentDocument;
    if (!doc) return;
    doc.addEventListener("click", (e) => {
      const a = e.target.closest && e.target.closest("a[href]");
      if (!a) return;
      e.preventDefault();
      const href = a.href;
      if (/^https?:/i.test(href)) {
        if (href.split("#")[0] === (localStorage.getItem("jack_code_url") || "").split("#")[0] && href.includes("#")) {
          doc.getElementById(decodeURIComponent(href.split("#")[1]))?.scrollIntoView();
        } else vaiA(href);
      }
    });
    doc.addEventListener("submit", (e) => {
      const f = e.target;
      e.preventDefault();
      if ((f.method || "get").toLowerCase() !== "get") {
        caricamento.hidden = false;
        caricamento.textContent = "Questo modulo funziona solo sul sito vero: aprilo con ↗.";
        return;
      }
      const dest = new URL(f.action || doc.baseURI, doc.baseURI);
      new FormData(f).forEach((v, k) => typeof v === "string" && dest.searchParams.set(k, v));
      vaiA(dest.href);
    });
  });
  pannello.querySelector(".pc-barra-url").addEventListener("submit", (e) => { e.preventDefault(); vaiA(urlEl.value); });
  document.getElementById("pc-indietro").addEventListener("click", () => {
    const prima = cronologia.pop();
    if (prima) vaiA(prima, { storia: false });
  });
  // I link nelle risposte di Jack Code si aprono nel browser laterale (tenendo premuto Ctrl: nuova scheda).
  document.getElementById("messaggi").addEventListener("click", (e) => {
    const a = e.target.closest("a[target=_blank]");
    if (!a || e.ctrlKey || e.metaKey) return;
    e.preventDefault();
    apri(true);
    mostra("browser");
    vaiA(a.href);
  });

  // --- Attività --------------------------------------------------------------------------
  async function aggiornaAttivita() {
    let d;
    try {
      d = await (await fetch("/api/code/attivita")).json();
    } catch {
      return;
    }
    const voci = d.attivita || [];
    if (!voci.length) {
      vistaAtt.replaceChildren(el("p", "pc-testo", "Nessun lavoro in corso. Quando chiedi qualcosa a Jack, il lavoro continua sul server anche se chiudi l'app o cambi dispositivo: lo ritrovi qui e nella sessione."));
      return;
    }
    vistaAtt.replaceChildren(...voci.map((v) => {
      const b = el("button", "pc-attivita");
      b.append(el("span", "pc-rotella"), el("strong", "", v.titolo || "Sessione senza titolo"), el("small", "", `da ${Math.max(1, Math.round(v.secondi / 60))} min`));
      b.onclick = () => window.apriSessioneCode?.(v.id);
      return b;
    }));
  }

  tab.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) mostra(b.dataset.val); });
  document.getElementById("btn-pannello-code").addEventListener("click", () => apri(pannello.hidden));
  document.getElementById("pc-chiudi").addEventListener("click", () => apri(false));

  if (localStorage.getItem("jack_code_pannello") === "1" && window.innerWidth > 900) apri(true);
})();
