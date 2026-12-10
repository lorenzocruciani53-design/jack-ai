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

  document.querySelector(".benvenuto-testo").textContent = "Cosa programmiamo oggi?";

  function mostra(nome) {
    for (const v of viste) v.hidden = v.dataset.vista !== nome;
    for (const b of tab.children) b.classList.toggle("attivo", b.dataset.val === nome);
    localStorage.setItem("jack_code_tab", nome);
    if (nome === "pc") aggiornaPc();
    if (nome === "attivita") aggiornaAttivita();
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

  async function aggiornaPc() {
    let s;
    try {
      s = await (await fetch("/api/pc/collegamento")).json();
    } catch {
      return;
    }
    const pezzi = [];
    const stato = el("div", "pc-stato " + (s.collegato || s.pc_qui ? "ok" : "no"));
    stato.append(el("span", "pc-pallino"), el("strong", "", s.pc_qui
      ? "Stai usando Jack sul tuo PC"
      : s.collegato ? `PC collegato: ${s.nome}` : "Nessun PC collegato"));
    pezzi.push(stato);

    if (s.pc_qui) {
      pezzi.push(el("p", "pc-testo", "Jack può già lavorare su questo computer (se il controllo del PC è attivo in Impostazioni → Dispositivi)."));
      const ag = s.agente || {};
      const box = el("div", "pc-box");
      box.append(el("strong", "", "Comandalo anche dal telefono"));
      box.append(el("p", "pc-testo", ag.attivo
        ? `Questo PC è collegato a ${ag.server}: da qualsiasi dispositivo, in Jack Code, Jack può lavorarci sopra.`
        : "Sul telefono apri Jack Code → PC → «Crea codice», poi incolla qui indirizzo e codice."));
      if (ag.errore && !ag.attivo) box.append(el("p", "pc-errore", "Ultimo errore: " + ag.errore));
      if (ag.configurato) {
        const b = el("button", "pc-btn", "Scollega da quel server");
        b.onclick = async () => { await fetch("/api/pc/collega-a-server", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ scollega: true }) }); aggiornaPc(); };
        box.append(b);
      } else {
        const f = el("form", "pc-form");
        const srv = el("input"); srv.placeholder = "https://jack-ai-koka.onrender.com"; srv.value = "https://jack-ai-koka.onrender.com";
        const cod = el("input"); cod.placeholder = "jack-…"; cod.autocomplete = "off";
        const ok = el("button", "pc-btn primario", "Collega questo PC");
        f.append(srv, cod, ok);
        f.onsubmit = async (e) => {
          e.preventDefault();
          const r = await fetch("/api/pc/collega-a-server", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ server: srv.value, codice: cod.value }) });
          if (!r.ok) alert((await r.json()).error || "Non riuscito");
          setTimeout(aggiornaPc, 1500);
        };
        box.append(f);
      }
      pezzi.push(box);
    } else if (!s.sviluppatore) {
      pezzi.push(el("p", "pc-testo", "Il controllo del PC è riservato agli account sviluppatore. Puoi comunque scrivere e correggere codice qui in chat."));
    } else {
      pezzi.push(el("p", "pc-testo", s.collegato
        ? "Jack può leggere e modificare i file del PC (solo nelle cartelle consentite), eseguire codice e aprire programmi. Le azioni rischiose ti chiedono sempre conferma."
        : "Per far lavorare Jack sul tuo computer da qui:"));
      if (!s.collegato) {
        const ol = el("ol", "pc-passi");
        ["Sul PC apri l'app Jack (quella installata su Windows).", "Lì vai in Jack Code → PC.", "Tocca qui sotto «Crea codice» e incollalo sul PC."].forEach((t) => ol.append(el("li", "", t)));
        pezzi.push(ol);
      }
      const b = el("button", "pc-btn" + (s.collegato ? "" : " primario"), s.collegato ? "Crea un nuovo codice (scollega il PC attuale)" : "Crea codice");
      const out = el("div", "pc-codice");
      b.onclick = async () => {
        const r = await fetch("/api/pc/codice", { method: "POST" });
        const d = await r.json();
        if (!r.ok) { out.textContent = d.error; return; }
        out.replaceChildren(el("code", "", d.codice), el("small", "", "Indirizzo del server: " + (d.server || location.origin)));
        const copia = el("button", "pc-btn", "Copia codice");
        copia.onclick = () => navigator.clipboard?.writeText(d.codice).then(() => (copia.textContent = "Copiato ✓"));
        out.append(copia);
      };
      pezzi.push(b, out);
    }
    // Non ridisegnare mentre si sta scrivendo nel modulo.
    if (vistaPc.contains(document.activeElement) && document.activeElement.tagName === "INPUT") return;
    vistaPc.replaceChildren(...pezzi);
  }

  // --- Browser ---------------------------------------------------------------------------
  function vaiA(testo) {
    let url = (testo || "").trim();
    if (!url) return;
    if (!/^https?:\/\//i.test(url)) {
      url = /^[\w-]+(\.[\w-]+)+(\/|$)/.test(url) ? "https://" + url : "https://duckduckgo.com/?q=" + encodeURIComponent(url);
    }
    urlEl.value = url;
    esterno.href = url;
    iframe.src = url;
    localStorage.setItem("jack_code_url", url);
  }
  pannello.querySelector(".pc-barra-url").addEventListener("submit", (e) => { e.preventDefault(); vaiA(urlEl.value); });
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
  const ultimo = localStorage.getItem("jack_code_url");
  if (ultimo) { urlEl.value = ultimo; esterno.href = ultimo; iframe.src = ultimo; }
  else esterno.href = "https://duckduckgo.com";
  if (localStorage.getItem("jack_code_pannello") === "1" && window.innerWidth > 900) apri(true);
})();
