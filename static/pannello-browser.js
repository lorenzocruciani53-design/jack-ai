// Il pannello di Jack Code (25/12/2026): il Browser vero, il Terminale e le Attivita' in background. Lo accende jackcode.js, che gli
// passa la sessione e gli attrezzi; Modifiche e File restano li'.
//
// Browser: le schede vere le mette il programma (desktop/schede_browser.py) sopra il riquadro vuoto .pb-area. Qui ci sono schede,
// frecce e indirizzo, e si dice al programma dove sta il riquadro. Il motore copre sempre la pagina: quando un menu o una finestra di
// Jack ci passa sopra lo si toglie, e al suo posto resta la foto della scheda.
window.PannelloCode = (function () {
  "use strict";

  function crea({ pannello, sessione, nasci, chat, puoMostrare, stretta = () => false, api, erroreDa, IC, avviso, esc, el }) {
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
    // Una chiave passa da un sito all'altro (app/passi_chiave.py): sotto all'indirizzo si vede a che punto si e', e le due schede prendono il nome del loro passo.
    const PASSI = ["Copia", "Incolla", "Salva"];
    const via = el("div", "pb-via", PASSI.map((t, i) => `<span class="pbv"><i>${i + 1}</i><span>${t}</span></span>`).join('<span class="pbv-tratto"></span>') + '<small data-no-traduci></small><b>Fatto</b>');
    via.setAttribute("role", "status");
    via.hidden = true;
    nota.after(via);
    let tappe = null, viaTra = 0;
    window.addEventListener("jack-passi", (e) => {
      let p = null;
      try { p = JSON.parse(e.detail); } catch {}
      clearTimeout(viaTra);
      tappe = p?.da || p?.a ? { ...p, chat: chatAdesso, schede: tappe?.chat === chatAdesso ? tappe.schede : [] } : null;
      disegna();
    });
    const nelSito = (x, casa) => { try { const h = new URL(x.url).hostname; return !!casa && (h === casa || h.endsWith("." + casa)); } catch { return false; } };
    function passiDelleSchede() { // scheda -> il suo passo. E' quella dove ha lavorato Jack, e il nome le resta anche mentre lui e' nell'altra
      const quali = new Map();
      if (tappe?.chat === chatAdesso) [tappe.da, tappe.a].forEach((casa, i) => {
        const sue = mie().filter((s) => !quali.has(s.n) && nelSito(s, casa)), x = sue.find((s) => s.n === tappe.schede[i]) || sue.filter((s) => s.jack).pop();
        if (x) quali.set((tappe.schede[i] = x.n), i);
      });
      return quali;
    }
    function disegnaVia() {
      via.hidden = tappe?.chat !== chatAdesso;
      if (via.hidden) return;
      via.classList.toggle("finita", tappe.fatti > 2);
      via.querySelectorAll(".pbv").forEach((x, i) => {
        const come = i < tappe.fatti ? "fatto" : i === tappe.fatti ? "ora" : "";
        if (x.dataset.come === come) return;
        x.dataset.come = come;
        x.firstChild.innerHTML = come === "fatto" ? IC.spunta : i + 1;
      });
      via.querySelector("small").textContent = tappe.fatti ? tappe.a : tappe.da;
    }
    let vero = false;            // il programma ha il browser dentro
    let schede = new Map();      // numero -> notizie dal programma
    let davanti = 0, visibile = false, chatAdesso = "", mostrabile = false, coperto = false, mandato = "", mandando = false, fotoDi = 0, fotoQuando = 0;
    // Jack sta rispondendo in questa chat: la luna gira attorno alla sua scheda e la cornice del sito si accende (stile-piani-code.css)
    const casella = document.getElementById("form-invio"), segnaLavoro = () => {
      const lavora = !!casella?.classList.contains("occupata");
      pannello.classList.toggle("al-lavoro", lavora);
      clearTimeout(viaTra);
      if (!lavora && tappe && !tappe.resta) viaTra = setTimeout(() => { tappe = null; disegna(); }, tappe.fatti > 2 ? 8000 : 1500); // finita la risposta i passi se ne vanno; se una pagina aspetta te restano
    };
    if (casella) new MutationObserver(segnaLavoro).observe(casella, { attributes: true, attributeFilter: ["class"] });
    segnaLavoro();
    let perTe = 0;               // il sito che ti ha messo davanti Jack (la guida, o dove lavora): fino a fine risposta l'anteprima non lo copre

    const ponte = () => window.pywebview?.api?.browser;
    const chiedi = async (c) => { try { return (await ponte()?.(c)) || { ok: false }; } catch { return { ok: false }; } };
    let provando = null, prove = 0; // un guasto del momento (la finestra si sta ancora preparando) non puo' togliere il browser fino alla prossima apertura: si riprova, sempre meno spesso
    async function chiediSeCe() {
      const r = await chiedi({ fai: "c_e" });
      vero = !!r.ok;
      if (vero) { pannello.classList.add("browser-vero"); await cambiaChat(); disegna(); }
      else if (r.guasto && prove < 6) setTimeout(prova, 2000 * 2 ** prove++);
      return vero;
    }
    async function prova() {
      if (vero || !ponte()) return vero;
      return (provando ||= chiediSeCe().finally(() => { provando = null; }));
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
        if (mostra !== mostrabile) { mostrabile = mostra; await chiedi({ fai: "sessione", chat: nuova, mostra, stretta: stretta() }); }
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
      const r = await chiedi({ fai: "sessione", chat: nuova, mostra: mostrabile, stretta: stretta(), da: prima === "nuova" && (nata === nuova || !conosciuta) ? prima : "" });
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
        perTe = davanti;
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
    function pezzo(x, passo) {
      let b = pezzi.get(x.n);
      if (!b) {
        b = el("div", "", `<span class="pb-icona">${IC.browser}</span><b class="pb-num"></b><span class="pb-nome" data-no-traduci></span><button type="button" class="pb-x" aria-label="Chiudi la scheda">${IC.x}</button>`);
        b.setAttribute("role", "tab");
        b.tabIndex = 0;
        b.dataset.n = x.n;
        pezzi.set(x.n, b);
      }
      b.className = "pb-scheda" + (x.n === davanti ? " selezionata" : "") + (x.jack ? " di-jack" : "") + (x.carica ? " carica" : "") + (passo >= 0 ? tappe.fatti > passo ? " passo fatto" : " passo" : "");
      b.setAttribute("aria-selected", String(x.n === davanti));
      b.title = x.titolo || x.url || "Nuova scheda";
      const nome = b.querySelector(".pb-nome"), detto = passo >= 0 ? PASSI[passo] : x.titolo || x.url.replace(/^https?:\/\/(www\.)?/, "") || "Nuova scheda";
      if (nome.textContent !== detto) nome.textContent = detto;
      nome.toggleAttribute("data-no-traduci", !(passo >= 0) && detto !== "Nuova scheda");
      b.querySelector(".pb-num").textContent = passo >= 0 ? passo + 1 : "";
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
        const s = attiva(), ora = mie(), quali = passiDelleSchede();
        for (const [n, b] of pezzi) if (!ora.some((x) => x.n === n)) { b.remove(); pezzi.delete(n); }
        for (const x of ora) { const b = pezzo(x, quali.get(x.n)); if (b.parentNode !== fila) fila.append(b); }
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
        area.classList.toggle("di-jack", !!s?.jack);
        nota.hidden = !s?.fermata || zitte.has(quale(s));
        nota.querySelector(".pb-voce").hidden = s?.fermata === "about:blank"; // l'avrebbe riempita il sito: aprirla adesso non mostra niente
        disegnaVia();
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
      if (window.GuidaJack?.attiva) return true; // il riquadro, la freccia e la scritta della guida passerebbero sotto al sito: intanto c'e' la sua foto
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
    window.addEventListener("jack-guida-stato", posto);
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

    // ---- l'anteprima: le pagine che Jack scrive. Le sue schede si riconoscono dal progetto: il resto dell'indirizzo cambia a ogni ingresso
    // nella sessione, e scade dopo quattro ore.
    const messe = new Map();     // scheda -> la pagina che ci ha messo Jack: se ce n'e' un'altra ci sei andato tu
    const diAnteprima = (url) => (url.startsWith(location.origin) && /\/code\/anteprima\/[^/.]+\.([^/.]+)\.(\d+)\.[^/.]+\/([^?#]*)/.exec(url)) || [];
    const anteprime = () => mie().filter((s) => diAnteprima(s.url)[1] === sessione().id);
    const sito = () => visibile && !!attiva()?.url && !diAnteprima(attiva().url)[1]; // davanti c'e' un sito, non una pagina di questa sessione
    // Si ricaricano dove sono, senza passare davanti a quello che guardi. radice: l'indirizzo di adesso, per una che sta per scadere.
    const rinfresca = (radice) => anteprime().forEach((s) => {
      const [, , scade, p] = diAnteprima(s.url);
      chiedi(scade * 1000 > Date.now() + 60000 ? { fai: "ricarica", n: s.n } : { fai: "vai", n: s.n, url: radice + p, quieta: true });
    });
    for (const e of ["jack-invio-finito", "jack-seguita"]) window.addEventListener(e, () => { perTe = 0; });

    // ---- la scheda vuota: le pagine della sessione e i programmi accesi
    let pagineCasa = [], disegnataCasa = "";
    function disegnaCasa() {
      const accesi = attivita.filter((a) => a.accesa && a.indirizzo);
      const voci = [...accesi.map((a) => [IC.play, a.indirizzo.replace(/^https?:\/\//, "").replace(/\/$/, ""), a.indirizzo]), ...pagineCasa.map((p) => [IC.file, p.nome, p.url])];
      const lista = casa.querySelector(".pb-voci"), adesso = JSON.stringify(voci);
      if (adesso === disegnataCasa) return; // l'elenco si rilegge ogni pochi secondi: rifarli uguali perderebbe il clic di quell'istante
      disegnataCasa = adesso;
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
    let terminali = [], qui = null, contaT = 0, sessioneT = null, entrato = 0, daRiagganciare = false, nasce = false;
    const riposti = new Map(); // le schede delle ultime sessioni lasciate: tornando si ritrovano com'erano
    // Prima del primo messaggio la chat non c'e' ancora: i programmi stanno sotto il nome della sessione, e ogni terminale si ricorda il suo.
    const dove = () => ({ progetto: sessione().id, chat: chat() || "sessione-" + sessione().id });
    // di: la scheda che lo chiede, con la sua sessione anche se intanto ne hai aperta un'altra. Una risposta interrotta a meta' e' come il filo che
    // cade: si legge tutta qui, cosi' chi l'ha chiesta riprova invece di fermarsi per sempre.
    const editor = async (azione, dati = {}, di = dove()) => {
      const r = await api("/api/code/editor", { json: { progetto: di.progetto, chat: di.chat, azione, ...dati } });
      if (!r.ok) return r;
      const d = await r.json();
      return { ok: true, status: r.status, json: () => d };
    };
    const perche = (r) => (r?.status ? erroreDa(r) : "Connessione assente: riprova.");
    const attendi = (ms) => new Promise((v) => setTimeout(v, ms));
    // Quel numero non e' piu' suo: «Vedi le scritte» di chi ce l'ha adesso apre un'altra scheda.
    const sparita = (t, frase) => { scriviT(t, "errore", frase); Object.assign(t, { n: 0, aggancio: 0 }); };
    // Come un comando lascia la sua scheda: l'ambiente attivato, e la cartella se si e' spostato.
    const segna = (t, d) => { if (d.scheda === t.scheda) Object.assign(t, { ambiente: d.ambiente }, d.qui && { cartella: d.qui }); };
    const inFila = el("div", "pt-fila"); // in fondo alle scritte: le righe che aspettano il loro turno

    // tu: l'hai aperto con un clic, e il cursore ci va. Se no resta dov'e': stai magari scrivendo a Jack, e il resto della frase diventerebbe un comando.
    function nuovoTerminale(tu, dietro) {
      const t = { id: ++contaT, nome: "Terminale" + (terminali.length ? " " + contaT : ""), righe: [], cartella: "", pila: [], n: 0, da: 0, storia: [], pos: 0, fila: [], passi: [], dette: [], nonLette: 0,
        scheda: Date.now().toString(36) + contaT, ambiente: null }; // le variabili preparate qui («activate», «set PORT=4000») le tiene il PC, sotto questo nome; null = nessuna
      terminali.push(t);
      if (dietro) disegnaT(); else scegliT(t, tu);
      return t;
    }
    const nodoRiga = ([tipo, testo]) => { const r = el("div", "ec-out" + (tipo ? " " + tipo : "")); r.append(testo); return r; };
    function scegliT(t, tu) {
      qui = t;
      uscita.replaceChildren(...t.righe.map(nodoRiga), inFila);
      uscita.scrollTop = uscita.scrollHeight;
      disegnaFila();
      disegnaT();
      if (tu && visto === "terminale") campoT.focus({ preventScroll: true });
    }
    function disegnaT() {
      schedeT.replaceChildren(...terminali.map((t) => {
        const b = el("button", "pt-scheda" + (t === qui ? " selezionata" : "") + (t.n ? " accesa" : ""), `<span data-no-traduci>${esc(t.nome)}</span><i aria-label="Chiudi">${IC.x}</i>`);
        b.type = "button";
        b.addEventListener("click", (e) => {
          if (!e.target.closest("i")) { scegliT(t, true); return; }
          if (t.n && t.n !== t.aggancio) ferma(t.n, t); // uno di Jack aperto solo per guardarlo resta acceso
          Object.assign(t, { giro: null, chiusa: true, fila: [], passi: [] });
          terminali = terminali.filter((x) => x !== t);
          if (qui === t) { if (terminali.length) scegliT(terminali.at(-1), true); else nuovoTerminale(true); } else disegnaT();
        });
        return b;
      }), Object.assign(el("button", "icona-azione", IC.piu), { type: "button", title: "Nuovo terminale", onclick: () => nuovoTerminale(true) }));
      segnoT.textContent = qui?.n ? "›" : (qui?.ambiente ? `(${qui.ambiente}) ` : "") + (qui?.cartella.split(/[\\/]/).filter(Boolean).at(-1) || "") + " ›";
      stop.hidden = !qui?.n;
      stop.disabled = fermando.has(qui?.n);
      campoT.placeholder = qui?.n ? "Scrivi al programma" : "Comando";
    }
    const inFondo = () => uscita.scrollHeight - uscita.scrollTop - uscita.clientHeight < 40;
    function disegnaFila() {
      const giu = inFondo();
      inFila.replaceChildren(...(qui?.fila || []).filter((r) => !r.scritta).map((r) => el("div", "", esc(r.testo))));
      if (giu) uscita.scrollTop = uscita.scrollHeight;
    }
    // Una barra che avanza («12%», «13%»…) torna all'inizio della riga e la riscrive: si vede solo com'e' adesso.
    const riscritta = (s) => (s.includes("\r") ? s.split("\n").map((r) => r.slice(r.lastIndexOf("\r", r.length - 2) + 1)).join("\n") : s);
    // Quello che scrive un programma sta in pezzi da qualche migliaio di lettere, divisi a un a capo: allungare sempre lo stesso testo rallentava
    // la pagina a ogni riga. Le scritte piu' vecchie si lasciano andare.
    function scriviT(t, tipo, testo) {
      const qua = t === qui, giu = qua && inFondo();
      while (testo) {
        let u = t.righe.at(-1);
        if (tipo || !u || u[0] || (u[1].length > 8000 && (u[1].endsWith("\n") || u[1].length > 40000))) {
          const segue = !tipo && u && !u[0];
          t.righe.push(u = [tipo, ""]);
          if (qua) { inFila.before(nodoRiga(u)); if (!segue) inFila.previousElementSibling.classList.add("nuova"); }
          for (let n = t.righe.reduce((s, r) => s + r[1].length, 0); n > 200000 || t.righe.length > 400;) { n -= t.righe.shift()[1].length; if (qua) uscita.firstElementChild.remove(); }
        }
        const pezzo = tipo ? testo : testo.slice(0, testo.indexOf("\n", 8000) + 1 || testo.length), prima = u[1];
        testo = testo.slice(pezzo.length);
        u[1] = riscritta(prima + pezzo);
        if (qua) { const n = inFila.previousElementSibling.firstChild; if (u[1].length === prima.length + pezzo.length) n.appendData(pezzo); else n.data = u[1]; }
      }
      if (giu) uscita.scrollTop = uscita.scrollHeight;
    }
    const FRESCA = 600000; // dieci minuti: per tanto una riga scritta a un programma puo' essere il comando dopo (vedi gira)
    // Legge le scritte di un programma finche' va: una richiesta aperta alla volta, che torna appena c'e' qualcosa. Se non si guarda sta ferma; se pero'
    // da poco gli hai scritto una riga (puo' essere il comando dopo: vedi gira), o guardi un'altra sezione (puo' aver cambiato i file che hai davanti:
    // jackcode.js), per dieci minuti, con calma, controlla se ha finito.
    // Se cade il filo col PC il programma e' ancora acceso: si riprova da soli, sempre piu' di rado, e lo si dice solo se dura.
    async function segui(t) {
      const giro = t.giro = {}, da = Date.now(); // la scheda si chiude, o si mette via: questo giro finisce
      let attesa = 1000, detto = false, bene = false, letto = 0;
      while (t.giro === giro && t.n) {
        if (!visibileT(t) && !t.fila.length && !t.passi.length && !(Date.now() - Math.max(t.detta || 0, visto && !document.hidden ? da : 0) < FRESCA && Date.now() - letto > 3000)) { await attendi(600); continue; }
        const r = await editor("attivita_leggi", { numero: t.n, da: t.da, attesa: 8, coda: !!t.coda }, t).catch(() => null);
        if (t.giro !== giro) return;
        letto = Date.now();
        if (!r?.ok) {
          const frase = await perche(r);
          if ([401, 402, 404].includes(r?.status) || /non c'è più/.test(frase)) { sparita(t, frase); break; }
          if (attesa > 1000 && !detto) { detto = true; scriviT(t, "info", r?.status === 400 ? frase + " Riprovo da solo." : "Collegamento perso. Riprovo da solo."); }
          await attendi(attesa = Math.min(attesa * 2, 30000));
          continue;
        }
        const d = await r.json();
        // Jack sul PC e' ripartito e i numeri ricominciano da 1: questo adesso e' un altro programma.
        if (d.comando !== t.comando || d.a < t.da) { sparita(t, "Quell'attività non c'è più."); break; }
        segna(t, d);
        if (detto) scriviT(t, "info", "Ricollegato.");
        attesa = 1000;
        detto = false;
        if (d.da > t.da) scriviT(t, "info", "…");
        if (d.testo) { scriviT(t, "", d.testo); t.detto = d.testo.slice(-200); }
        t.da = d.a;
        t.coda = false;
        const segno = d.accesa && (d.indirizzo || d.secondi > 1); // resta acceso, o e' un sito e ha detto dove sta: lo sanno anche le Attivita' e il Browser
        if (segno && segno !== t.segno) { t.segno = segno; caricaAttivita(); }
        if (!d.accesa && !(d.resta ?? d.testo.length)) { // un Jack di prima non dice quanto resta: e' finito quando non arriva piu' niente
          t.n = 0;
          t.nonLette = (!d.fermata && d.non_lette) || 0;
          t.bene = bene = !d.codice && !d.fermata;
          if (d.fermata) scriviT(t, "info", "Fermato."); else if (d.codice) scriviT(t, "errore", `Finito con codice ${d.codice}.`);
          else if (t.win && /^\$\w+\s*=[^;]*$/.test(copri(t.comando))) scriviT(t, "info", "Vale solo per questa riga: scrivi qui accanto il comando che ti serve, con «;» in mezzo.");
          window.dispatchEvent(new Event("jack-attivita")); // lo sanno le Attivita', e anche File e Modifiche (jackcode.js): puo' aver cambiato dei file
        }
      }
      if (t.giro !== giro) return;
      if (!bene) t.passi = [];
      disegnaT();
      gira(t);
    }
    const visibileT = (t) => t === qui && visto === "terminale" && !pannello.hidden && !document.hidden;

    // Ogni comando e' un processo nuovo: la cartella se la ricorda la scheda. Si riconosce anche attaccata («cd..», «cd\»), scritta come in PowerShell e,
    // su Windows, «D:» da solo.
    const CD = /^(?:(?:cd|chdir)(?:\s*\/d\b)?(?=[\s.\\/"'])|(?:pushd|(?:Set|Push)-Location(?:\s+-(?:Literal)?Path)?)(?=\s))\s*("[^"]+"|'[^']+'|[^&|;<>"]+)$/i;
    const copri = (s) => s.replace(/"[^"]*"|'[^']*'/g, (x) => "_".repeat(x.length)); // quello che e' fra virgolette non conta
    // Non sono programmi: cambiano le variabili di quelli dopo, e il PC le tiene per la scheda. Un file qualunque («source env.sh») puo' dare anche altro:
    // da solo si', insieme ad altri comandi lo fa la shell.
    const AMBIENTE = /^(?:(?:(?:call|source|[.&])\s+)?(?:"[^"]*activate(?:\.bat|\.ps1)?"|(?:[^\s"]*[\\/])?activate(?:\.bat|\.ps1)?)(?:\s+\S+)?|(?:conda|mamba)\s+(?:de)?activate\b.*|deactivate|set\s+"?[^\s"=/]+=.*|\$env:\w+\s*=.*|(?:export|unset)\s+\w.*)$/i;
    const prepara = (p, solo) => (AMBIENTE.test(p) || (solo && /^(?:source|\.)\s+\S/.test(p))) && !(/^set\s/i.test(p) ? /[&|<>]/ : /[&|<>;]/).test(copri(p.replace(/^&\s*/, "")));
    const resta = (p) => CD.test(p) || /^[a-z]:$/i.test(p) || prepara(p);
    // «cd frontend && npm run dev» sono due comandi: la cartella, che resta nella scheda, e poi il resto da li'. Con altri segni in mezzo (||, ;, &,
    // una parentesi), o se poi torna indietro («popd»), decide la shell, tutta la riga insieme.
    function passi(riga) {
      const fuori = copri(riga), fatti = [];
      if (/\|\||[;()^`"]|&&\s*(?:pushd|popd|(?:Push|Pop)-Location)\b/i.test(fuori) || fuori.replace(/&&|>&/g, "").includes("&")) return [riga];
      let da = 0;
      for (const { index } of [...fuori.matchAll(/&&/g), { index: riga.length }]) {
        const p = riga.slice(da, index).trim();
        da = index + 2;
        if (!p) return [riga];
        if (fatti.length && !resta(p) && !resta(fatti.at(-1))) fatti.push(`${fatti.pop()} && ${p}`); else fatti.push(p);
      }
      return fatti;
    }
    // Il nome della sessione che nasce da un comando: le prime due parole semplici («npm create»). Nel resto puo' esserci una chiave, e il nome si vede.
    const nomeDi = (riga) => passi(riga).find((p) => !resta(p))?.match(/^(?:\w[\w.-]{0,19}(?:\s+|$)){1,2}/)?.[0].trim() || "Terminale";
    // La cartella in cui va un «cd», e come lo si scrive alla shell di quel PC.
    const verso = (p, t) => p.match(CD) || (t.win ? /^[a-z]:$/i.test(p) && [p, p + "\\"] : p === "cd" && [p, "~"]);
    const entra = (va, t) => (t.win ? `cd /d "${va[1].replace(/^["']|["']$/g, "").replace(/^(?:~|\$HOME)(?=[\\/]|$)/i, "%USERPROFILE%").replace(/\$env:(\w+)/gi, "%$1%")}"` : `cd ${/["'\\~$]/.test(va[1]) ? va[1] : `"${va[1]}"`}`);
    // Fa partire un comando. Vero: si puo' andare avanti con quello dopo (o ad aspettare che finisca). Il resto della riga lo prende il PC, che la porta
    // in fondo anche se intanto chiudi la finestra; un Jack di prima no, e un passo alla volta lo si fa da qui.
    async function parti(comando, t) {
      if (terminali.includes(t)) Object.assign(t, dove(), { win: /^[^/]*[:\\]/.test(sessione().luogo?.cartella || "") });
      if (/^(?:popd|Pop-Location)$/i.test(comando) && t.pila.length) { t.cartella = t.pila.pop(); disegnaT(); return true; }
      const va = verso(comando, t);
      const intera = va && (t.win ? /^["']?(?:[a-z]:|\\\\|[~$%])/i : /^["']?[/~$]/).test(va[1]); // non dipende da dove si e': si esce anche da una cartella che non c'e' piu'
      const prima = t.cartella && !intera ? `cd ${t.win ? "/d " : ""}"${t.cartella}" && ` : "";
      const cosa = va ? `${entra(va, t)} && ${t.win ? "cd" : "pwd"}` : comando, soloAmbiente = !va && prepara(comando, true);
      const passi = va ? [] : t.passi.map((p) => { const x = verso(p, t); return { comando: x ? entra(x, t) : p, prepara: !!x || prepara(p, true) }; });
      const r = await editor("attivita_avvia", { comando: prima + cosa, scheda: t.scheda, prepara: soloAmbiente, pronta: t.ambiente !== null, passi }, t).catch(() => null);
      if (!r?.ok) {
        const frase = await perche(r);
        if (/^La cartella .* non c'è più/.test(frase)) t.cartella = "";
        if (/ha perso quello che avevi attivato/.test(frase)) Object.assign(t, { ambiente: null, fila: [] }); // nemmeno le righe che aspettavano: «pip install» andrebbe nel Python sbagliato
        disegnaT();
        if (t === qui) disegnaFila();
        scriviT(t, "errore", frase);
        return false;
      }
      const d = await r.json();
      segna(t, d);
      if (!va && d.passi !== undefined) t.passi = [];
      if (soloAmbiente && d.ambiente === undefined) { // un Jack sul PC di prima: vale solo per la sua riga, e quello che c'era dopo si fa li' insieme
        if (t.passi.length) { t.passi = [[comando, ...t.passi].join(" && ")]; return true; }
        scriviT(t, "info", "Con il Jack che c'è su questo PC vale solo per questa riga: scrivi qui accanto il comando che ti serve, con «&&» in mezzo.");
      } else if (soloAmbiente) disegnaT();
      if (va) {
        let x = d;
        for (let i = 0; i < 10 && x.accesa; i++) {
          const l = await editor("attivita_leggi", { numero: d.n, attesa: 1 }, t).catch(() => null);
          if (!l?.ok) { scriviT(t, "errore", await perche(l)); return false; }
          x = await l.json();
        }
        if (x.codice === 0 && /^push/i.test(comando)) t.pila.push(t.cartella);
        if (x.codice === 0) t.cartella = String(x.testo).trim().split("\n").at(-1).trim(); else scriviT(t, "errore", String(x.testo || "").trim());
        disegnaT();
        return x.codice === 0;
      }
      if (!d.n) { // e' gia' finito: preparava le variabili, o sul PC c'e' un Jack di prima
        if (d.testo) scriviT(t, d.codice ? "errore" : "", d.testo.trimEnd() + "\n"); else if (d.codice) scriviT(t, "errore", `Finito con codice ${d.codice}.`);
        return !d.codice;
      }
      if (t.chiusa) { ferma(d.n, t); return false; }
      Object.assign(t, { n: d.n, comando: d.comando, da: 0, partito: Date.now(), finito: false, segno: "", dette: [], detta: 0, detto: "", aggancio: 0 });
      disegnaT();
      segui(t);
      return true;
    }
    // Quello che scrivi si fa in ordine, anche se scrivi in fretta. Un comando appena partito ha 2 secondi per finire: se finisce, la riga dopo e' un
    // altro comando, e parte dalla cartella giusta; se resta acceso, e' una risposta per lui. E se finisce senza averla letta («npm run dev» scritto
    // mentre «npm install» lavora) era un comando anche quella: quante sono lo dice il PC. Se pero' lui aveva chiesto qualcosa («Password:») era una
    // risposta, e un comando non lo diventa mai.
    const CHIEDE = /(?:[:?]|[([]y[^\n]{0,9}[)\]])[^\S\n]*$/i;
    const risponde = (t) => t.n && !t.finito && !fermando.has(t.n) && !(Date.now() - t.partito < 2000);
    async function gira(t) {
      if (t.gira) return;
      t.gira = true;
      try {
        while (t.n ? t.fila.length : t.nonLette || t.passi.length || t.fila.length) {
          if (t.n && !risponde(t)) { await attendi(40); continue; }
          if (!t.n && t.nonLette) {
            const righe = t.dette.slice(-t.nonLette);
            t.nonLette = 0;
            if (!righe.length || righe.some((r) => r.risposta)) continue; // nessuna: erano di prima che la pagina si ricaricasse
            // Il programma e' caduto, o sono righe di ore fa: chi le ha scritte non se lo aspetta piu'. Tornano nel campo, e decide lui.
            if (t.bene && Date.now() - righe[0].quando < FRESCA) t.fila.unshift(...righe);
            else if (t === qui && visto === "terminale" && !campoT.value) campoT.value = unisci(righe.map((r) => r.testo).join("\n"));
            continue;
          }
          if (!t.n && t.passi.length) { if (!(await parti(t.passi.shift(), t))) t.passi = []; continue; }
          const fila = t.fila, r = fila.shift(), comando = r.testo.trim();
          if (t === qui) disegnaFila();
          if (!t.n && !comando) continue;
          if (!t.progetto && !sessione()) { // la schermata iniziale: il primo comando fa nascere la sessione, e la scheda diventa sua
            nasce = true;
            const nata = await nasci(nomeDi(comando)).finally(() => { nasce = false; });
            campoT.focus({ preventScroll: true }); // la chat nuova l'ha messo nella casella di Jack: il comando dopo sarebbe un messaggio per lui
            if (!nata) { t.fila = []; disegnaFila(); if (!campoT.value) campoT.value = comando; return; }
          }
          if (!r.scritta) scriviT(t, "ingresso", t.n ? r.testo : "› " + comando);
          if (t.n) {
            const risposta = CHIEDE.test(t.detto);
            const x = await editor("attivita_scrivi", { numero: t.n, testo: r.testo }, t).catch(() => null), frase = x?.ok ? "" : await perche(x);
            if (/già finito/.test(frase)) { t.finito = true; if (!risposta) fila.unshift({ ...r, scritta: true }); } else if (frase) scriviT(t, "errore", frase);
            else { t.dette.push({ testo: r.testo, quando: t.detta = Date.now(), risposta }); t.detto = ""; }
            continue;
          }
          if (t.storia.at(-1) !== comando) t.storia.push(comando); // solo adesso si sa che era un comando: una risposta puo' essere una password
          t.pos = t.storia.length;
          if (/^(cls|clear)$/i.test(comando)) { t.righe = []; if (t === qui) scegliT(t); } else t.passi = passi(comando);
        }
      } finally { t.gira = false; }
    }
    function metti(testo, t) {
      t.fila.push({ testo });
      t.pos = t.storia.length;
      gira(t);
      if (t === qui) disegnaFila();
    }
    function lancia(comando, t = qui) {
      metti(comando, t && !t.n && !t.gira ? t : nuovoTerminale());
    }
    riga.addEventListener("submit", (e) => {
      e.preventDefault();
      const testo = campoT.value;
      campoT.value = "";
      metti(testo, qui);
    });
    // Piu' righe incollate: in un campo di una riga gli a capo sparivano, e «npm install» e «npm run dev» diventavano un comando solo, sbagliato. Si
    // uniscono con «&&» e si vedono cosi' prima di Invio: da solo non parte niente. A un programma che aspetta una risposta il testo arriva com'e'.
    const PS = /^(?:[A-Z][a-z]+-[A-Z][a-z]|\$\w+(?::\w+)?\s*=)/; // scritta per PowerShell, che non conosce «&&»
    function unisci(testo) {
      const righe = [];
      let meta = ""; // la riga di prima va avanti in questa, e questo ci va in mezzo: finisce con \, && e simili, o ha virgolette o parentesi ancora aperte
      for (const una of testo.split(/\r\n?|\n/)) {
        // copiate con l'inizio del terminale: «$ npm install», «(.venv) PS C:\sito> npm install»; ma «C:\x\python.exe prova.py > log.txt» e' un comando
        const r = una.trim().replace(/^(?:\([\w.-]+\)\s+)?(?:[$>%]\s+|(?:PS )?[A-Z]:\\(?![^>]*\s[12&*]?>)[^>]*>\s*)/, "");
        if (!r || (!meta && /^(?:#|::|rem\s)/i.test(r))) continue;
        let tutta = (meta ? righe.pop() + (/^[)\]}]/.test(r) ? " " : meta) : "") + r.replace(/\s[\\^`]$/, "");
        let fuori = copri(tutta.replace(/([a-zà-ÿ])'(?=[a-zà-ÿ])/gi, "$1_")); // l'apostrofo di «it's» non apre niente
        const nota = fuori.search(/\s#\s/); // «npm install # le librerie»: se no le righe dopo sarebbero tutte dentro il commento
        if (nota >= 0 && !/["']/.test(fuori.slice(0, nota))) [tutta, fuori] = [tutta, fuori].map((x) => x.slice(0, nota).trimEnd());
        righe.push(tutta);
        const aperte = /["']/.test(fuori), gruppo = fuori.split(/[{([]/).length > fuori.split(/[})\]]/).length;
        meta = aperte || /\s[\\^`]$/.test(r) || /[&|;,{([]$/.test(fuori) ? " " : !gruppo ? "" : PS.test(tutta) ? "; " : " ";
      }
      return righe.join(PS.test(righe[0]) ? "; " : " && ");
    }
    campoT.addEventListener("paste", (e) => {
      const testo = (e.clipboardData?.getData("text/plain") || "").trim();
      if (!/[\r\n]/.test(testo) || testo.length > 20000 || risponde(qui)) return; // un file intero, incollato per sbaglio: un comando cosi' lungo non parte comunque
      e.preventDefault();
      document.execCommand("insertText", false, unisci(testo));
    });
    campoT.addEventListener("keydown", (e) => {
      if (e.ctrlKey && e.key.toLowerCase() === "c" && campoT.selectionStart === campoT.selectionEnd && qui?.n) { e.preventDefault(); stop.click(); return; }
      if (e.key !== "ArrowUp" && e.key !== "ArrowDown") return;
      e.preventDefault();
      qui.pos = Math.max(0, Math.min(qui.storia.length, qui.pos + (e.key === "ArrowUp" ? -1 : 1)));
      campoT.value = qui.storia[qui.pos] || "";
    });
    stop.addEventListener("click", () => {
      if (!qui?.n) return;
      Object.assign(qui, { fila: [], passi: [], dette: [] }); // come Ctrl+C in un terminale: non parte piu' nemmeno quello che aspettava
      disegnaFila();
      ferma(qui.n, qui);
    });
    uscita.addEventListener("click", () => { if (!String(getSelection())) campoT.focus({ preventScroll: true }); });
    let ultime = true; // si vedono le ultime righe: allora si vedono anche tornando da un'altra sezione, dove intanto ne arrivano altre (vista)
    uscita.addEventListener("scroll", () => { if (uscita.clientHeight) ultime = uscita.scrollHeight - uscita.scrollTop - uscita.clientHeight < 40; }, { passive: true }); // nascosta misura zero

    // ------------------------------------------------------------------ Attivita' in background
    const vistaA = pannello.querySelector(".pa"), fermando = new Set();
    let attivita = [], timerA = 0, guasto = "", disegnata = "";
    const durata = (s) => (s < 60 ? `${s} s` : s < 3600 ? `${Math.floor(s / 60)} min` : `${Math.floor(s / 3600)} h`);
    // Fra quanto si richiede l'elenco: presto solo se quello che si guarda sta cambiando, mai se non si guarda.
    function fraQuanto() {
      const accese = attivita.filter((a) => a.accesa);
      if (!visto || document.hidden) return 0;
      const presto = visto === "attivita" ? accese.length : visto === "anteprima" && vero && casaAperta() && accese.some((a) => !a.indirizzo && a.secondi < 90); // un sito dice dove sta quando e' pronto
      return presto ? 3000 : visto === "attivita" || accese.length || daRiagganciare ? 20000 : 0;
    }
    async function caricaAttivita() {
      clearTimeout(timerA);
      if (!sessione()) { attivita = []; guasto = ""; disegnaA(); return; }
      const c = sessioneT, r = await editor("attivita_elenco").catch(() => null), frase = r?.ok ? "" : await perche(r);
      if (c !== sessioneT) return;
      guasto = frase;
      if (r?.ok) attivita = ((await r.json()).attivita || []).sort((a, b) => Number(b.accesa) - Number(a.accesa) || b.n - a.n);
      if (r?.ok && daRiagganciare) riaggancia();
      disegnaA();
      disegnaCasa();
      clearTimeout(timerA);
      if (fraQuanto()) timerA = setTimeout(ricontrolla, fraQuanto());
    }
    const ricontrolla = () => { if (fraQuanto()) caricaAttivita(); };
    document.addEventListener("visibilitychange", ricontrolla);
    window.addEventListener("jack-invio-finito", () => { if (attivita.some((a) => a.accesa)) caricaAttivita(); }); // Jack puo' averne fermato uno
    // Si vede subito che si sta fermando: col PC lontano la risposta arriva anche dopo 15 secondi. E se non riesce si dice perche'.
    async function ferma(n, di) {
      const sue = terminali.filter((t) => t.n === n); // intanto puoi passare a un'altra sessione, magari su un altro PC coi suoi numeri
      fermando.add(n);
      disegnaT();
      disegnaA();
      const r = await editor("attivita_ferma", { numero: n }, di).catch(() => null), frase = r?.ok ? "" : await perche(r);
      fermando.delete(n);
      if (r?.ok) sue.forEach((t) => { if (t.n === n) t.finito = true; }); // sta finendo: la riga scritta adesso e' gia' il comando dopo
      if (frase && !/non c'è più/.test(frase)) avviso(frase);
      disegnaT();
      disegnaA();
      setTimeout(caricaAttivita, 400);
    }
    function disegnaA() {
      const accese = attivita.filter((a) => a.accesa).length;
      pannello.dispatchEvent(new CustomEvent("conta-attivita", { detail: accese }));
      const adesso = JSON.stringify([guasto, [...fermando], attivita.map((a) => ({ ...a, secondi: durata(a.secondi) }))]);
      if (adesso === disegnata) return; // niente di nuovo: rifarlo lo stesso farebbe lampeggiare la vista e perdere il clic di quell'istante
      disegnata = adesso;
      if (guasto) { vistaA.innerHTML = `<div class="pp-vuoto"><div class="pp-vuoto-testo">${esc(guasto)}</div></div>`; return; } // non si sa che cosa e' acceso: ne' «Niente» ne' «In corso»
      if (!attivita.length) {
        vistaA.innerHTML = `<div class="pp-vuoto"><div class="pp-vuoto-icona">${IC.play}</div><div class="pp-vuoto-titolo">Niente in background</div>
          <div class="pp-vuoto-testo">I programmi che Jack lascia accesi mentre lavora compaiono qui.</div></div>`;
        return;
      }
      vistaA.replaceChildren(...attivita.map((a) => {
        const stato = a.accesa ? "accesa" : a.fermata ? "fermata" : a.codice ? "errore" : "finita";
        const b = el("div", `pa-voce ${stato}`, `<span class="pa-punto"></span><div class="pa-testi"><div class="pa-nome" data-no-traduci>${esc(a.comando)}</div>
          <div class="pa-sotto"><span>${a.accesa && fermando.has(a.n) ? "Si sta fermando" : { accesa: "In corso", fermata: "Fermato", errore: "Finito con un errore", finita: "Finito" }[stato]}</span> · <span data-no-traduci>${durata(a.secondi)}</span>${a.cartella ? ` · <span data-no-traduci title="${esc(a.cartella)}">${esc(a.cartella.split(/[\\/]/).filter(Boolean).at(-1))}</span>` : ""}</div>
          ${a.ultima ? `<div class="pa-ultima" data-no-traduci>${esc(a.ultima)}</div>` : ""}</div><div class="pa-azioni"></div>`);
        const azioni = b.querySelector(".pa-azioni"), metti = (icona, tip, fai) => {
          const x = el("button", "icona-azione", icona);
          x.type = "button";
          x.dataset.tip = tip;
          x.addEventListener("click", fai);
          azioni.appendChild(x);
        };
        if (a.accesa && a.indirizzo) metti(IC.browser, "Apri nel browser", () => apriIndirizzo(a.indirizzo));
        metti(IC.terminale, "Vedi le scritte", () => aggancia(a, true));
        if (a.accesa && !fermando.has(a.n)) metti(IC.x, "Ferma", () => ferma(a.n));
        return b;
      }));
    }
    // Entrando in una sessione, o ricaricando la pagina, i programmi che avevi acceso tu tornano nelle loro schede: un Terminale vuoto sembrava
    // dire che erano spenti. Una volta sola: una scheda appena chiusa non deve ricomparire.
    function riaggancia() {
      daRiagganciare = false;
      const nuova = qui && !qui.righe.length && !campoT.value ? qui : null; // se stai gia' scrivendo un comando la scheda davanti resta tua
      const persi = attivita.filter((a) => a.accesa && a.di === "utente" && a.secondi > (Date.now() - entrato) / 1000 && !terminali.some((t) => t.n === a.n));
      for (const a of persi.reverse()) {
        const [, cartella = a.cartella || "", comando = a.comando] = a.comando.match(/^cd(?: \/d)? "([^"]+)" && (.+)$/s) || []; // un Jack di prima lascia la cartella nel comando
        const t = Object.assign(nuova && !nuova.n ? nuova : nuovoTerminale(false, true), dove(), { n: a.n, comando: a.comando, cartella, coda: true, righe: [["ingresso", "› " + comando]] });
        if (a.scheda) Object.assign(t, { scheda: a.scheda, ambiente: a.ambiente });
        segui(t);
      }
      if (persi.length && (nuova || !qui)) scegliT(terminali.at(-1)); else disegnaT();
    }
    function aggancia(a, tu) {
      let t = terminali.find((x) => x.comando === a.comando && (x.n || x.aggancio) === a.n);
      if (!t || (a.accesa && !t.n)) {
        t ||= Object.assign(nuovoTerminale(), dove(), { nome: a.comando.slice(0, 28), aggancio: a.n, comando: a.comando, coda: true });
        t.n = a.n;
        segui(t);
      }
      scegliT(t);
      pannello.dispatchEvent(new CustomEvent("mostra-vista", { detail: { vista: "terminale", tu } }));
    }
    async function apriIndirizzo(url) {
      if (!(await prova())) { window.open(url, "_blank", "noopener"); return; }
      pannello.dispatchEvent(new CustomEvent("mostra-vista", { detail: { vista: "anteprima", tu: true } }));
      const gia = mie().find((s) => s.url.startsWith(url));
      if (gia) { davanti = gia.n; await chiedi({ fai: "scegli", n: gia.n }); disegna(); } else await nuovaScheda(url);
    }
    window.addEventListener("jack-attivita", () => caricaAttivita());

    // Ricaricando la pagina adesso (app-nuova.js) si perderebbero righe scritte qui che devono ancora partire?
    window.PannelloCode.aspetta = () => [terminali, ...[...riposti.values()].map((r) => r.terminali)].flat()
      .some((t) => t.fila.length || t.passi.length || (t.n && t.dette.length && Date.now() - t.detta < FRESCA));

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
      vista(v, aperto, tu) { // la vista davanti ("" = pannello chiuso). tu: vedi nuovoTerminale
        visto = aperto ? v : "";
        mostra(visto === "anteprima");
        if (visto === "terminale") { if (!terminali.length) nuovoTerminale(); disegnaT(); if (ultime) uscita.scrollTop = uscita.scrollHeight; if (tu) setTimeout(() => campoT.focus({ preventScroll: true }), 0); }
        if (visto && (fraQuanto() || terminali.some((t) => t.n))) caricaAttivita();
      },
      cambiata() { // un'altra sessione o un'altra chat
        cambiaChat();
        const adesso = (sessione()?.id || "") + "/" + (chat() || "");
        if (adesso === sessioneT) return;
        const prima = sessioneT, nata = nasce || prima === (sessione()?.id || "") + "/"; // la chat e' nata adesso: i terminali restano
        sessioneT = adesso;
        if (nata) { caricaAttivita(); return; }
        terminali.forEach((t) => { if (!t.gira && !t.passi.length) t.giro = null; }); // chi ha ancora da fare va avanti da solo
        const suoi = riposti.get(adesso);
        riposti.delete(adesso);
        if (/\/./.test(prima || "") && terminali.some((t) => t.righe.length || t.storia.length || t.n)) riposti.set(prima, { terminali, qui }); // vuota per «cls» ha sempre la sua cartella
        if (riposti.size > 8) riposti.delete(riposti.keys().next().value);
        terminali = suoi?.terminali || [];
        qui = null;
        uscita.replaceChildren(inFila);
        disegnaFila();
        attivita = [];
        fermando.clear();
        entrato = Date.now();
        daRiagganciare = !suoi;
        if (suoi) { scegliT(suoi.qui); terminali.forEach((t) => { if (t.n) segui(t); }); }
        else if (visto === "terminale") nuovoTerminale();
        caricaAttivita();
      },
      pagine(elenco) { pagineCasa = elenco; disegnaCasa(); },
      ricarica: () => chiedi({ fai: "ricarica", n: davanti }),
      rinfresca,
      sito,
      // Jack ti fa vedere una pagina: passa davanti se l'hai chiesta tu, o la prima volta. Poi la rimostra a ogni modifica: si rinfresca, e se intanto
      // guardi un sito resta davanti quello. Un'altra pagina prende il posto di quella che c'era, ma se ci sei andato tu (coi link, o con «Esegui»:
      // chiesta "tua") ci resti. Una appena nata la trovi lo stesso.
      async pagina(radice, p, chiesta, nata) {
        const sue = anteprime(), gia = sue.find((s) => diAnteprima(s.url)[3] === p), s = gia || sue.find((x) => x.n === davanti) || sue[0], tua = !!s && messe.get(s.n) !== diAnteprima(s.url)[3];
        if (!chiesta && (gia || (tua && !nata) || (perTe && perTe === davanti) || document.activeElement === campo)) { rinfresca(radice); return; }
        const n = s?.n || (await nuovaScheda(radice + p));
        messe.set(n, chiesta === "tua" ? "" : p);
        if (!s) return;
        if (chiesta || !sito()) {
          davanti = n;
          disegna();
          await chiedi({ fai: "scegli", n });
        }
        if (gia) rinfresca(radice); else await chiedi({ fai: "vai", n, url: radice + p, quieta: true });
      },
      // «Esegui» nell'editor: il percorso del file parte dalla cartella della sessione, quindi serve un terminale libero rimasto li' (meglio quello
      // davanti), o uno nuovo. Quello in cui sei andato altrove resta dov'e'.
      lancia(comando) {
        const libero = (t) => t && !t.n && !t.gira && !t.cartella && !t.aggancio, t = libero(qui) ? qui : terminali.find(libero);
        if (t) scegliT(t, true);
        lancia(comando, t || nuovoTerminale(true));
      },
      libero: () => !qui?.n,
    };
  }
  return { crea };
})();
