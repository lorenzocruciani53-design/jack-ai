/* L'orbita accanto al nome, in fondo al menu: quanto hai usato, a colpo d'occhio. E' quella del simbolo di Jack: a zero il pianeta
   sta in alto a destra, poi gira mentre usi Jack e si lascia dietro la strada fatta (segna il limite a cui sei piu' vicino). Ha il
   colore che hai scelto (aspetto.js, --orbita); dal 75% e' arancione, dal 90% rossa.
   Toccandola si apre «Il tuo uso»: un'orbita per ogni limite che conta nel tuo piano e, sotto, la percentuale e quando riparte.
   Sempre in percentuale, mai «12 messaggi su 50»: i numeri stanno dove si sceglie il piano e nei Termini.
   Finito un limite, limite.js mette la scheda sopra la casella. Chi gestisce Jack non ha limiti: la sua orbita dice quante risposte
   gratis restano oggi a tutti.
   I conti sono quelli di Impostazioni › Piano (crediti.stato, piani.uso_media), che usa queste stesse righe: arrivano con l'account
   e si rileggono da soli (/api/uso) dopo ogni risposta, aprendo il riquadro, quando un limite riparte e tornando su Jack dopo un po'.
   Il riquadro usa lo stesso posto dei menu, #menu-contestuale: lo chiudono gli stessi gesti (fuori, Esc, trascinato giu'). */
