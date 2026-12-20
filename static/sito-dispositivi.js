// Sito, pagina Funzioni: telefono e computer veri, scelti in base a chi guarda.
// - Da iPhone, iPad o Mac: iPhone e Mac. Da Android, Windows o Linux: Android e Windows.
//   (Paint resta sempre su Windows: c'è solo lì.)
// - Memoria: «ricordamelo giovedì alle 9» → giorni dopo, a quell'ora, la notifica; oppure Jack che chiama.
// - Jack Code: la richiesta dal telefono, il lavoro sul computer, il permesso chiesto e dato dal telefono.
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
  // Scrive nella casella del telefono lettera per lettera, poi «invia» la bolla.
  function scrivi(casella, testo, ms, poi) {
    const t0 = performance.now(), passo = () => {
      const k = Math.min(1, (performance.now() - t0) / ms);
      casella.textContent = testo.slice(0, Math.ceil(testo.length * k)); casella.classList.add("scrive");
      if (k < 1) casella._t = setTimeout(passo, 30); else setTimeout(() => { casella.textContent = "Scrivi a Jack…"; casella.classList.remove("scrive"); poi?.(); }, 250);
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
    const schede = [...mem.querySelectorAll(".pd-schede button")];
    const nuvola = () => window.__nuvole?.get($(".ch-puntini"));
    const SCENE = [
      { chiedi: "Ricordami giovedì alle 9 di chiamare l'idraulico", risposta: "Fatto. Te lo ricordo io.", quando: "Giovedì · 9:00",
        giorno: "Lunedì 18:40", arrivo: ["Giovedì", "8:59", "9:00"], avviso: "Chiama l'idraulico per il preventivo." },
      { chiedi: "Domani alle 6:30 chiamami, ho il treno alle 7:15", risposta: "Va bene: domani alle 6:30 ti chiamo io.", quando: "Domani · 6:30 · chiamata",
        giorno: "Mercoledì 23:10", arrivo: ["Giovedì", "6:29", "6:30"], chiamata: true,
        detto: "Buongiorno! Sono le 6:30: il treno parte alle 7:15. Ti conviene uscire entro le 6:50." },
    ];
    let scena = 0;
    const r = regia(mem, () => {
      const s = SCENE[scena];
      schede.forEach((b, k) => b.setAttribute("aria-selected", String(k === scena)));
      chat.replaceChildren(el("span", "giorno-chat", s.giorno));
      blocco.classList.remove("c"); chiamata.classList.remove("c", "risposta"); $(".notifica").classList.remove("c");
      $(".ch-detto").textContent = ""; $(".ch-stato").textContent = "ti sta chiamando…"; nuvola()?.stato("riposo");
      $(".tb-data").textContent = ""; $(".tb-giorni").textContent = ""; $(".tb-ora").textContent = "";
      casella.textContent = "Scrivi a Jack…";
    }, [
      [400, (f) => { const s = SCENE[scena]; f ? chat.append(el("div", "b-tu", s.chiedi)) : scrivi(casella, s.chiedi, 1500, () => chat.append(el("div", "b-tu", s.chiedi))); }],
      [2700, () => { const s = SCENE[scena], j = el("div", "b-jack", s.risposta); j.append(el("br"), el("span", "quando", s.quando)); chat.append(j); }],
      // i giorni passano: schermata di blocco
      [4700, () => { const s = SCENE[scena]; blocco.classList.add("c"); $(".tb-ora").textContent = s.giorno.split(" ")[1]; $(".tb-data").textContent = s.giorno.split(" ")[0]; $(".tb-giorni").textContent = "Passano i giorni…"; }],
      [5700, () => { const s = SCENE[scena]; $(".tb-data").textContent = s.arrivo[0]; $(".tb-ora").textContent = s.arrivo[1]; $(".tb-giorni").textContent = ""; }],
      [6900, () => { $(".tb-ora").textContent = SCENE[scena].arrivo[2]; }],
      [7400, () => {
        const s = SCENE[scena];
        if (!s.chiamata) { $(".notifica p").textContent = s.avviso; $(".notifica").classList.add("c"); }
        else { chiamata.classList.add("c"); }
      }],
      [9300, () => { if (SCENE[scena].chiamata) tocca($(".tel-chiamata .dito"), $(".ch-si i"), chiamata); }],
      [9700, () => {
        const s = SCENE[scena]; if (!s.chiamata) return;
        chiamata.classList.add("risposta"); $(".ch-stato").textContent = "0:01"; nuvola()?.stato("parla");
        let i = 0; const parole = s.detto.split(" ");
        const avanti = () => { if (!r.attiva() || !chiamata.classList.contains("risposta")) return; $(".ch-detto").textContent = parole.slice(0, ++i).join(" "); if (i < parole.length) setTimeout(avanti, 210); };
        avanti();
      }],
      [13000, () => { if (SCENE[scena].chiamata) $(".ch-stato").textContent = "0:04"; }],
    ], () => { scena = (scena + 1) % SCENE.length; r.parti(); });
    schede.forEach((b, i) => b.addEventListener("click", () => { scena = i; r.parti(); }));
  }

  // ══ Jack Code ══
  const jc = document.getElementById("jc-demo");
  if (jc) {
    const $ = (s) => jc.querySelector(s);
    const chat = $(".jc-chat"), casella = $(".jc-scrive"), passi = $(".jc-passi"), tel = $(".tel");
    const RICHIESTA = "Fammi il preventivo del bagno di Mario Rossi col mio listino, e salvalo in Lavori";
    let telChiede = null;
    const passo = (t) => { passi.querySelectorAll("span:not(.ok)").forEach((x) => x.classList.add("ok")); passi.append(el("span", "", t)); };
    regia(jc, () => {
      jc.classList.remove("finito");
      chat.replaceChildren(); passi.replaceChildren();
      $(".jc-chiede").classList.remove("c", "si"); $(".jc-attesa").textContent = "Aspetta la risposta dal telefono…";
      $(".jc-pdf").classList.remove("c"); $(".jc-nuovo").classList.remove("c");
      jc.querySelectorAll(".jc-file span").forEach((x) => x.classList.remove("letto"));
      casella.textContent = "Scrivi a Jack…";
    }, [
      [300, (f) => { f ? chat.append(el("div", "b-tu", RICHIESTA)) : scrivi(casella, RICHIESTA, 1700, () => chat.append(el("div", "b-tu", RICHIESTA))); }],
      [2400, () => { const j = el("div", "b-jack"); j.append(el("span", "stato-j", "Ci lavoro sul tuo computer")); chat.append(j); passo("Apro Listino-2026.xlsx"); jc.querySelector('[data-f="listino"]').classList.add("letto"); }],
      [3700, () => passo("Trovo i prezzi: piastrelle, sanitari, posa")],
      [5000, () => passo("Calcolo: 1.808,40 € con IVA")],
      [6300, () => {
        passi.querySelectorAll("span").forEach((x) => x.classList.add("ok"));
        $(".jc-chiede").classList.add("c");
        telChiede = el("div", "jc-tel-chiede"); telChiede.append(el("p", "", "Posso creare Preventivo-Rossi.pdf in Lavori?"));
        const t = el("div", "tasti"); t.append(el("span", "", "No"), el("span", "si", "Consenti")); telChiede.append(t);
        chat.append(telChiede);
      }],
      [7900, () => { const si = telChiede?.querySelector(".si"); if (si) tocca($(".dito"), si, tel); }],
      [8300, () => { telChiede?.classList.add("fatto"); $(".jc-chiede").classList.add("si"); $(".jc-attesa").textContent = "Consentito dal telefono ✓"; }],
      [9000, () => passo("Scrivo il PDF")],
      [10400, () => {
        passi.querySelectorAll("span").forEach((x) => x.classList.add("ok"));
        $(".jc-pdf").classList.add("c"); $(".jc-nuovo").classList.add("c"); jc.classList.add("finito");
        const j = el("div", "b-jack", "Fatto. 1.808,40 € con IVA, salvato in Lavori."); const c = el("span", "chip-j"); c.append(el("span", "pdf", "PDF"), document.createTextNode("Preventivo-Rossi.pdf"));
        j.append(el("br"), c); chat.append(j);
      }],
    ]);
  }
})();
