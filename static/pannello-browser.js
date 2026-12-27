// Il pannello di Jack Code (25/12/2026): il Browser vero, il Terminale e le Attivita' in background. Lo accende jackcode.js, che gli
// passa la sessione e gli attrezzi; Modifiche e File restano li'.
//
// Browser: le schede vere le mette il programma (desktop/schede_browser.py) sopra il riquadro vuoto .pb-area. Qui ci sono schede,
// frecce e indirizzo, e si dice al programma dove sta il riquadro. Il motore copre sempre la pagina: quando un menu o una finestra di
// Jack ci passa sopra lo si toglie, e al suo posto resta la foto della scheda.
window.PannelloCode = (function () {
  "use strict";

  function crea({ pannello, sessione, nasci, chat, puoMostrare, api, erroreDa, IC, avviso, esc, el }) {
    const area = pannello.querySelector(".pb-area"), foto = area.querySelector("img"), casa = area.querySelector(".pb-casa");
    const strisce = pannello.querySelector(".pb-schede"), barra = pannello.querySelector(".pb-barra"), campo = barra.querySelector("input");
    const tasto = (k) => barra.querySelector(`[data-fai="${k}"]`);
    // la pagina si e' bloccata, o il motore non e' partito: si dice qui, al suo posto (sotto non si vedrebbe), col modo di ripartire
    const rotta = el("div", "pb-casa", `<div class="pp-vuoto-icona">${IC.browser}</div><div class="pp-vuoto-titolo"></div><div class="pb-voci"><button type="button" class="pb-voce">${IC.ricarica}<span>Ricarica</span></button></div>`);
    rotta.hidden = true;
    rotta.querySelector("button").addEventListener("click", () => chiedi({ fai: "ricarica", n: davanti }));
    area.appendChild(rotta);
    // una finestra che il sito voleva aprire senza un clic: il programma la ferma, e qui si puo' aprire lo stesso
    const nota = el("div", "pb-nota", `<span>Ho fermato una finestra che si apriva da sola.</span><button type="button" class="pb-voce">Aprila</button><button type="button" class="icona-azione" aria-label="Chiudi">${IC.x}</button>`);
    const quale = (s) => `${s.n} ${s.fermata}`, zitte = new Set(); // quelle chiuse dall'utente: non tornano cambiando scheda, ne' se il sito cambia indirizzo
    nota.hidden = true;
    nota.addEventListener("click", (e) => {
      const b = e.target.closest("button"), s = attiva();
      if (!b || !s) return;
      if (b.matches(".pb-voce")) { chiedi({ fai: "aprila", n: s.n }); s.fermata = ""; } else zitte.add(quale(s));
      disegna();
    });
    barra.after(nota);
    let vero = false;            // il programma ha il browser dentro
    let schede = new Map();      // numero -> notizie dal programma
    let davanti = 0, visibile = false, chatAdesso = "", mostrabile = false, coperto = false, mandato = "", mandando = false, fotoDi = 0, fotoQuando = 0;

    const ponte = () => window.pywebview?.api?.browser;
    const chiedi = async (c) => { try { return (await ponte()?.(c)) || { ok: false }; } catch { return { ok: false }; } };
    async function prova() {
      if (vero || !ponte()) return vero;
      vero = !!(await chiedi({ fai: "c_e" })).ok;
      if (vero) { pannello.classList.add("browser-vero"); await cambiaChat(); disegna(); }
      return vero;
    }
    window.addEventListener("pywebviewready", prova);
    prova(); // il programma puo' essersi presentato prima che questa pagina lo ascoltasse

    const mie = () => [...schede.values()].filter((s) => s.chat === chatAdesso).sort((a, b) => a.n - b.n);
    const attiva = () => schede.get(davanti);

    // Prima del primo messaggio la sessione non ha ancora un nome: le schede aperte li' passano a quella che nasce. Il segno vale una
    // volta: riaperta dal menu, quella sessione non deve prendersi le schede della bozza dopo. Se poi resta vuota e si scarta da sola (il
    // messaggio non e' partito, ci hai ripensato) tornano alla bozza: nessuno le ritroverebbe piu', vive, coi tuoi accessi dentro.
    async function cambiaChat() {
      const nuova = chat() || "nuova", mostra = puoMostrare(), nata = window.JACK_CHAT_NATA, scartata = window.JACK_CHAT_SCARTATA;
      window.JACK_CHAT_NATA = window.JACK_CHAT_SCARTATA = "";
      if (!vero) return;
      if (nuova === chatAdesso) {
        if (mostra !== mostrabile) { mostrabile = mostra; await chiedi({ fai: "sessione", chat: nuova, mostra }); }
        return;
      }
      mostrabile = mostra;
      const conosciuta = nuova === "nuova" || (typeof conversazioni !== "undefined" ? conversazioni : []).some((c) => c.id === nuova);
      let prima = chatAdesso;
      chatAdesso = nuova;
      if (scartata && scartata === prima) {
        await chiedi({ fai: "sessione", chat: "nuova", da: prima, mostra: false });
        if (chatAdesso !== nuova) return;
        prima = "nuova";
      }
      const r = await chiedi({ fai: "sessione", chat: nuova, mostra: mostrabile, da: prima === "nuova" && (nata === nuova || !conosciuta) ? prima : "" });
      if (chatAdesso !== nuova) return;
      davanti = r.davanti || 0;
      disegna();
    }

    window.jackBrowser = (e) => {
      if (e.che === "scheda") {
        schede.set(e.n, e);
        if (e.chat === chatAdesso && e.davanti) davanti = e.n;
        if (e.n === davanti && !e.carica) setTimeout(() => attiva()?.carica || scatta(), 500); // se intanto ne arriva un'altra, quando c'e' lei
      } else if (e.che === "chiusa") {
        schede.delete(e.n);
        if (e.chat === chatAdesso) davanti = e.davanti;
      } else if (e.che === "apri" && e.chat === chatAdesso) {
        pannello.dispatchEvent(new CustomEvent("mostra-vista", { detail: "anteprima" })); // Jack ci sta lavorando: si vede
      } else if (e.che === "tasto" && e.chat === chatAdesso) {
        if (e.tasto === "t") nuovaScheda(); else { campo.focus(); campo.select(); }
      } else if (e.che === "avviso" && e.chat === chatAdesso) {
        avviso(e.testo);
      }
      disegna();
    };

    // Le schede si aggiornano sul posto: rifarle a ogni notizia (il titolo, il caricamento) farebbe perdere il clic fatto in quell'istante.
    // Quando sono tante scorrono; il «+» resta sempre a portata.
    const pezzi = new Map(), fila = el("div", "pb-fila");
    fila.addEventListener("wheel", (e) => { if (!e.deltaX) fila.scrollLeft += document.dir === "rtl" ? -e.deltaY : e.deltaY; }, { passive: true });
    const piu = el("button", "icona-azione pb-piu", IC.piu);
    piu.type = "button";
    piu.dataset.tip = "Nuova scheda";
    piu.addEventListener("click", () => nuovaScheda());
    strisce.append(fila, piu);
    function pezzo(x) {
      let b = pezzi.get(x.n);
      if (!b) {
        b = el("div", "", `<span class="pb-icona">${IC.browser}</span><span class="pb-nome" data-no-traduci></span><button type="button" class="pb-x" aria-label="Chiudi la scheda">${IC.x}</button>`);
        b.setAttribute("role", "tab");
        b.tabIndex = 0;
        b.dataset.n = x.n;
        pezzi.set(x.n, b);
      }
      b.className = "pb-scheda" + (x.n === davanti ? " selezionata" : "") + (x.jack ? " di-jack" : "") + (x.carica ? " carica" : "");
      b.setAttribute("aria-selected", String(x.n === davanti));
      b.title = x.titolo || x.url || "Nuova scheda";
      const nome = b.querySelector(".pb-nome"), detto = x.titolo || x.url.replace(/^https?:\/\/(www\.)?/, "") || "Nuova scheda";
      if (nome.textContent !== detto) nome.textContent = detto;
      nome.toggleAttribute("data-no-traduci", detto !== "Nuova scheda");
      if (b.dataset.icona !== (x.icona || "")) {
        b.dataset.icona = x.icona || "";
        const posto = b.querySelector(".pb-icona");
        posto.innerHTML = IC.browser;
        if (x.icona) {
          const i = new Image(14, 14);
          i.referrerPolicy = "no-referrer";
          i.onload = () => { if (b.dataset.icona === x.icona) posto.replaceChildren(i); };
          i.src = x.icona;
        }
      }
      return b;
    }
    let daDisegnare = 0, inVista = 0;
    function disegna() {
      if (daDisegnare) return;
      daDisegnare = setTimeout(() => {
        daDisegnare = 0;
        const s = attiva(), ora = mie();
        for (const [n, b] of pezzi) if (!ora.some((x) => x.n === n)) { b.remove(); pezzi.delete(n); }
        for (const x of ora) { const b = pezzo(x); if (b.parentNode !== fila) fila.append(b); }
        if (davanti !== inVista && fila.offsetWidth) { // solo quando cambia: a ogni notizia la striscia scapperebbe a chi la scorre
          inVista = davanti;
          const f = fila.getBoundingClientRect(), b = pezzi.get(davanti)?.getBoundingClientRect() || f;
          fila.scrollLeft += Math.min(b.left - f.left, 0) || Math.max(b.right - f.right, 0); // scrollIntoView sposterebbe anche la pagina, mentre il pannello entra
        }
        tasto("indietro").disabled = !s?.indietro;
        tasto("avanti").disabled = !s?.avanti;
        tasto("ricarica").disabled = !s?.url;
        tasto("ricarica").innerHTML = s?.carica ? IC.x : IC.ricarica;
        tasto("ricarica").dataset.tip = s?.carica ? "Ferma" : "Ricarica";
        if (document.activeElement !== campo) campo.value = s?.url || "";
        const vuota = !s?.url && !s?.carica;
        rotta.hidden = !s?.guasto;
        rotta.querySelector(".pp-vuoto-titolo").textContent = s?.guasto || "";
        casa.hidden = !vuota || !rotta.hidden;
        area.classList.toggle("vuota", vuota);
        nota.hidden = !s?.fermata || zitte.has(quale(s));
        nota.querySelector(".pb-voce").hidden = s?.fermata === "about:blank"; // l'avrebbe riempita il sito: aprirla adesso non mostra niente
        posto();
      }, 15);
    }

    async function nuovaScheda(url = "") {
      url = typeof url === "string" ? url : "";
      const r = await chiedi({ fai: "nuova", url });
      if (r.errore) avviso(r.errore);
      if (!url) setTimeout(() => campo.focus(), 60);
      return r.n;
    }
    async function vai(url) {
      if (!url.trim()) return;
      if (attiva()) await chiedi({ fai: "vai", n: davanti, url }); else await nuovaScheda(url);
    }
    const scegli = (n) => { davanti = n; disegna(); chiedi({ fai: "scegli", n, tasti: true }); }; // «tasti»: la tastiera passa a quella pagina
    strisce.addEventListener("click", (e) => {
      const n = Number(e.target.closest(".pb-scheda")?.dataset.n);
      if (!n) return;
      if (e.target.closest(".pb-x")) { chiedi({ fai: "chiudi", n }); return; }
      scegli(n);
    });
    strisce.addEventListener("auxclick", (e) => { // la rotella chiude, come in ogni browser
      const n = Number(e.target.closest(".pb-scheda")?.dataset.n);
      if (n && e.button === 1) chiedi({ fai: "chiudi", n });
    });
    strisce.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.matches(".pb-scheda")) e.target.click(); });
    // un documento preparato da un sito (blob:) vive solo nella sua scheda: Invio sul suo indirizzo lo cercherebbe su Google
    const fuori = (u) => /^https?:/i.test(u || "");
    barra.addEventListener("submit", (e) => { e.preventDefault(); const u = campo.value; campo.blur(); if (fuori(u) || u !== attiva()?.url) vai(u); });
    // I tasti di ogni browser. Col cursore dentro il sito li prende il programma; in chat, o in un'altra casella, restano di chi scrive.
    document.addEventListener("keydown", (e) => {
      if (!vero || !visibile || e.altKey || !(e.target === document.body || pannello.contains(e.target))) return;
      const k = e.key === "F5" ? "r" : e.ctrlKey ? e.key.toLowerCase() : "", ora = mie();
      if (k === "t") nuovaScheda();
      else if (k === "w") chiedi({ fai: "chiudi", n: davanti, tasti: true });
      else if (k === "l") { campo.focus(); campo.select(); }
      else if (k === "r" && attiva()?.url) chiedi({ fai: "ricarica", n: davanti });
      else if (k === "tab" && ora.length) scegli(ora.at((ora.findIndex((x) => x.n === davanti) + (e.shiftKey ? -1 : 1)) % ora.length).n);
      else return;
      e.preventDefault();
    });
    campo.addEventListener("focus", () => setTimeout(() => campo.select(), 0));
    campo.addEventListener("keydown", (e) => { if (e.key === "Escape") { campo.value = attiva()?.url || ""; campo.blur(); } });
    barra.addEventListener("click", (e) => {
      const fai = e.target.closest("[data-fai]")?.dataset.fai;
      if (!fai) return;
      if (fai === "altro") { menu(e.target.closest("button")); return; }
      chiedi({ fai: fai === "ricarica" && attiva()?.carica ? "ferma" : fai, n: davanti });
    });
    function menu(b) {
      const r = b.getBoundingClientRect();
      mostraMenu(r.right - 220, r.bottom + 6, [
        ...(fuori(attiva()?.url) ? [{ icona: IC.fuori, testo: "Apri nel tuo browser", azione: () => window.open(attiva().url, "_blank", "noopener") }] : []),
        { icona: IC.cestino, testo: "Esci da tutti i siti", pericolo: true, azione: async () => {
          if (!(await window.chiediConferma({ titolo: "Uscire da tutti i siti?", testo: "Le schede si chiudono e nel browser di Jack dovrai rifare gli accessi. Il tuo browser non cambia.", ok: "Esci", pericolo: true }))) return;
          avviso((await chiedi({ fai: "svuota" })).ok ? "Sei uscito da tutti i siti." : "Non sono riuscito a uscire dai siti: riprova.");
        } },
      ]);
    }

    // ---- dove sta il riquadro, e se qualcosa di Jack ci passa sopra
    function sopra() {
      const r = area.getBoundingClientRect();
      if (r.width < 60 || r.height < 60) return false;
      return [[0.5, 0.5], [0.04, 0.04], [0.96, 0.04], [0.04, 0.96], [0.96, 0.96], [0.5, 0.04], [0.04, 0.5], [0.96, 0.5]].some(([x, y]) => {
        const e = document.elementFromPoint(r.left + r.width * x, r.top + r.height * y);
        return e && !area.contains(e) && !pannello.querySelector(".pp-maniglia")?.contains(e);
      });
    }
    async function posto() {
      if (!vero) return;
      const s = attiva(), r = area.getBoundingClientRect(), si = visibile && !!s && !casaAperta() && rotta.hidden && !document.hidden && r.width >= 60;
      coperto = si && sopra();
      area.classList.toggle("coperta", coperto && fotoDi === davanti);
      const dove = si ? { x: r.left, y: r.top, w: r.width, h: r.height, dpr: window.devicePixelRatio, coperto } : { w: 0, h: 0 };
      const testo = JSON.stringify(dove);
      if (testo === mandato || mandando) return;
      mandato = testo;
      mandando = true;                  // uno alla volta: trascinando il bordo parte sempre e solo l'ultima misura
      await chiedi({ fai: "posto", ...dove });
      mandando = false;
      posto();
    }
    const casaAperta = () => !casa.hidden;
    async function scatta() {
      const s = attiva();
      if (!vero || !visibile || coperto || !s?.url || s.guasto || (fotoDi === s.n && Date.now() - fotoQuando < 1500)) return;
      fotoQuando = Date.now();
      const r = await chiedi({ fai: "foto", n: s.n });
      if (r.foto && davanti === s.n) { foto.src = r.foto; fotoDi = s.n; }
    }
    new ResizeObserver(posto).observe(area);
    window.addEventListener("resize", () => { posto(); cambiaChat(); }, { passive: true });
    window.addEventListener("jack-riquadro", cambiaChat); // un'altra chat accanto: qui il pannello non ci sta piu', o ci sta di nuovo
    new MutationObserver(posto).observe(document.body, { childList: true });
    document.addEventListener("visibilitychange", posto);
    pannello.addEventListener("animationend", posto);
    pannello.addEventListener("pointerenter", scatta);   // il mouse torna dalla pagina a Jack: magari apre un menu
    let guardia = 0;
    function mostra(si) {
      visibile = si;
      clearInterval(guardia);
      if (si) { guardia = setInterval(posto, 250); prova(); cambiaChat(); disegnaCasa(); } // i menu che non nascono in fondo al body
      disegna();
    }

    // ---- la scheda vuota: le pagine della sessione e i programmi accesi
    let pagineCasa = [];
    function disegnaCasa() {
      const accesi = attivita.filter((a) => a.accesa && a.indirizzo);
      const voci = [...accesi.map((a) => [IC.play, a.indirizzo.replace(/^https?:\/\//, "").replace(/\/$/, ""), a.indirizzo]), ...pagineCasa.map((p) => [IC.file, p.nome, p.url])];
      const lista = casa.querySelector(".pb-voci");
      lista.replaceChildren(...voci.slice(0, 8).map(([icona, nome, url]) => {
        const b = el("button", "pb-voce", `${icona}<span data-no-traduci>${esc(nome)}</span>`);
        b.type = "button";
        b.addEventListener("click", () => vai(url));
        return b;
      }));
    }

    // ------------------------------------------------------------------ Terminale
    const vistaT = pannello.querySelector(".pt"), schedeT = vistaT.querySelector(".pt-schede"), uscita = vistaT.querySelector(".pt-uscita");
    const riga = vistaT.querySelector(".pt-riga"), campoT = riga.querySelector("input"), segnoT = riga.querySelector("span"), stop = vistaT.querySelector(".pt-stop");
    let terminali = [], qui = null, contaT = 0, sessioneT = null;
    // Prima del primo messaggio la chat non c'e' ancora: i programmi stanno sotto il nome della sessione, e ogni terminale si ricorda il suo.
    const mia = () => chat() || "sessione-" + sessione().id;
    const editor = (azione, extra = {}) => api("/api/code/editor", { json: { progetto: sessione().id, chat: mia(), azione, ...extra } });

    function nuovoTerminale() {
      const t = { id: ++contaT, nome: "Terminale" + (terminali.length ? " " + contaT : ""), righe: [], cartella: "", n: 0, da: 0, storia: [], pos: 0, vivo: true, chat: sessione() ? mia() : "" };
      terminali.push(t);
      scegliT(t);
      return t;
    }
    function scegliT(t) {
      qui = t;
      uscita.textContent = "";
      for (const [tipo, testo] of t.righe) mostraRiga(tipo, testo);
      disegnaT();
      if (visto === "terminale") campoT.focus({ preventScroll: true });
    }
    function disegnaT() {
      schedeT.replaceChildren(...terminali.map((t) => {
        const b = el("button", "pt-scheda" + (t === qui ? " selezionata" : "") + (t.n ? " accesa" : ""), `<span data-no-traduci>${esc(t.nome)}</span><i aria-label="Chiudi">${IC.x}</i>`);
        b.type = "button";
        b.addEventListener("click", (e) => {
          if (!e.target.closest("i")) { scegliT(t); return; }
          if (t.n) editor("attivita_ferma", { numero: t.n, chat: t.chat });
          t.vivo = false;
          terminali = terminali.filter((x) => x !== t);
          if (qui === t) { if (terminali.length) scegliT(terminali.at(-1)); else nuovoTerminale(); } else disegnaT();
        });
        return b;
      }), Object.assign(el("button", "icona-azione", IC.piu), { type: "button", title: "Nuovo terminale", onclick: () => nuovoTerminale() }));
      segnoT.textContent = qui?.n ? "›" : (qui?.cartella.split(/[\\/]/).filter(Boolean).at(-1) || "") + " ›";
      stop.hidden = !qui?.n;
      campoT.placeholder = qui?.n ? "Scrivi al programma" : "Comando";
    }
    function mostraRiga(tipo, testo) {
      const ultima = uscita.lastElementChild, giu = uscita.scrollHeight - uscita.scrollTop - uscita.clientHeight < 40;
      if (!tipo && ultima && ultima.className === "ec-out") ultima.firstChild.appendData(testo);
      else {
        const r = el("div", "ec-out" + (tipo ? " " + tipo : ""));
        r.appendChild(document.createTextNode(testo));
        uscita.appendChild(r);
      }
      if (giu) uscita.scrollTop = uscita.scrollHeight;
    }
    function scriviT(t, tipo, testo) {
      const u = t.righe.at(-1);
      if (!tipo && u && !u[0]) u[1] = (u[1] + testo).slice(-120000); else t.righe.push([tipo, testo]);
      if (t.righe.length > 400) t.righe.splice(0, 100);
      if (t !== qui) return;
      mostraRiga(tipo, testo);
      if (!tipo && uscita.lastElementChild.firstChild.length > 200000) scegliT(t);
    }
    // Legge le scritte di un programma finche' va: una richiesta aperta alla volta, che torna appena c'e' qualcosa. Ferma se non si guarda.
    async function segui(t) {
      const id = sessioneT;
      while (t.vivo && t.n && sessioneT === id) {
        if (!visibileT(t)) { await new Promise((v) => setTimeout(v, 600)); continue; }
        const r = await editor("attivita_leggi", { numero: t.n, chat: t.chat, da: t.da, attesa: 8 }).catch(() => null);
        if (!r || r.status === 0) { await new Promise((v) => setTimeout(v, 2000)); continue; }
        if (!r.ok) { scriviT(t, "errore", await erroreDa(r)); t.n = 0; break; }
        const d = await r.json();
        if (d.da > t.da) scriviT(t, "info", "…");
        if (d.testo) scriviT(t, "", d.testo);
        t.da = d.a;
        if (!d.accesa && !d.testo) {
          t.n = 0;
          if (d.fermata) scriviT(t, "info", "Fermato."); else if (d.codice) scriviT(t, "errore", `Finito con codice ${d.codice}.`);
          caricaAttivita();
        }
      }
      disegnaT();
    }
    const visibileT = (t) => t === qui && visto === "terminale" && !pannello.hidden && !document.hidden;

    const ESCE_CD = /^cd(?:\s+\/d)?\s+(.+)$/i;
    async function lancia(comando, t = qui || nuovoTerminale()) {
      if (!sessione()) { // la schermata iniziale: il primo comando fa nascere la sessione
        if (!(await nasci(comando))) { if (!campoT.value) campoT.value = comando; return; }
        t = qui || nuovoTerminale();
        t.storia.push(comando);
        t.pos = t.storia.length;
      }
      if (t.n) t = nuovoTerminale();
      const win = !t.cartella.startsWith("/") && (sessione().luogo?.cartella || "").match(/^[a-z]:|\\/i);
      const cd = win ? `cd /d` : `cd`, va = comando.match(ESCE_CD), prima = t.cartella ? `${cd} "${t.cartella}" && ` : "";
      scriviT(t, "ingresso", "› " + comando);
      if (!t.chat) t.chat = mia();
      const r = await editor("attivita_avvia", { chat: t.chat, comando: va ? `${prima}${cd} "${va[1].replace(/^"|"$/g, "")}" && ${win ? "cd" : "pwd"}` : prima + comando }).catch(() => null);
      if (!r || r.status === 0) { scriviT(t, "errore", "Connessione assente: riprova."); return; }
      if (!r.ok) { scriviT(t, "errore", await erroreDa(r)); return; }
      const d = await r.json();
      if (va) {
        let x = d;
        for (let i = 0; i < 10 && x.accesa; i++) x = await (await editor("attivita_leggi", { numero: d.n, chat: t.chat, attesa: 1 })).json();
        if (x.codice === 0) t.cartella = String(x.testo).trim().split("\n").at(-1).trim(); else scriviT(t, "errore", String(x.testo || "").trim());
        disegnaT();
        return;
      }
      if (!d.n) { // un Jack sul PC di prima: il comando e' gia' finito
        if (d.testo) scriviT(t, d.codice ? "errore" : "", d.testo + "\n");
        return;
      }
      t.n = d.n;
      t.da = 0;
      disegnaT();
      segui(t);
    }
    riga.addEventListener("submit", async (e) => {
      e.preventDefault();
      const c = campoT.value, t = qui;
      campoT.value = "";
      if (t.n) {
        scriviT(t, "ingresso", c);
        const r = await editor("attivita_scrivi", { numero: t.n, chat: t.chat, testo: c });
        if (!r.ok) scriviT(t, "errore", await erroreDa(r));
        return;
      }
      if (!c.trim()) return;
      if (t.storia.at(-1) !== c) t.storia.push(c);
      t.pos = t.storia.length;
      if (/^(cls|clear)$/i.test(c.trim())) { t.righe = []; scegliT(t); return; }
      lancia(c.trim(), t);
    });
    campoT.addEventListener("keydown", (e) => {
      if (e.ctrlKey && e.key.toLowerCase() === "c" && campoT.selectionStart === campoT.selectionEnd && qui?.n) { e.preventDefault(); stop.click(); return; }
      if (e.key !== "ArrowUp" && e.key !== "ArrowDown") return;
      e.preventDefault();
      qui.pos = Math.max(0, Math.min(qui.storia.length, qui.pos + (e.key === "ArrowUp" ? -1 : 1)));
      campoT.value = qui.storia[qui.pos] || "";
    });
    stop.addEventListener("click", () => { if (qui?.n) editor("attivita_ferma", { numero: qui.n, chat: qui.chat }); });
    uscita.addEventListener("click", () => { if (!String(getSelection())) campoT.focus({ preventScroll: true }); });

    // ------------------------------------------------------------------ Attivita' in background
    const vistaA = pannello.querySelector(".pa");
    let attivita = [], timerA = 0;
    const durata = (s) => (s < 60 ? `${s} s` : s < 3600 ? `${Math.floor(s / 60)} min` : `${Math.floor(s / 3600)} h`);
    async function caricaAttivita() {
      clearTimeout(timerA);
      if (!sessione()) { attivita = []; disegnaA(); return; }
      const c = chat(), r = await editor("attivita_elenco").catch(() => null);
      if (c !== chat()) return;
      if (r?.ok) attivita = ((await r.json()).attivita || []).sort((a, b) => Number(b.accesa) - Number(a.accesa) || b.n - a.n);
      disegnaA();
      disegnaCasa();
      if (visto === "attivita" && !pannello.hidden && !document.hidden) timerA = setTimeout(caricaAttivita, 3000);
    }
    function disegnaA() {
      const accese = attivita.filter((a) => a.accesa).length;
      pannello.dispatchEvent(new CustomEvent("conta-attivita", { detail: accese }));
      if (!attivita.length) {
        vistaA.innerHTML = `<div class="pp-vuoto"><div class="pp-vuoto-icona">${IC.play}</div><div class="pp-vuoto-titolo">Niente in background</div>
          <div class="pp-vuoto-testo">I programmi che Jack lascia accesi mentre lavora compaiono qui.</div></div>`;
        return;
      }
      vistaA.replaceChildren(...attivita.map((a) => {
        const stato = a.accesa ? "accesa" : a.fermata ? "fermata" : a.codice ? "errore" : "finita";
        const b = el("div", `pa-voce ${stato}`, `<span class="pa-punto"></span><div class="pa-testi"><div class="pa-nome" data-no-traduci>${esc(a.comando)}</div>
          <div class="pa-sotto"><span>${{ accesa: "In corso", fermata: "Fermato", errore: "Finito con un errore", finita: "Finito" }[stato]}</span> · <span data-no-traduci>${durata(a.secondi)}</span></div>
          ${a.ultima ? `<div class="pa-ultima" data-no-traduci>${esc(a.ultima)}</div>` : ""}</div><div class="pa-azioni"></div>`);
        const azioni = b.querySelector(".pa-azioni"), metti = (icona, tip, fai) => {
          const x = el("button", "icona-azione", icona);
          x.type = "button";
          x.dataset.tip = tip;
          x.addEventListener("click", fai);
          azioni.appendChild(x);
        };
        if (a.accesa && a.indirizzo) metti(IC.browser, "Apri nel browser", () => apriIndirizzo(a.indirizzo));
        metti(IC.terminale, "Vedi le scritte", () => aggancia(a));
        if (a.accesa) metti(IC.x, "Ferma", async () => { await editor("attivita_ferma", { numero: a.n }); setTimeout(caricaAttivita, 400); });
        return b;
      }));
    }
    function aggancia(a) {
      let t = terminali.find((x) => x.aggancio === a.n);
      if (!t) {
        t = nuovoTerminale();
        Object.assign(t, { chat: mia(), nome: a.comando.slice(0, 28), aggancio: a.n, n: a.n, da: 0 });
        segui(t);
      }
      scegliT(t);
      pannello.dispatchEvent(new CustomEvent("mostra-vista", { detail: "terminale" }));
    }
    async function apriIndirizzo(url) {
      if (!(await prova())) { window.open(url, "_blank", "noopener"); return; }
      pannello.dispatchEvent(new CustomEvent("mostra-vista", { detail: "anteprima" }));
      const gia = mie().find((s) => s.url.startsWith(url));
      if (gia) { davanti = gia.n; await chiedi({ fai: "scegli", n: gia.n }); disegna(); } else await nuovaScheda(url);
    }
    window.addEventListener("jack-attivita", () => caricaAttivita());

    // ------------------------------------------------------------------ quello che usa jackcode.js
    let visto = "";
    return {
      vero: () => vero,
      guardata() { // la pagina che l'utente sta guardando, per Jack («riassumi questa pagina»): sito e percorso, perche' dopo ci possono essere chiavi
        const s = vero && visibile && attiva(), m = s && /^(?:blob:)?https?:\/\/(?:[^/?#]*@)?([^?#]+)/.exec(s.url || "");
        return m && { titolo: String(s.titolo || "").slice(0, 80), indirizzo: m[1].slice(0, 120) };
      },
      async mostraProgramma(n) { // il terminale con le scritte di quel programma
        await caricaAttivita();
        const a = attivita.find((x) => x.n === n);
        if (a) aggancia(a); else pannello.dispatchEvent(new CustomEvent("mostra-vista", { detail: "terminale" }));
      },
      prova,
      vista(v, aperto) { // la vista davanti ("" = pannello chiuso)
        visto = aperto ? v : "";
        mostra(visto === "anteprima");
        if (visto === "terminale") { if (!terminali.length) nuovoTerminale(); disegnaT(); setTimeout(() => campoT.focus({ preventScroll: true }), 0); }
        if (visto === "attivita") caricaAttivita();
      },
      cambiata() { // un'altra sessione o un'altra chat
        cambiaChat();
        const adesso = (sessione()?.id || "") + "/" + (chat() || "");
        if (adesso === sessioneT) return;
        const nata = sessioneT === (sessione()?.id || "") + "/"; // la chat e' nata adesso: i terminali restano
        sessioneT = adesso;
        if (nata) return;
        terminali.forEach((t) => { t.vivo = false; });
        terminali = [];
        qui = null;
        uscita.textContent = "";
        attivita = [];
        if (visto === "terminale") nuovoTerminale();
        caricaAttivita();
      },
      pagine(elenco) { pagineCasa = elenco; disegnaCasa(); },
      async pagina(url) { // una pagina che Jack ha scritto: si aggiorna nella sua scheda, o se ne apre una
        const radice = url.replace(/[^/]*$/, ""), gia = mie().find((s) => s.url.startsWith(radice.split("/").slice(0, 6).join("/")));
        if (!gia) { await nuovaScheda(url); return; }
        davanti = gia.n;
        await chiedi({ fai: "scegli", n: gia.n });
        await chiedi({ fai: "vai", n: gia.n, url });
      },
      ricarica: () => chiedi({ fai: "ricarica", n: davanti }),
      lancia,
      libero: () => !qui?.n,
    };
  }
  return { crea };
})();
