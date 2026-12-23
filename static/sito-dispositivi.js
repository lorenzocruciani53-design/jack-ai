// Sito, pagina Funzioni: telefono e computer veri, scelti in base a chi guarda.
// - Da iPhone, iPad o Mac: iPhone e Mac. Da Android, Windows o Linux: Android e Windows.
//   (Paint resta sempre su Windows: c'è solo lì.)
// - Memoria: «ricordamelo giovedì alle 9» → giorni dopo, a quell'ora, la notifica; oppure Jack che chiama.
// - Jack Code: la richiesta dal telefono, il lavoro sul computer, il permesso chiesto e dato dal telefono.
// - Siti, app e giochi: tre bozze vere, se ne sceglie una e l'orbita di Jack le gira intorno finché è pronta.
// Le scene girano solo quando si vedono; con «riduci movimento» mostrano la fine, ferme.
(() => {
  const ua = navigator.userAgent;
  const apple = /iPhone|iPad|iPod|Macintosh|Mac OS X/.test(ua) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
  document.querySelectorAll(".tel").forEach((t) => { t.classList.toggle("tel-iphone", apple); t.classList.toggle("tel-android", !apple); });
  document.querySelectorAll(".pc-demo").forEach((p) => {
    const mac = apple && p.dataset.forza !== "win";
    p.classList.toggle("pc-mac", mac); p.classList.toggle("pc-win", !mac);
  });
  // L'ora nella barra del telefono: Android la scrive senza «AM», iPhone pure; qui sempre all'italiana.
  const FERMO = matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ── Regia: una scena è una lista di [quando (ms), cosa fare]; finita, ricomincia. Si ferma fuori vista. ──
  function regia(box, prepara, passi, fine) {
    let timer = [], vista = false, giro = 0;
    const pulisci = () => { timer.forEach(clearTimeout); timer = []; };
    const parti = () => {
      pulisci(); const mio = ++giro;
      prepara();
      if (FERMO) { passi.forEach(([, f]) => f(true)); return; }
      for (const [t, f] of passi) timer.push(setTimeout(() => mio === giro && f(false), t));
      timer.push(setTimeout(() => mio === giro && (fine ? fine() : parti()), passi[passi.length - 1][0] + 3800));
    };
    new IntersectionObserver(([e]) => {
      if (e.isIntersecting && !vista) { vista = true; parti(); }
      else if (!e.isIntersecting && vista) { vista = false; giro++; pulisci(); }
    }, { threshold: 0.3 }).observe(box);
    return { parti, pulisci, attiva: () => vista };
  }
  const el = (tag, cls, testo) => { const e = document.createElement(tag); if (cls) e.className = cls; if (testo != null) e.textContent = testo; return e; };
  // Una frase che compare un pezzo alla volta si traduce prima, intera: a metà la pagina non la riconosce, e in russo si
  // leggeva «Fammi il preventivo del bagno из Ma». L'elemento ha data-no-traduci: il testo che riceve è già tradotto.
  const T = window.traduciTesto || String;
  const vuota = (casella) => { casella.textContent = T("Scrivi a Jack…"); casella.classList.remove("scrive"); };
  // Scrive nella casella del telefono lettera per lettera, poi «invia» la bolla.
  function scrivi(casella, testo, ms, poi) {
    const t0 = performance.now(), frase = T(testo), passo = () => {
      const k = Math.min(1, (performance.now() - t0) / ms);
      casella.textContent = frase.slice(0, Math.ceil(frase.length * k)); casella.classList.add("scrive");
      if (k < 1) casella._t = setTimeout(passo, 30); else setTimeout(() => { vuota(casella); poi?.(); }, 250);
    };
    clearTimeout(casella._t); passo();
  }
  function tocca(dito, bersaglio, contenitore) {
    const a = bersaglio.getBoundingClientRect(), b = contenitore.getBoundingClientRect();
    dito.style.left = `${a.left - b.left + a.width / 2}px`; dito.style.top = `${a.top - b.top + a.height / 2}px`;
    dito.classList.add("tocca"); setTimeout(() => dito.classList.remove("tocca"), 450);
  }

  // ══ Memoria ══
  const mem = document.getElementById("mem-demo");
  if (mem) {
    const $ = (s) => mem.querySelector(s);
    const chat = $(".mem-chat"), casella = $(".mem-scrive"), blocco = $(".tel-blocco"), chiamata = $(".tel-chiamata");
    for (const e of [casella, $(".ch-detto")]) e.setAttribute("data-no-traduci", "");
    const schede = [...mem.querySelectorAll(".pd-schede button")];
    const nuvola = () => window.__nuvole?.get($(".ch-puntini"));
    const SCENE = [
      { chiedi: "Ricordami giovedì alle 9 di chiamare l'idraulico", risposta: "Fatto. Te lo ricordo io.", quando: "Giovedì · 9:00",
        giorno: "Lunedì 18:40", arrivo: ["Giovedì", "8:59", "9:00"], avviso: "Chiama l'idraulico per il preventivo." },
      { chiedi: "Domani alle 6:30 chiamami, ho il treno alle 7:15", risposta: "Va bene: domani alle 6:30 ti chiamo io.", quando: "Domani · 6:30 · chiamata",
        giorno: "Mercoledì 23:10", arrivo: ["Giovedì", "6:29", "6:30"], chiamata: true, avviso: "📞 Jack ti chiama: il treno parte alle 7:15.",
        detto: "Buongiorno! Sono le 6:30: il treno parte alle 7:15. Ti conviene uscire entro le 6:50." },
    ];
    let scena = 0, orologio = 0;
    const r = regia(mem, () => {
      const s = SCENE[scena];
      schede.forEach((b, k) => b.setAttribute("aria-selected", String(k === scena)));
      chat.replaceChildren(el("span", "giorno-chat", s.giorno));
      blocco.classList.remove("c"); chiamata.classList.remove("c", "risposta"); $(".notifica").classList.remove("c");
      $(".ch-detto").textContent = ""; $(".ch-stato").textContent = "ti sta chiamando…"; nuvola()?.stato("riposo");
      chiamata.classList.remove("chiusa"); $(".ch-scorri").classList.remove("va"); clearInterval(orologio);
      $(".tb-data").textContent = ""; $(".tb-giorni").textContent = ""; $(".tb-ora").textContent = "";
      vuota(casella);
    }, [
      [400, (f) => { const s = SCENE[scena]; f ? chat.append(el("div", "b-tu", s.chiedi)) : scrivi(casella, s.chiedi, 1500, () => chat.append(el("div", "b-tu", s.chiedi))); }],
      [2700, () => { const s = SCENE[scena], j = el("div", "b-jack", s.risposta); j.append(el("br"), el("span", "quando", s.quando)); chat.append(j); }],
      // i giorni passano: schermata di blocco
      [4700, () => { const s = SCENE[scena]; blocco.classList.add("c"); $(".tb-ora").textContent = s.giorno.split(" ")[1]; $(".tb-data").textContent = s.giorno.split(" ")[0]; $(".tb-giorni").textContent = "Passano i giorni…"; }],
      [5700, () => { const s = SCENE[scena]; $(".tb-data").textContent = s.arrivo[0]; $(".tb-ora").textContent = s.arrivo[1]; $(".tb-giorni").textContent = ""; }],
      [6900, () => { $(".tb-ora").textContent = SCENE[scena].arrivo[2]; }],
      // arriva la notifica (anche quella della chiamata, come sul telefono vero)
      [7400, () => { $(".notifica p").textContent = SCENE[scena].avviso; $(".notifica").classList.add("c"); }],
      // la chiamata: si tocca la notifica e si apre la schermata di Jack che chiama
      [8300, () => { if (SCENE[scena].chiamata) $(".notifica").classList.add("premuta"); }],
      [8700, () => {
        if (!SCENE[scena].chiamata) return;
        blocco.classList.remove("c"); $(".notifica").classList.remove("c", "premuta"); chiamata.classList.add("c");
      }],
      // la notifica si tocca: si apre Jack sul promemoria, e lo si segna come fatto
      [9500, () => { if (!SCENE[scena].chiamata) $(".notifica").classList.add("premuta"); }],
      [9900, () => {
        const s = SCENE[scena]; if (s.chiamata) return;
        blocco.classList.remove("c"); $(".notifica").classList.remove("c", "premuta");
        chat.append(el("span", "giorno-chat", "Giovedì 9:00"));
        const j = el("div", "b-jack promemoria-j"); j.append(el("span", "quando", "Promemoria"), el("br"), document.createTextNode(s.avviso)); chat.append(j);
      }],
      [11600, (f) => { if (SCENE[scena].chiamata) return; const t = "Fatto, grazie!"; f ? chat.append(el("div", "b-tu", t)) : scrivi(casella, t, 700, () => chat.append(el("div", "b-tu", t))); }],
      [13300, () => { if (!SCENE[scena].chiamata) chat.append(el("div", "b-jack", "Perfetto, l'ho segnato come fatto.")); }],
      // si risponde: su iPhone col cursore «scorri per rispondere», su Android col tasto verde
      [9800, () => {
        if (!SCENE[scena].chiamata) return;
        const scorri = $(".ch-scorri");
        if (getComputedStyle(scorri).display !== "none") {
          scorri.style.setProperty("--lungo", `${scorri.clientWidth - 54}px`); scorri.classList.add("va");
          tocca($(".tel-chiamata .dito"), scorri.querySelector("b"), chiamata);
        } else tocca($(".tel-chiamata .dito"), $(".ch-si i"), chiamata);
      }],
      [10500, () => {
        const s = SCENE[scena]; if (!s.chiamata) return;
        chiamata.classList.add("risposta"); nuvola()?.stato("parla");
        let sec = 0; $(".ch-stato").textContent = "0:00";
        orologio = setInterval(() => { sec++; $(".ch-stato").textContent = `0:${String(sec).padStart(2, "0")}`; }, 1000);
        let i = 0; const parole = T(s.detto).split(" ");
        const avanti = () => {
          if (!r.attiva() || !chiamata.classList.contains("risposta")) return;
          $(".ch-detto").textContent = parole.slice(0, ++i).join(" ");
          if (i < parole.length) setTimeout(avanti, /[.,:!?]$/.test(parole[i - 1]) ? 380 : 200);
        };
        avanti();
      }],
      [16700, () => { if (!SCENE[scena].chiamata) return; nuvola()?.stato("riposo"); }],
      [17500, () => { if (!SCENE[scena].chiamata) return; clearInterval(orologio); chiamata.classList.add("chiusa"); $(".ch-stato").textContent = "Chiamata terminata"; }],
    ], () => { scena = (scena + 1) % SCENE.length; r.parti(); });
    schede.forEach((b, i) => b.addEventListener("click", () => { scena = i; r.parti(); }));
  }

  // ══ Jack Code: la stessa finestra dell'app (sessioni, chat, Anteprima), scalata dentro lo schermo ══
  const jc = document.getElementById("jc-demo");
  if (jc) {
    const $ = (s) => jc.querySelector(s);
    const chat = $(".jc-chat"), casella = $(".jc-scrive"), tel = $(".tel"), conv = $(".jc-conv");
    casella.setAttribute("data-no-traduci", "");
    const vano = $(".jc-vano"), scala = $(".jc-scala");
    // misura fissa, rimpicciolita: così l'interfaccia è identica a quella vera a ogni larghezza
    const adatta = () => {
      const w = vano.clientWidth; if (!w) return;
      const stretto = w < 470; jc.classList.toggle("jc-stretto", stretto);
      const base = stretto ? 400 : 860, k = w / base;
      scala.style.transform = `scale(${k})`; scala.style.height = `${vano.clientHeight / k}px`;
    };
    new ResizeObserver(adatta).observe(vano); adatta();
    const SVG = (d) => `<svg class="i" viewBox="0 0 24 24">${d}</svg>`;
    const MATITA = SVG('<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>');
    const CARTELLA = SVG('<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>');
    const SPUNTA = SVG('<polyline points="20 6 9 17 4 12"/>');
    const RICHIESTA = "Fammi il preventivo del bagno di Mario Rossi col mio listino, e salvalo in Lavori";
    // la scheda del permesso, uguale a quella di Jack Code
    const consenso = () => {
      const c = el("div", "code-consenso");
      c.innerHTML = `<div class="cs-testa"><span class="cs-icona">${MATITA}</span><span>Jack vuole creare un file su <b>PC1</b></span></div>
        <pre class="cs-comando">Preventivo-Rossi.pdf</pre><div class="cs-dove">${CARTELLA}<span>Documenti › Lavori</span></div>
        <div class="cs-azioni"><span class="cs-si">Consenti</span><span>Sempre in questa chat</span><span>No</span></div>`;
      return c;
    };
    const decidi = (c) => { c.classList.add("deciso"); c.querySelector(".cs-azioni").innerHTML = `<span class="cs-esito">${SPUNTA}Consentito</span>`; };
    let lista = null, cardPc = null, cardTel = null;
    const voce = (t) => {
      lista.querySelectorAll("li.ora").forEach((x) => x.classList.remove("ora"));
      const li = el("li", "ora", t); lista.append(li); requestAnimationFrame(() => li.classList.add("su"));
    };
    const metti = (box, nodo) => { box.append(nodo); requestAnimationFrame(() => nodo.classList.add("su")); return nodo; };
    regia(jc, () => {
      jc.classList.remove("finito");
      chat.replaceChildren(); conv.replaceChildren(); lista = cardPc = cardTel = null;
      vuota(casella);
    }, [
      [300, (f) => { f ? chat.append(el("div", "b-tu", RICHIESTA)) : scrivi(casella, RICHIESTA, 1700, () => chat.append(el("div", "b-tu", RICHIESTA))); }],
      // la stessa sessione si apre sul PC: il messaggio arriva «dal telefono»
      [2300, () => {
        metti(conv, el("div", "tu", RICHIESTA)); metti(conv, el("div", "da", "dal telefono"));
        const j = el("div", "stato-j", "Ci lavoro su PC1"); const b = el("div", "b-jack"); b.append(j); chat.append(b);
        const d = metti(conv, el("div", "testo-j")); d.append(document.createTextNode("Apro il listino e preparo il preventivo."));
        lista = el("ul"); d.append(lista); voce("Leggo Listino-2026.xlsx");
      }],
      [3600, () => voce("Prendo i prezzi di piastrelle, sanitari e posa")],
      [4900, () => voce("Calcolo il totale: 1.808,40 € con IVA al 10%")],
      // il permesso: compare sul PC e sul telefono, uguale
      [6200, () => {
        lista.querySelectorAll("li.ora").forEach((x) => x.classList.remove("ora"));
        cardPc = metti(conv, el("div")); cardPc.append(consenso());
        cardTel = consenso(); chat.append(cardTel);
      }],
      [7800, () => { const si = cardTel?.querySelector(".cs-si"); if (si) { si.classList.add("premuto"); tocca($(".dito"), si, tel); } }],
      [8200, () => { if (cardTel) decidi(cardTel); if (cardPc) decidi(cardPc.firstChild); }],
      [8900, () => { const d = metti(conv, el("div", "testo-j")); lista = el("ul"); d.append(lista); voce("Scrivo Preventivo-Rossi.pdf in Lavori"); }],
      [10300, () => {
        lista.querySelectorAll("li.ora").forEach((x) => x.classList.remove("ora"));
        jc.classList.add("finito");
        metti(conv, el("div", "fatto-j", "Fatto: il preventivo è in Lavori. Totale 1.808,40 € con IVA al 10%."));
        const j = el("div", "b-jack", "Fatto. 1.808,40 € con IVA, salvato in Lavori."); const c = el("span", "chip-j"); c.append(el("span", "pdf", "PDF"), document.createTextNode("Preventivo-Rossi.pdf"));
        j.append(el("br"), c); chat.append(j);
      }],
    ]);
  }

  // ══ Siti, app e giochi: tre bozze, se ne sceglie una (da soli o col dito) e Jack la finisce ══
  const st = document.getElementById("siti-demo");
  if (st) {
    const $ = (s) => st.querySelector(s), bozze = [...st.querySelectorAll(".st-bozza")], dice = $(".st-dice"), arrivo = $(".st-arrivo");
    let scelta = 0, timer = [], vista = false, toccata = false;
    const tra = (ms, f) => timer.push(setTimeout(f, ms));
    const ferma = () => { timer.forEach(clearTimeout); timer = []; };
    const scegli = (i) => {
      scelta = i;
      bozze.forEach((b, j) => { b.dataset.p = (j - i + bozze.length) % bozze.length; });
      $(".st-nome").textContent = bozze[i].dataset.nome;
    };
    const daCapo = () => {
      ferma(); arrivo.classList.remove("c"); st.classList.remove("st-gira", "st-cammina");
      st.style.setProperty("--quanto", 0); dice.textContent = "Tocca quella che ti piace.";
    };
    const pronto = () => { dice.textContent = "Il sito è pronto da mandare."; };
    function finisci() {
      st.classList.add("st-gira");
      if (FERMO) { st.style.setProperty("--quanto", 100); pronto(); arrivo.classList.add("c"); return; }
      dice.textContent = "Scrivo i testi";
      tra(250, () => { st.classList.add("st-cammina"); st.style.setProperty("--quanto", 100); });
      tra(1900, () => { dice.textContent = "Sistemo le sezioni"; });
      tra(3500, () => { dice.textContent = "Ricontrollo tutto"; });
      tra(5000, pronto);
      tra(6600, () => arrivo.classList.add("c"));
      tra(11500, () => { daCapo(); if (!toccata) tra(900, gira); });
    }
    // Da sola: fa vedere le altre due bozze, poi finisce quella che ha davanti. Al giro dopo tocca a un'altra.
    function gira() { tra(1500, () => scegli((scelta + 1) % 3)); tra(3300, () => scegli((scelta + 1) % 3)); tra(5400, finisci); }
    bozze.forEach((b, i) => b.addEventListener("click", () => { toccata = true; daCapo(); scegli(i); tra(FERMO ? 0 : 500, finisci); }));
    if (!FERMO) new IntersectionObserver(([e]) => {
      if (e.isIntersecting === vista) return;
      vista = e.isIntersecting; toccata = false; daCapo();
      if (vista) gira();
    }, { threshold: 0.4 }).observe(st);
  }
})();
