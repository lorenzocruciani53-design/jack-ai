// Il film della pagina iniziale del sito: tre lavori di Jack, con il telefono a sinistra e il PC a destra.
(() => {
  const $ = (id) => document.getElementById(id);
  const film = $("film"), pc = $("pc"), scala = $("scala"), tel = $("tel"), conv = $("conv"), vista = $("vista");

  // ── Le tre scene. Nell'anteprima, g(n) fa comparire il pezzo al passo n (da 0 a 7). ──
  const SCENE = [
    {
      nome: "Il preventivo, in macchina", sfondo: "s-macchina", luogo: "Tu · in macchina", ora: "08:42", voce: true,
      sessione: "Preventivo Mario Rossi", altre: ["Sito della pizzeria", "Lettera al commercialista"],
      chiedi: "Fai il preventivo per Mario Rossi: rifacimento bagno, 12 metri di piastrelle. Poi mandaglielo.",
      ok: "Ci penso io, lo preparo sul PC1.",
      passi: ["Cerco <code>Mario Rossi</code> nei contatti", "Leggo <code>Listino 2026.xlsx</code>", "Scrivo <code>Preventivo_47_Rossi.pdf</code>", "Lo mando a <code>m.rossi@esempio.it</code>"],
      risposta: "Preventivo pronto e spedito a Mario Rossi: <b>1.808,40 €</b> con IVA al 10%.",
      fatto: `<b>Fatto.</b> Ho mandato il preventivo a Mario Rossi: 1.808,40 € con IVA.<div class="allegato"><span class="ic">PDF</span><span>Preventivo_47_Rossi.pdf<small>142 KB</small></span></div>`,
      poi: `Se non risponde entro venerdì, te lo ricordo io?<br><span class="chip si">Sì, grazie</span><span class="chip">No</span>`,
      tempo: 134, frase: "Il preventivo è partito. Tu intanto guidavi.", apri: "Apri il preventivo",
      anteprima: (g) => `<div class="doc">
        <h5 ${g(0)}>Preventivo n. 47</h5><div class="sotto" ${g(0)}>Rifacimento bagno · Spett.le Mario Rossi</div>
        <div class="riga" ${g(1)}><span>Rimozione del vecchio rivestimento</span><span>380,00 €</span></div>
        <div class="riga" ${g(2)}><span>Piastrelle gres 60×60 · 12 m² × 32,00 €</span><span>384,00 €</span></div>
        <div class="riga" ${g(3)}><span>Posa piastrelle · 12 m² × 45,00 €</span><span>540,00 €</span></div>
        <div class="riga" ${g(4)}><span>Smontaggio e rimontaggio sanitari</span><span>220,00 €</span></div>
        <div class="riga" ${g(5)}><span>Smaltimento macerie</span><span>120,00 €</span></div>
        <div class="riga" ${g(6)}><span>Imponibile · IVA 10%</span><span>1.644,00 € · 164,40 €</span></div>
        <div class="tot" ${g(7)}>Totale 1.808,40 €</div></div>`,
      nota: "Esempio dimostrativo: cliente, indirizzo e prezzi sono inventati. Con il tuo listino e i tuoi clienti, Jack prepara il tuo.",
    },
    {
      nome: "Gli appunti, a lezione", sfondo: "s-aula", luogo: "Tu · a lezione", ora: "11:15",
      sessione: "Appunti di storia", altre: ["Preventivo Mario Rossi", "Lettera al commercialista"],
      allegato: `<div class="allegato"><span class="ic audio">♪</span><span>Lezione_storia.m4a<small>48 minuti</small></span></div>`,
      chiedi: "Fammi gli appunti di questa lezione e preparami per l'esame.",
      ok: "Ascolto la lezione e preparo gli appunti sul PC1.",
      passi: ["Trascrivo 48 minuti di lezione", "Trovo i concetti che contano", "Scrivo <code>Appunti_Storia.pdf</code>", "Preparo 10 domande per l'esame"],
      risposta: "Appunti pronti: <b>4 pagine</b> e <b>10 domande</b> come quelle dell'esame.",
      fatto: `<b>Fatto.</b> 4 pagine di appunti e 10 domande.<div class="allegato"><span class="ic">PDF</span><span>Appunti_Storia.pdf<small>4 pagine</small></span></div>`,
      poi: `Stasera ti interrogo io?<br><span class="chip si">Sì, alle 21</span><span class="chip">Domani</span>`,
      tempo: 221, frase: "48 minuti di lezione, già da studiare. Tu eri ancora in aula.", apri: "Apri gli appunti",
      anteprima: (g) => `<div class="doc">
        <h5 ${g(0)}>La crisi del 1929</h5><div class="sotto" ${g(0)}>Appunti della lezione · 4 pagine</div>
        <h6 ${g(1)}>Le cause</h6><ul ${g(2)}><li>Speculazione in Borsa e credito facile</li><li>Sovrapproduzione industriale e agricola</li></ul>
        <h6 ${g(3)}>Il crollo</h6><ul ${g(4)}><li>24 ottobre 1929, il «giovedì nero» di Wall Street</li><li>Fallimenti di banche e aziende</li></ul>
        <h6 ${g(5)}>Le risposte</h6><ul ${g(6)}><li>Il New Deal di Roosevelt</li></ul>
        <div class="dom" ${g(7)}><b>Domanda 1 di 10</b><br>Perché il crollo della Borsa si trasformò in una crisi mondiale?</div></div>`,
      nota: "Esempio dimostrativo. Jack prepara gli appunti dalle tue lezioni, dai tuoi libri e dalle tue foto alla lavagna.",
    },
    {
      nome: "Il sito, in pizzeria", sfondo: "s-negozio", luogo: "Tu · in pizzeria", ora: "17:30",
      sessione: "Sito della pizzeria", altre: ["Appunti di storia", "Preventivo Mario Rossi"],
      chiedi: "Fammi il sito della pizzeria: menù, orari e un pulsante per prenotare.",
      ok: "Lo costruisco sul PC1 e ti mando l'anteprima.",
      passi: ["Scrivo <code>index.html</code>", "Scrivo <code>stile.css</code>", "Aggiungo menù, orari e prenotazioni", "Avvio l'anteprima"],
      risposta: "Il sito è pronto: lo vedi qui accanto, in <b>Anteprima</b>.",
      fatto: `<b>Fatto.</b> Il sito è pronto, guardalo:<div class="allegato"><span class="ic web">www</span><span>Da Gino · Pizzeria<small>Anteprima del sito</small></span></div>`,
      poi: `Vuoi cambiare qualcosa?<br><span class="chip">Colori più caldi</span><span class="chip si">Va benissimo</span>`,
      tempo: 245, frase: "Il sito della pizzeria c'è. Tu intanto stendevi le pizze.", apri: "Apri il sito",
      anteprima: (g) => `<div class="sito-mini">
        <header ${g(0)}>Da Gino<small>Menù · Orari · Prenota</small></header>
        <div class="grande" ${g(1)}><div>Pizza nel forno a legna<small>Dal 1987, sotto casa tua</small></div></div>
        <div class="menu" ${g(3)}><div><span>Margherita</span><span>6,00 €</span></div><div><span>Diavola</span><span>7,50 €</span></div><div><span>Quattro formaggi</span><span>8,00 €</span></div></div>
        <div class="orari" ${g(5)}>Aperti tutti i giorni, 18:30 – 23:30 · chiuso il martedì</div>
        <span class="prenota" ${g(7)}>Prenota un tavolo</span></div>`,
      nota: "Esempio dimostrativo: la pizzeria è inventata. Con le tue foto, il tuo menù e i tuoi orari, Jack costruisce il tuo.",
    },
  ];

  // ── Il PC è disegnato a misura fissa e scalato sul riquadro ──
  const adatta = () => {
    const w = pc.clientWidth, h = pc.clientHeight, W = scala.offsetWidth, s = Math.min(w / W, h / 560);
    scala.style.transform = `translate(${(w - W * s) / 2}px, ${(h - 560 * s) / 2}px) scale(${s})`;
  };
  new ResizeObserver(adatta).observe(pc);

  // Pulsanti delle scene, con una barretta che avanza
  const scelte = SCENE.map((sc, i) => {
    const b = document.createElement("button"); b.innerHTML = `${sc.nome}<i></i>`;
    b.onclick = () => { manuale = false; carica(i, true); };
    $("scelte").appendChild(b); return b;
  });

  // ── Regia: un solo orologio (requestAnimationFrame) che si ferma quando il film non si vede ──
  let visibile = false;
  let scena = 0, eventi = [], fatti = 0, t = 0, ultimo = 0, gira = false, manuale = false, raf = 0, scritture = [];
  const DURATA = 20500, PC_DA = 4200, PC_A = 16500, INIZIO = 11500;

  const nuovo = (dove, classe, html) => {
    const d = document.createElement("div"); d.className = classe; d.innerHTML = html; dove.appendChild(d);
    requestAnimationFrame(() => requestAnimationFrame(() => d.classList.add("su"))); return d;
  };
  const scrivi = (el, testo, ms) => scritture.push({ el, testo, da: t, ms });

  function carica(i, parti) {
    scena = i; const sc = SCENE[i];
    cancelAnimationFrame(raf); gira = false; t = 0; fatti = 0; scritture = [];
    scelte.forEach((b, j) => { b.setAttribute("aria-pressed", j === i); b.querySelector("i").style.width = "0"; });
    document.querySelectorAll(".vita .sfondo").forEach((s) => s.classList.toggle("su", s.classList.contains(sc.sfondo)));
    $("luogo").textContent = sc.luogo; $("ora").textContent = sc.ora;
    tel.innerHTML = ""; conv.innerHTML = ""; $("casella-tel").classList.remove("ascolta");
    pc.classList.remove("lavora", "finito"); $("pc-stato").textContent = "Il tuo PC · a casa"; $("cronometro").textContent = "0:00";
    // Finché non arriva la richiesta, sul PC c'è ancora il lavoro di prima, finito: il riquadro non è mai vuoto.
    const prima = SCENE[(i + SCENE.length - 1) % SCENE.length];
    $("titolo-sess").textContent = prima.sessione;
    $("sessioni").innerHTML = sc.altre.map((n, k) => `<div class="sess${k ? "" : " attiva"}">${n}</div>`).join("");
    conv.innerHTML = `<div class="tu su">${prima.chiedi}</div><div class="jack su">${prima.risposta}</div>`;
    vista.innerHTML = prima.anteprima(() => "");

    // Il copione della scena
    const ev = [], a = (ms, fare) => ev.push([ms, fare]);
    let fineDomanda, attesa, elenco;
    if (sc.voce) {
      a(150, () => $("casella-tel").classList.add("ascolta"));
      a(300, () => scrivi(nuovo(tel, "m tu", ""), sc.chiedi, 2300));
      fineDomanda = 2800; a(fineDomanda, () => $("casella-tel").classList.remove("ascolta"));
    } else {
      if (sc.allegato) a(150, () => nuovo(tel, "m tu", sc.allegato));
      a(450, () => scrivi(nuovo(tel, "m tu", ""), sc.chiedi, 2000));
      fineDomanda = 2700;
    }
    a(fineDomanda + 600, () => { nuovo(tel, "m jack", sc.ok); attesa = nuovo(tel, "m jack", `<span class="pensa"><span class="punto"></span>Lavoro sul PC1…</span>`); });
    a(PC_DA, () => {
      conv.innerHTML = ""; $("sessioni").querySelector(".attiva")?.classList.remove("attiva");
      pc.classList.add("lavora"); $("pc-stato").textContent = "Jack · sul tuo PC1";
      $("titolo-sess").textContent = sc.sessione;
      $("sessioni").insertAdjacentHTML("afterbegin", `<div class="sess attiva">${sc.sessione}</div>`);
      nuovo(conv, "tu", sc.chiedi); nuovo(conv, "da", "dal telefono");
      elenco = nuovo(conv, "jack", `<span class="pensa"><span class="punto"></span>Sto lavorando…</span><ul></ul>`).querySelector("ul");
      vista.innerHTML = sc.anteprima((n) => `data-t="${n}"`);
    });
    const passo = (PC_A - PC_DA - 1500) / sc.passi.length;
    sc.passi.forEach((p, k) => a(PC_DA + 700 + k * passo, () => {
      elenco.querySelector(".ora")?.classList.remove("ora");
      const li = document.createElement("li"); li.className = "ora"; li.innerHTML = p; elenco.appendChild(li);
      requestAnimationFrame(() => requestAnimationFrame(() => li.classList.add("su")));
    }));
    for (let n = 0; n <= 7; n++) a(PC_DA + 250 + n * ((PC_A - PC_DA - 1800) / 7), () => vista.querySelectorAll(`[data-t="${n}"]`).forEach((e) => e.classList.add("su")));
    a(PC_A, () => {
      elenco.querySelector(".ora")?.classList.remove("ora");
      const p = elenco.parentElement.querySelector(".pensa"); p.textContent = "Fatto"; p.style.color = "var(--ok)";
      nuovo(conv, "jack", sc.risposta);
    });
    a(PC_A + 700, () => { pc.classList.remove("lavora"); $("pc-stato").textContent = "Il tuo PC · a casa"; attesa?.remove(); nuovo(tel, "m jack", sc.fatto); });
    a(PC_A + 2400, () => nuovo(tel, "m jack", sc.poi));
    a(DURATA - 1200, () => {
      pc.classList.add("finito");
      $("fine-tempo").textContent = durata(sc.tempo); $("fine-frase").textContent = sc.frase; $("apri").textContent = sc.apri;
      $("prossima").textContent = i < SCENE.length - 1 ? "Prossimo lavoro" : "Ricomincia";
    });
    a(DURATA + 5000, () => carica((scena + 1) % SCENE.length, true));
    eventi = ev.sort((x, y) => x[0] - y[0]);
    if (parti && visibile && !manuale) suona();
  }

  const durata = (s) => (s >= 60 ? `${Math.floor(s / 60)} min ${s % 60} s` : `${s} s`);
  const orologio = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

  function battito(ora) {
    if (!gira) return;
    t += Math.min(100, ora - ultimo); ultimo = ora;
    disegna();
    if (gira) raf = requestAnimationFrame(battito);
  }
  // Porta la scena al tempo t: i pezzi già comparsi, il testo scritto fin qui, il cronometro.
  function disegna() {
    const quale = eventi;
    while (fatti < eventi.length && eventi[fatti][0] <= t) { eventi[fatti++][1](); if (eventi !== quale) return; }
    scritture = scritture.filter((s) => {
      const k = Math.min(1, (t - s.da) / s.ms); s.el.textContent = s.testo.slice(0, Math.ceil(k * s.testo.length)); return k < 1;
    });
    const sc = SCENE[scena], k = Math.min(1, Math.max(0, (t - PC_DA) / (PC_A - PC_DA)));
    $("cronometro").textContent = orologio(Math.round(k * sc.tempo));
    scelte[scena].querySelector("i").style.width = Math.min(100, (t / DURATA) * 100) + "%";
  }
  function suona() { if (gira) return; gira = true; ultimo = performance.now(); film.classList.remove("fermo"); $("pausa").textContent = "Metti in pausa"; raf = requestAnimationFrame(battito); }
  function pausa() { cancelAnimationFrame(raf); if (!gira) return; gira = false; film.classList.add("fermo"); $("pausa").textContent = "Riprendi"; }

  // Chi arriva trova Jack già a metà del preventivo, non uno schermo vuoto.
  carica(0); for (; t < INIZIO; t += 100) disegna();

  // Parte quando il film si vede, si ferma quando esce dallo schermo: niente lavoro inutile in sottofondo.
  new IntersectionObserver(([e]) => {
    visibile = e.isIntersecting && e.intersectionRatio > 0.3;
    if (visibile && !manuale) suona();
    else if (!visibile) pausa();
  }, { threshold: [0, 0.3] }).observe(film);
  document.addEventListener("visibilitychange", () => { if (document.hidden) pausa(); else if (visibile && !manuale) suona(); });
  $("pausa").onclick = () => { if (gira) { manuale = true; pausa(); } else { manuale = false; suona(); } };
  $("prossima").onclick = () => { manuale = false; carica((scena + 1) % SCENE.length, true); };

  // Il lavoro finito, da aprire
  const vela = $("vela");
  $("apri").onclick = () => {
    const sc = SCENE[scena];
    $("foglio").innerHTML = sc.anteprima(() => "") + `<p class="nota">${sc.nota}</p>`;
    manuale = true; pausa(); vela.classList.add("aperta"); $("chiudi").focus();
  };
  const chiudi = () => { vela.classList.remove("aperta"); $("apri").focus(); };
  $("chiudi").onclick = chiudi;
  vela.onclick = (e) => { if (e.target === vela) chiudi(); };
  addEventListener("keydown", (e) => { if (e.key === "Escape" && vela.classList.contains("aperta")) chiudi(); });

})();