window.JackUso = (() => {
  const bottone = document.getElementById("btn-uso");
  if (!bottone) return null;
  const VECCHIO = 5 * 60000; // tornando su Jack dopo cinque minuti si rilegge
  const NOMI = { gratis: "Gratis", plus: "Plus", pro: "Pro", max: "Max" };
  let dati = null; // { piano, crediti, media, gratis }
  let letto = 0;
  let timer = 0, ripartenza = 0;
  let inArrivo = null;
  let pannello = null;

  const crea = (tag, classe, testo) => {
    const n = document.createElement(tag);
    if (classe) n.className = classe;
    if (testo) n.textContent = testo;
    return n;
  };
  const lingua = () => window.LOCALE_APP || "it-IT";
  const quota = (usati, totale) => (totale > 0 ? Math.min(1, Math.max(0, usati / totale)) : 0);
  const cento = (q) => (q >= 1 ? 100 : Math.min(99, Math.round(q * 100))); // 100 solo quando e' finito davvero

  // ---- le orbite
  // Il pianeta e' un punto sulla stessa linea della strada fatta, quindi sta sempre in cima a lei: basta un numero, --uso (0-100).
  // La maschera toglie un po' di linea tutt'intorno, come nel simbolo di Jack.
  let quanti = 0;
  function orbita({ rx, ry, via, fatta, pianeta, aria }, fondo) {
    const id = `uso-aria-${++quanti}`, l = rx + 12, a = ry + 12;
    const linea = (classe, spessa, altro = "") => `<path class="${classe}" d="M${rx} 0A${rx} ${ry} 0 1 1 ${-rx} 0A${rx} ${ry} 0 1 1 ${rx} 0Z" pathLength="100" stroke-width="${spessa}"${altro}/>`;
    return `<g class="uso-orbita"><mask id="${id}" maskUnits="userSpaceOnUse" x="${-l}" y="${-a}" width="${2 * l}" height="${2 * a}"><rect x="${-l}" y="${-a}" width="100%" height="100%" fill="#fff"/>${linea("uso-aria", 2 * (pianeta + aria))}</mask>`
      + `<g mask="url(#${id})">${linea("uso-via", via, fondo ? ` style="stroke:url(#${fondo})"` : "")}${linea("uso-fatta", fatta)}</g>${linea("uso-pianeta", 2 * pianeta)}</g>`;
  }
  function disegno(classe, largo, alto, gira, orbite, nucleo) {
    const fondo = `uso-fondo-${++quanti}`, contenitore = crea("div");
    contenitore.innerHTML = `<svg class="${classe}" viewBox="${-largo / 2} ${-alto / 2} ${largo} ${alto}" aria-hidden="true">`
      + `<linearGradient id="${fondo}" x1="0" y1="0" x2="0" y2="1"><stop class="uso-dietro" offset="0"/><stop class="uso-davanti" offset="1"/></linearGradient>`
      + `<g transform="rotate(${-gira})">${orbite.map((o) => orbita(o, fondo)).join("")}</g><circle class="uso-nucleo" r="${nucleo}"/></svg>`;
    return contenitore.firstChild;
  }
  const TRE = [{ rx: 114, ry: 45, via: 1.6, fatta: 3, pianeta: 6.4, aria: 2.8 }, { rx: 78, ry: 30, via: 1.5, fatta: 2.7, pianeta: 5.4, aria: 2.5 }, { rx: 44, ry: 16.5, via: 1.4, fatta: 2.4, pianeta: 4.4, aria: 2.2 }];
  const DUE = [TRE[0], { ...TRE[1], rx: 62, ry: 23.5 }];
  const sistema = (quante) => disegno("uso-sistema", 268, 142, 17, (quante > 2 ? TRE : DUE).slice(0, quante), 8);
  const piccola = () => disegno("uso-piccola", 58, 38, 24, [{ rx: 25, ry: 12.4, via: 1.6, fatta: 2.7, pianeta: 4, aria: 1.9 }], 3.5);

  // A che punto e' un limite, e il suo colore (uso.css): vale per tutto quello che c'e' dentro a el.
  function segna(el, q) {
    const n = cento(q);
    el.classList.add("uso-limite");
    el.style.setProperty("--uso", n);
    el.dataset.uso = n >= 90 ? "rosso" : n >= 75 ? "arancio" : "";
    return n;
  }

  // ---- quando riparte: il momento («Riparte a mezzanotte») e tra quanto («tra 13 ore»)
  const { traGiorni, traQuanto, tornaAZero } = window.JackLimite;
  // I limiti del giorno finiscono con la mezzanotte italiana: chi sta altrove legge la sua ora.
  function mezzanotte(c) {
    const ts = Date.parse(c?.giorno_riparte), d = new Date(ts);
    return { ts, quando: Number.isNaN(ts) || d.getHours() + d.getMinutes() === 0 ? "Riparte a mezzanotte" : tornaAZero(ts), tra: traQuanto(ts) };
  }
  function lunedi(c) {
    const ts = Date.parse(c?.settimana_riparte);
    return { ts, quando: "Riparte lunedì", tra: traQuanto(ts) };
  }
  function ore(c) {
    const ts = c.batteria_piena_ts * 1000;
    return ts > Date.now() ? { ts, quando: tornaAZero(ts), tra: traQuanto(ts) } : { quando: `Dopo l'uso si ricarica da solo in ${c.ore_batteria} ore`, tra: "" };
  }
  function previsione(c) {
    if (!c.settimana_finisce_ts) return c.settimana_basta ? "A questo ritmo arrivi tranquillo a lunedì." : "";
    const quando = new Date(c.settimana_finisce_ts * 1000), tra = Math.max(0, traGiorni(quando));
    return `A questo ritmo finisce ${tra < 2 ? new Intl.RelativeTimeFormat(lingua(), { numeric: "auto" }).format(tra, "day") : quando.toLocaleDateString(lingua(), { weekday: "long" })}.`;
  }

  const inPiu = (c) => c.in_piu > 0 && `Ti resta il ${c.in_piu}% dell'uso in più che hai comprato.`; // «Continua subito» (limite.js)

  // ---- i limiti che contano nel tuo piano, dal piu' importante: { tipo, nome, quota, ts, quando, tra, nota, avviso }.
  // Con Gratis il giorno; da Plus in su la settimana e le ultime ore; per tutti le foto. La nota si legge in Impostazioni (nel
  // riquadro solo se avvisa di qualcosa).
  function limiti({ piano, crediti: c, media: m, gratis: g } = {}) {
    const voci = [], r = c?.regola;
    if (g) {
      const ts = g.riparte_ts * 1000;
      voci.push({ tipo: "tutti", nome: "Risposte gratis di tutti, oggi", quota: g.percento / 100, ts, quando: tornaAZero(ts), tra: traQuanto(ts), nota: g.restano > 0 && `Ne restano circa ${new Intl.NumberFormat(lingua()).format(g.restano)}`, avviso: true });
    }
    if (r && !c.senza_limiti) {
      if (c.conta_settimana) voci.push({ tipo: "settimana", nome: "Questa settimana", quota: quota(r.settimana - c.settimana_rimasti, r.settimana), ...lunedi(c), nota: inPiu(c) || previsione(c), avviso: !!c.settimana_finisce_ts || c.in_piu > 0 });
      if (c.conta_ore) voci.push({ tipo: "ore", nome: "Ultime ore", quota: quota(r.batteria - c.batteria_rimasti, r.batteria), ...ore(c) });
      if (r.giorno) voci.push({ tipo: "giorno", nome: "Oggi", quota: quota(r.giorno - c.giorno_rimasti, r.giorno), ...mezzanotte(c),
        nota: piano === "gratis" && c.soglia_riserve < r.giorno ? `Fino al ${cento(c.soglia_riserve / r.giorno)}% hai le risposte migliori, poi un po' più semplici.` : "" });
    }
    const f = m?.senza_limiti ? null : m?.foto?.[piano];
    if (f) voci.push({ tipo: "foto", nome: "Foto di oggi", quota: quota(m.foto_usate, f.al_giorno), ...mezzanotte(c) });
    return voci;
  }

  // La riga di un limite. A sinistra il pallino del suo pianeta (nel riquadro) o la sua orbita (in Impostazioni).
  function riga(v, segno) {
    const el = crea("div", "uso-voce");
    const n = segna(el, v.quota || 0);
    el.append(segno || crea("i"), crea("span", "", v.nome), crea("b", "", v.valore ?? new Intl.NumberFormat(lingua(), { style: "percent" }).format(n / 100)));
    if (v.quando) el.append(crea("small", "uso-quando", v.quando), crea("small", "uso-tra", v.tra));
    if (v.nota) el.append(crea("small", "uso-nota", v.nota));
    return el;
  }
  const scheda = (v) => riga(v, v.quota === undefined ? null : piccola()); // per Impostazioni › Piano; senza quota (i video che il piano non ha) niente orbita

  // Finite le foto si scrive lo stesso: il loro limite si legge nel riquadro, ma non muove l'orbita del menu.
  function disegna() {
    const voci = limiti(dati || {}).filter((v) => v.tipo !== "foto");
    const n = segna(bottone, Math.max(0, ...voci.map((v) => v.quota)));
    bottone.title = voci.length ? `${n}% usato` : "Il tuo uso";
    if (pannello?.id) riempi();
  }

  function riempi() {
    const [piano, corpo, credito] = pannello.querySelectorAll(".uso-piano, .uso-corpo, .uso-credito");
    credito.lastChild.textContent = window.JackCredito?.saldo() || "";
    credito.hidden = !credito.lastChild.textContent;
    const senza = !!dati?.crediti?.senza_limiti;
    piano.textContent = senza ? "Amministratore" : dati?.piano_dal_team ? "Jack Team" : NOMI[dati?.piano] ? `Piano ${NOMI[dati.piano]}` : "";
    const voci = limiti(dati || {});
    if (!voci.length) { // i conti arrivano: la forma dell'orbita, ferma
      corpo.replaceChildren(...(senza || !inArrivo ? [crea("p", "", senza ? "Hai tutto compreso" : "Non c'è rete: riprova tra poco.")] : [sistema(2)]));
      return;
    }
    let orbite = corpo.querySelectorAll(".uso-orbita");
    if (orbite.length !== voci.length || !corpo.querySelector(".uso-righe")) {
      corpo.replaceChildren(sistema(voci.length), crea("div", "uso-righe"));
      orbite = corpo.querySelectorAll(".uso-orbita");
      corpo.getBoundingClientRect(); // disegnate a zero: da qui i pianeti vanno al loro posto, una volta sola
    }
    orbite.forEach((o, i) => segna(o, voci[i].quota));
    corpo.lastChild.replaceChildren(...voci.map((v) => riga(v.avviso ? v : { ...v, nota: "" })));
  }

  function prendi(d) {
    if (!d?.crediti) return;
    dati = { piano: d.piano, piano_dal_team: d.piano_dal_team, crediti: d.crediti, media: d.media, gratis: d.gratis };
    window.JackLimite.aggiorna(d.crediti, d.piano); // finito un limite: la scheda sopra la casella
    window.JackFinestre?.limite(d.crediti, d.piano); // anche nelle chat affiancate
    window.JackCredito?.prendi(d.credito); // il credito in euro, a parte (credito.js)
    letto = Date.now();
    disegna();
    // Quando un limite riparte, l'orbita torna indietro da sola (non tutte nello stesso secondo: a mezzanotte ripartono tutti).
    clearTimeout(ripartenza);
    const prossima = Math.min(...limiti(dati).map((v) => v.ts).filter((ts) => ts > letto));
    if (prossima < Infinity) ripartenza = setTimeout(presto, prossima - letto + 2000 + 20000 * Math.random());
  }

  function rileggi() {
    clearTimeout(timer);
    inArrivo ||= fetch("/api/uso").then((r) => (r.ok ? r.json() : null)).catch(() => null).then((d) => {
      inArrivo = null;
      if (d) prendi(d);
      else if (pannello?.id) riempi();
    });
    return inArrivo;
  }

  // Tra un attimo: piu' risposte di fila (o piu' riquadri) fanno una lettura sola. A pagina nascosta si aspetta il ritorno.
  function presto(tra = 1200) {
    clearTimeout(timer);
    timer = setTimeout(() => { if (document.hidden) letto = 0; else rileggi(); }, tra);
  }

  function apri() {
    const era = document.querySelector("#menu-contestuale.uso-scheda");
    chiudiMenu();
    if (era) return;
    menuPiu.hidden = true;
    const foglio = isMobile();
    const m = pannello = crea("div", "menu-popup uso-scheda" + (foglio ? " foglio" : ""));
    m.id = "menu-contestuale";
    m.setAttribute("role", "dialog");
    m.setAttribute("aria-label", "Il tuo uso");
    m.tabIndex = -1;
    const testa = crea("div", "uso-testa");
    testa.append(crea("h3", "", "Il tuo uso"), crea("span", "uso-piano"));
    const porta = (classe, dove, ...dentro) => {
      const b = crea("button", classe);
      b.type = "button";
      b.append(...dentro);
      b.addEventListener("click", () => { chiudiMenu(); window.apriImpostazioni?.(dove); });
      return b;
    };
    m.append(testa, crea("div", "uso-corpo"), porta("uso-credito", "credito", crea("span", "", "Credito"), crea("b")), porta("uso-vai", "abbonamento", "Vedi il tuo piano"));
    m.addEventListener("keydown", (e) => { if (e.key === "Escape") bottone.focus(); });
    if (foglio) {
      m._velo = crea("div", "menu-velo");
      document.body.append(m._velo, m);
      trascinaPerChiudere(m, chiudiMenu);
    } else {
      // Sopra l'orbita, attaccato in basso: se i conti nuovi cambiano l'altezza cresce verso l'alto e non si sposta.
      const piede = bottone.parentElement.getBoundingClientRect();
      m.style.bottom = `${Math.round(innerHeight - piede.top + 6)}px`;
      document.body.append(m);
      m.style.left = `${Math.max(8, Math.min(piede.left + 8, innerWidth - m.offsetWidth - 8))}px`;
    }
    rileggi();
    riempi();
    bottone.setAttribute("aria-expanded", "true");
    new MutationObserver((_, veglia) => { // chiudiMenu toglie l'id: da qui il riquadro e' chiuso, qualunque gesto l'abbia fatto
      if (m.id) return;
      veglia.disconnect();
      if (pannello === m) { pannello = null; bottone.setAttribute("aria-expanded", "false"); }
    }).observe(m, { attributes: true, attributeFilter: ["id"] });
    m.focus({ preventScroll: true });
  }

  bottone.addEventListener("click", apri);
  bottone.addEventListener("mousedown", (e) => e.stopPropagation()); // fuori dal riquadro lo chiuderebbe, e il clic lo riaprirebbe
  addEventListener("jack-account", (e) => prendi(e.detail));
  addEventListener("jack-risposta", () => presto());
  document.addEventListener("visibilitychange", () => { if (!document.hidden && Date.now() - letto > VECCHIO) presto(300); });
  if (typeof statoAccount !== "undefined") prendi(statoAccount); // i dati erano gia' arrivati

  return { presto, apri, limiti, scheda, quota, mezzanotte, lunedi, segna, sistema, piccola };
})();
