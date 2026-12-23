/* Il cerchietto accanto al nome, in fondo al menu: quanto hai usato, a colpo d'occhio. Si riempie man mano (segna il limite a
   cui sei piu' vicino); toccandolo si apre «Il tuo uso», coi soli limiti che contano per il tuo piano, e da li' si va in
   Impostazioni › Piano. I conti sono quelli di Impostazioni (crediti.stato, piani.uso_media): arrivano con l'account e si
   rileggono da soli (/api/uso) dopo ogni risposta, aprendo il riquadro e tornando su Jack dopo un po'.
   Il riquadro usa lo stesso posto dei menu, #menu-contestuale: lo chiudono gli stessi gesti (fuori, Esc, trascinato giu'). */
window.JackUso = (() => {
  const bottone = document.getElementById("btn-uso");
  if (!bottone) return null;
  const VECCHIO = 5 * 60000; // tornando su Jack dopo cinque minuti si rilegge
  const NOMI = { gratis: "Gratis", plus: "Plus", pro: "Pro", max: "Max" };
  let dati = null; // { piano, crediti, media }
  let letto = 0;
  let timer = 0;
  let inArrivo = null;
  let pannello = null;

  const crea = (tag, classe, testo) => {
    const n = document.createElement(tag);
    if (classe) n.className = classe;
    if (testo) n.textContent = testo;
    return n;
  };
  const numero = (n) => Number(n || 0).toLocaleString(window.LOCALE_APP || "it-IT");
  const quota = (usati, totale) => (totale > 0 ? Math.min(1, Math.max(0, usati / totale)) : 0);

  // Le note con un'ora o un giorno. Ogni frase sta per conto suo, cosi' si traduce intera, e il nome del giorno lo scrive il
  // browser nella lingua dell'app. Le usa anche Impostazioni › Piano.
  const traGiorni = (d) => Math.round((new Date(d).setHours(0, 0, 0, 0) - new Date().setHours(0, 0, 0, 0)) / 86400000);
  function notaOre(c) {
    if (!c.batteria_piena_ts) return [`Dopo l'uso si ricarica da solo in ${c.ore_batteria} ore.`];
    const quando = new Date(c.batteria_piena_ts * 1000);
    const ora = quando.toLocaleTimeString(window.LOCALE_APP || "it-IT", { hour: "2-digit", minute: "2-digit" });
    return [traGiorni(quando) < 1 ? `Si ricarica da solo, un po' alla volta: torna a 0% alle ${ora}.`
      : `Si ricarica da solo, un po' alla volta: torna a 0% domani alle ${ora}.`];
  }
  function notaSettimana(c) {
    const note = ["Riparte lunedì."];
    if (c.settimana_basta) note.push("A questo ritmo arrivi tranquillo a lunedì.");
    if (c.settimana_finisce_ts) {
      const quando = new Date(c.settimana_finisce_ts * 1000), tra = Math.max(0, traGiorni(quando)), lingua = window.LOCALE_APP || "it-IT";
      const giorno = tra < 2 ? new Intl.RelativeTimeFormat(lingua, { numeric: "auto" }).format(tra, "day") : quando.toLocaleDateString(lingua, { weekday: "long" });
      note.push(`A questo ritmo finisce ${giorno}.`);
    }
    return note.map((frase, i) => (i ? " " : "") + frase);
  }

  // I limiti che possono fermare questa persona: poche ore e settimana da Plus in su, il giorno con Gratis.
  function limiti() {
    const c = dati?.crediti, r = c?.regola;
    if (!r || c.senza_limiti) return [];
    const voci = [];
    const ore = quota(r.batteria - c.batteria_rimasti, r.batteria);
    const settimana = quota(r.settimana - c.settimana_rimasti, r.settimana);
    const inCento = (q) => `${Math.round(q * 100)}% usato`;
    if (c.conta_ore) voci.push({ nome: "Uso di queste ore", quota: ore, valore: inCento(ore), nota: notaOre(c) });
    if (c.conta_settimana) voci.push({ nome: "Uso della settimana", quota: settimana, valore: inCento(settimana), nota: notaSettimana(c) });
    if (r.giorno) {
      const usati = Math.min(r.giorno, r.giorno - c.giorno_rimasti);
      voci.push({ nome: "Messaggi di oggi", quota: quota(usati, r.giorno), valore: `${numero(usati)} di ${numero(r.giorno)}`, nota: "Ripartono a mezzanotte." });
    }
    return voci;
  }

  // Le foto hanno un limite loro: si leggono nel riquadro, ma non riempiono il cerchietto (finite le foto si scrive lo stesso).
  function foto() {
    const m = dati?.media, f = m?.foto?.[dati.piano];
    if (!f || m.senza_limiti) return [];
    return [{ nome: "Foto di oggi", quota: quota(m.foto_usate, f.al_giorno), valore: `${numero(Math.min(m.foto_usate, f.al_giorno))} di ${numero(f.al_giorno)}`, nota: "Ripartono a mezzanotte." }];
  }

  function disegna() {
    const voci = limiti();
    const piu = Math.max(0, ...voci.map((v) => v.quota));
    bottone.style.setProperty("--uso", (piu * 100).toFixed(1));
    bottone.classList.toggle("quasi", piu >= 0.9);
    bottone.title = voci.length ? `${Math.round(piu * 100)}% usato` : "Il tuo uso";
    if (pannello?.id) riempi();
  }

  function riga(v) {
    const voce = crea("div", "piani-uso-voce");
    const testa = crea("div", "piani-uso-riga");
    testa.append(crea("span", "", v.nome), crea("b", "", v.valore));
    const barra = crea("div", "piani-avanzamento" + (v.quota >= 0.9 ? " quasi" : ""));
    barra.style.setProperty("--p", v.quota.toFixed(3));
    barra.append(crea("i"));
    voce.append(testa, barra);
    if (v.nota) voce.append(crea("small"));
    if (v.nota) voce.lastChild.append(...[v.nota].flat()); // una frase, un pezzo di testo: il traduttore le guarda una per una
    return voce;
  }

  function riempi() {
    const [piano, corpo] = pannello.querySelectorAll(".uso-piano, .uso-corpo");
    const senza = !!dati?.crediti?.senza_limiti;
    piano.textContent = senza ? "Amministratore" : NOMI[dati?.piano] ? `Piano ${NOMI[dati.piano]}` : "";
    if (senza) {
      corpo.replaceChildren(crea("strong", "", "Hai tutto compreso"), crea("p", "", "Ogni funzione di Jack, come nel piano Max, senza pagare."));
      return;
    }
    const voci = [...limiti(), ...foto()];
    voci.forEach((v, i) => { if (v.nota === voci[i + 1]?.nota) v.nota = ""; }); // «Ripartono a mezzanotte» si dice una volta sola
    corpo.replaceChildren(...voci.map(riga));
    if (!voci.length) corpo.append(crea("p", "", inArrivo ? "Un attimo…" : "Non c'è rete: riprova tra poco."));
  }

  function prendi(d) {
    if (!d?.crediti) return;
    dati = { piano: d.piano, crediti: d.crediti, media: d.media };
    letto = Date.now();
    disegna();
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
    const vai = crea("button", "uso-vai", "Vedi il tuo piano");
    vai.type = "button";
    vai.addEventListener("click", () => { chiudiMenu(); window.apriImpostazioni?.("abbonamento"); });
    m.append(testa, crea("div", "piani-uso uso-corpo"), vai);
    m.addEventListener("keydown", (e) => { if (e.key === "Escape") bottone.focus(); });
    rileggi();
    riempi();
    if (foglio) {
      m._velo = crea("div", "menu-velo");
      document.body.append(m._velo, m);
      trascinaPerChiudere(m, chiudiMenu);
    } else {
      // Sopra il cerchietto, attaccato in basso: se i conti nuovi cambiano l'altezza cresce verso l'alto e non si sposta.
      const piede = bottone.parentElement.getBoundingClientRect();
      m.style.bottom = `${Math.round(innerHeight - piede.top + 6)}px`;
      document.body.append(m);
      m.style.left = `${Math.max(8, Math.min(piede.left + 8, innerWidth - m.offsetWidth - 8))}px`;
    }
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

  return { presto, apri, notaOre, notaSettimana };
})();
