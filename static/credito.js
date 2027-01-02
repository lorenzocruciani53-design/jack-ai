/* Il credito di Jack, in euro (23/12/2026: la prova da toccare e' piaciuta a Lorenzo, «mi piace un sacco»). Tre posti:
   - Impostazioni › Credito: il saldo dentro l'orbita, le ricariche, i siti online, il listino, dove l'hai speso, le ricevute, il massimo;
   - il foglio «Aggiungi credito», che si apre anche dalla scheda di un lavoro (opera.js) col pacchetto che basta per finirlo;
   - la pastiglia col saldo, in alto nella chat.
   Prezzi, saldo e regole li dice il server (app/credito.py): qui si disegnano e basta. */
window.JackCredito = (() => {
  if (!window.JackOpera) return null;
  const { tr, fermo } = window.JackPezzi;
  const { crea, premi, piccolo, orbita, finestra, E, giorno, lingua } = window.JackOpera;
  let pacchi = [{ paga: 500, da: 500 }, { paga: 1000, da: 1125 }, { paga: 2500, da: 3000 }]; // finche' non li dice il server
  let conti = null;  // { saldo, mostra, prova }: arriva con l'account e dopo ogni risposta (uso.js)
  let stato = null;  // tutta la pagina, da /api/credito
  let pagina = null; // { el, cerchio, frase, corpo, numero } da quando si apre

  const pacco = (manca) => pacchi.find((p) => p.da >= manca) || pacchi.at(-1);
  async function chiama(url, corpo) {
    const r = await api(url, corpo && { json: corpo });
    const d = await r.json().catch(() => ({}));
    return r.ok ? d : { errore: d.error || "Qualcosa non ha funzionato, riprova.", manca: d.manca || 0 };
  }

  const negozio = !!window.dalNegozio?.(); // l'app del Play Store: niente prezzi e niente ricariche

  // ---- il saldo: la pastiglia e il numero nell'orbita scorrono insieme fino a quello nuovo
  const pastiglia = premi("", "credito-pastiglia", () => window.apriImpostazioni?.("credito"));
  pastiglia.title = "Credito";
  pastiglia.hidden = true;
  if (!document.body.classList.contains("app-code")) document.querySelector("header .header-azioni")?.prepend(pastiglia);
  let corsa = 0, scritto = null;
  function scrivi(n) { scritto = n; pastiglia.textContent = E(n); pagina?.numero?.(n); }
  function porta(a) {
    cancelAnimationFrame(corsa);
    const da = scritto, dal = performance.now();
    if (da === null || da === a || fermo() || document.hidden) return scrivi(a);
    const passo = (ora) => {
      const t = Math.min(1, (ora - dal) / 700);
      scrivi(t < 1 ? Math.round((da + (a - da) * (1 - (1 - t) ** 3)) / 5) * 5 : a);
      if (t < 1) corsa = requestAnimationFrame(passo);
    };
    corsa = requestAnimationFrame(passo);
  }
  function prendi(c) {
    if (!c) return;
    conti = { ...conti, ...c };
    if (c.pacchetti) pacchi = c.pacchetti;
    if (negozio && !(conti.saldo > 0)) conti.mostra = false; // li' si usa quello che si ha gia', non si ricarica
    pastiglia.hidden = !conti.mostra;
    porta(conti.saldo);
  }
  function nuovo(d) {
    stato = d;
    prendi({ saldo: d.saldo, prova: d.prova, mostra: d.prova || (!d.senza_limiti && (d.saldo > 0 || d.vende)), pacchetti: d.pacchetti });
    if (pagina?.el.isConnected) disegna();
  }
  // Dopo un'azione sulla scheda di un lavoro: i soldi possono essersi mossi.
  async function rileggi() {
    const tutta = pagina?.el.isConnected;
    if (!tutta && !conti?.mostra) return;
    const r = await chiama(tutta ? "/api/credito" : "/api/credito/breve");
    if (!r.errore) (tutta ? nuovo : prendi)(r);
  }

  // ---- la pagina
  const blocco = (titolo, ...dentro) => crea("section", "imp-gruppo", crea("h4", "imp-gruppo-titolo", tr(titolo)), dentro);
  const righe = (...r) => crea("div", "imp-scheda credito-righe", r);
  const riga = (nome, valore, nota, destra) => crea("div", "", crea("span", "", nome), valore instanceof Node ? valore : crea("b", "", valore), piccolo(nota), destra);
  function leva(accesa, nome, fai) {
    const b = premi("", "opera-leva", async () => { b.disabled = true; try { await fai(!accesa); } finally { b.disabled = false; } });
    b.setAttribute("role", "switch");
    b.setAttribute("aria-checked", String(!!accesa));
    b.setAttribute("aria-label", nome);
    return b;
  }
  function quando(t) { // «Oggi», «Ieri», «12 dicembre»
    const d = new Date(typeof t === "number" ? t * 1000 : t), tra = Math.round((new Date(d).setHours(0, 0, 0, 0) - new Date().setHours(0, 0, 0, 0)) / 86400000);
    if (tra > -2 && Intl.RelativeTimeFormat.supportedLocalesOf(lingua()).length) {
      const x = new Intl.RelativeTimeFormat(lingua(), { numeric: "auto" }).format(tra, "day");
      return x[0].toLocaleUpperCase(lingua()) + x.slice(1);
    }
    return d.toLocaleDateString(lingua(), { day: "numeric", month: "long", ...(d.getFullYear() !== new Date().getFullYear() && { year: "numeric" }) });
  }
  function tasto(p, fai) { return premi([crea("b", "", E(p.paga)), piccolo(p.da > p.paga && tr(`ricevi ${E(p.da)}`))].filter(Boolean), "credito-pacco", fai); }

  const LISTINO = [["domanda", "Domanda difficile", "Ci ragiona a fondo"], ["ricerca", "Ricerca approfondita", "Legge molte fonti e te le cita"],
    ["pagina", "Pagina web", "Un volantino, un invito, un menu"], ["sito", "Sito completo", "Home, menu o servizi, prenotazioni e contatti"],
    ["app", "App o gioco", "Con le regole che vuoi tu"], ["modifica", "Una modifica in più", "La prima è compresa"], ["vivo", "Sito vivo", "Il primo mese è compreso"]];
  const CONTA = { prenota: "Prenotazioni", iscriviti: "Iscrizioni", partecipa: "Risposte", scrivi: "Messaggi" };

  function sito(v) {
    const nome = crea("a", "", v.nome), n = (x) => new Intl.NumberFormat(lingua()).format(x);
    Object.assign(nome, { href: (v.base || "") + v.percorso, target: "_blank", rel: "noopener" });
    const conti = [CONTA[v.che] && `${tr(CONTA[v.che])}: ${n(v.quante)}`, `${tr("Visite")}: ${n(v.visite)}`].filter(Boolean).join(" · ");
    const costo = v.come === "gratis" ? tr("Per ora è gratis") : v.come === "piano" ? tr("Compreso nel tuo piano") : tr(`Compreso fino al ${giorno(v.fino)}, poi ${E(v.prezzo)} al mese`);
    return riga(v.acceso ? nome : v.nome, leva(v.acceso, tr(`Tieni vivo ${v.nome}`), (si) => accendi(v, si)),
      v.acceso ? `${conti}. ${costo}` : tr("Spento. Non paghi niente, e lo riaccendi quando vuoi."));
  }
  async function accendi(v, si) {
    const r = await chiama(`/api/opere/${v.id}/${si ? "accendi" : "spegni"}`, {});
    if (r.manca) return aggiungi({ manca: r.manca, poi: () => accendi(v, si) });
    if (r.errore) return avviso(r.errore, 6000);
    window.JackOpera.arriva({ id: v.id }); // la sua scheda nella chat, se si vede
    await rileggi();
  }

  function speso(d) {
    const totale = d.spesi.reduce((a, [, c]) => a + c, 0);
    return righe(d.spesi.map(([nome, c]) => { const i = crea("i"); i.style.width = `${(c / totale) * 100}%`; return riga(tr(nome), E(c), "", crea("div", "credito-barra", i)); }));
  }
  // Le ricevute vere arrivano da Stripe, dopo: intanto ci sono le ricariche che Jack si e' segnato.
  let pagati = null;
  function pagamenti(d) {
    const voci = pagati || d.acquisti.map((a) => ({ ...a, cosa: "credito" })), scheda = righe();
    if (!voci.length) return null;
    const totale = riga(tr("Pagato dall'inizio"), E(voci.reduce((a, v) => a + v.c, 0)));
    totale.lastChild.className = "tanto";
    scheda.append(totale, ...voci.map((v) => {
      const vai = v.ricevuta && crea("a", "credito-ricevuta", tr("Ricevuta"));
      if (vai) Object.assign(vai, { href: v.ricevuta, target: "_blank", rel: "noopener" });
      return riga(v.cosa === "credito" ? tr("Ricarica") : tr("Abbonamento"), E(v.c), v.reso ? `${quando(v.t)} · ${tr(`Rimborsato ${E(v.reso)}`)}` : quando(v.t), vai);
    }));
    return blocco("Pagamenti e ricevute", scheda);
  }

  // «Al massimo ogni mese»: − e + su pochi gradini; l'ultimo e' «Nessuno», se la ricarica da sola e' spenta.
  function massimo(d) {
    const gradini = [...d.massimi.filter(Boolean), ...(d.auto ? [] : [0])], n = crea("b");
    let i = Math.max(0, gradini.indexOf(d.massimo)), timer = 0;
    const passo = (di) => {
      i += di;
      dici();
      clearTimeout(timer);
      timer = setTimeout(async () => { const r = await chiama("/api/credito/massimo", { euro: gradini[i] }); if (r.errore) avviso(r.errore); else nuovo(r); }, 500);
    };
    const meno = premi("−", "", () => passo(-1)), piu = premi("+", "", () => passo(1));
    meno.setAttribute("aria-label", tr("Abbassa"));
    piu.setAttribute("aria-label", tr("Alza"));
    const dici = () => { n.textContent = gradini[i] ? E(gradini[i] * 100) : tr("Nessuno"); meno.disabled = !i; piu.disabled = i === gradini.length - 1; };
    dici();
    return crea("div", "credito-conta", meno, n, piu);
  }
  async function daSola(d, si) {
    if (d.prova) return avviso("È una prova: qui la ricarica da sola non parte.");
    if (!si) { const r = await chiama("/api/pagamenti/ricarica", { attiva: false }); return r.errore ? avviso(r.errore) : rileggi(); }
    foglio("Ricarica da sola", [crea("p", "", tr(`Quando il credito scende sotto ${E(d.auto_soglia)}, Jack ne aggiunge per ${E(d.auto_euro * 100)} con la tua carta. Al massimo ${E((d.massimo || 30) * 100)} al mese.`))],
      "Ho almeno 18 anni (o il permesso di un genitore). Voglio che ogni ricarica parta da sola, con la mia carta. So che, se recedo entro 14 giorni da una ricarica, mi rimborsate solo la parte che non ho ancora usato.",
      async () => { const r = await chiama("/api/pagamenti/ricarica", { attiva: true, consenso: true }); if (!r.errore && !r.url) rileggi(); return r; }, "Accendi");
  }

  function disegna() {
    const d = stato, { cerchio, frase, corpo } = pagina, cliente = !d.senza_limiti || d.prova, saldo = cliente && (d.vende || d.saldo > 0);
    pagina.numero = saldo ? (n) => cerchio.dice(E(n), tr("di credito")) : null;
    if (saldo) pagina.numero(scritto ?? d.saldo); else if (cliente) cerchio.dice(tr("Tutto gratis"), tr("per ora")); else cerchio.dice(tr("Compreso"), tr("non paghi niente"));
    cerchio.va(saldo ? d.usato : 0);
    cerchio.dataset.uso = !saldo ? "" : d.usato >= 90 ? "rosso" : d.usato >= 75 ? "arancio" : "";
    frase.textContent = saldo ? tr("Come la ricarica del telefono: sono euro, non scadono, e li usi quando vuoi.")
      : cliente ? tr("Siti, app e giochi per ora sono gratis. I prezzi qui sotto varranno quando apriranno le ricariche.") : tr("Con il tuo account ogni lavoro è compreso.");
    corpo.replaceChildren(...[
      d.da_parte > 0 && crea("p", "imp-nota credito-parte", tr(`${E(d.da_parte)} messi da parte per un lavoro in corso.`)),
      d.senza_limiti && crea("section", "imp-gruppo", righe(riga(tr("Vedi Jack come un cliente"), leva(d.prova, tr("Vedi Jack come un cliente"), prova), tr("Con soldi finti: vedi i prezzi, ricarichi e provi tutto senza pagare niente.")),
        d.prova && riga(tr("Fai finta che il limite sia finito"), leva(d.limite_finto, tr("Fai finta che il limite sia finito"), limiteFinto), tr("Per mezz'ora vedi la scheda che vede un cliente. Un lavoro lungo già partito va in pausa.")))),
      cliente && d.ricariche && !negozio && blocco("Aggiungi", crea("div", "credito-pacchi", d.pacchetti.map((p) => tasto(p, () => aggiungi({ scelto: p }))))),
      d.siti.length > 0 && blocco("Online adesso", righe(d.siti.map(sito))),
      !negozio && blocco("Listino", righe(LISTINO.map(([k, nome, nota]) => riga(tr(nome), k === "vivo" ? tr(`${E(d.listino[k])} al mese`) : E(d.listino[k]), tr(nota))),
        d.continua > 0 && riga(tr("Continua subito"), E(d.continua), tr("Altro uso, quando finisci il limite e non vuoi aspettare. Non scade."))),
        crea("p", "imp-nota", d.piano !== "gratis" && !d.prova ? tr("Con il tuo piano i lavori sono compresi finché hai uso della settimana, e un sito vivo è compreso sempre.")
          : tr("Domande normali e bozze sono gratis. Se un lavoro non ti piace non lo paghi: puoi dire di no tre volte al mese."))),
      d.spesi.length > 0 && blocco("Dove l'hai speso", speso(d)),
      d.lavori.length > 0 && blocco("Ultimi lavori", righe(d.lavori.slice(0, 5).map((l) => riga(l.nome, E(l.c), l.nota ? `${quando(l.t)} · ${tr(l.nota)}` : quando(l.t))))),
      cliente && pagamenti(d),
      cliente && d.ricariche && (!negozio || d.auto) && blocco("Per non spendere troppo", righe(!negozio && riga(tr("Al massimo ogni mese"), massimo(d), tr(`Questo mese hai ricaricato ${E(d.ricaricato)}`)),
        riga(tr("Ricarica da sola"), leva(d.auto, tr("Ricarica da sola"), (si) => daSola(d, si)), d.auto_errore && !d.auto ? `${tr("L'ultima ricarica non è riuscita.")} ${tr(d.auto_errore)}`
          : tr(`Sotto ${E(d.auto_soglia)} aggiunge ${E(d.auto_euro * 100)}, mai oltre il massimo`)))),
    ].filter(Boolean));
  }
  async function prova(si) {
    const r = await chiama("/api/credito/prova", { accesa: si });
    if (r.errore) return avviso(r.errore);
    pagati = null;
    nuovo(r);
    window.JackOpera.aggiorna(); // le schede nella chat: prezzi o tutto compreso
  }
  async function limiteFinto(si) {
    const r = await chiama("/api/credito/limite-finto", { acceso: si });
    if (r.errore) return avviso(r.errore);
    nuovo(r);
    window.JackUso?.presto(0); // la scheda sopra la casella
  }
  async function apri(el, viva) {
    pagina = { el: crea("div", "credito"), cerchio: orbita(), frase: crea("p"), corpo: crea("div", "credito-corpo") };
    pagina.el.append(crea("div", "credito-testa", pagina.cerchio, pagina.frase), pagina.corpo);
    el.append(pagina.el);
    if (stato) disegna();
    const r = await chiama("/api/credito");
    if (!viva()) return;
    if (r.errore) { if (!stato) pagina.frase.textContent = tr(r.errore); return; }
    nuovo(r);
    if (!r.ricevute) return;
    const p = await chiama("/api/pagamenti/pagati", {});
    if (viva() && p.pagati) { pagati = p.pagati; disegna(); }
  }

  // ---- i fogli dove si paga
  const CONSENSO = "Ho almeno 18 anni (o il permesso di un genitore). Voglio poterlo usare subito. So che se recedo entro 14 giorni mi rimborsate solo la parte che non ho ancora usato.";
  function foglio(titolo, dentro, consenso, invia, testo = "") {
    const d = finestra("opera-foglio", tr(titolo)), spunta = crea("input"), errore = crea("p", "imp-errore"), si = crea("button", "opera-b si", tr(testo)), leggi = crea("a", "", tr("Condizioni di vendita"));
    spunta.type = "checkbox";
    si.type = "submit";
    Object.assign(leggi, { href: "/vendita", target: "_blank", rel: "noopener" });
    const f = crea("form", "credito-modulo", dentro, consenso && crea("label", "imp-consenso", spunta, crea("span", "", tr(consenso), " ", leggi)), errore, si,
      piccolo(consenso ? tr("Paghi sulla pagina sicura di Stripe: Jack non vede mai la tua carta.") : tr("È una prova: non paghi davvero.")), premi(tr("Non ora"), "opera-b leggero", () => d.chiudi()));
    f.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (si.disabled) return;
      errore.textContent = consenso && !spunta.checked ? tr("Per andare avanti spunta la casella.") : "";
      if (errore.textContent) return;
      si.disabled = true;
      const r = await invia();
      if (r.url) return void (location.href = r.url); // la pagina di Stripe: al ritorno pensa impostazioni.js
      si.disabled = false;
      if (r.errore) errore.textContent = tr(r.errore); else d.chiudi();
    });
    d.append(f);
    return si;
  }
  // manca: quanti centesimi servono; poi: cosa fare appena il credito c'e' (pagando davvero lo fa il ritorno da Stripe, con lavoro e stile).
  // conv: la chat a cui tornare; prima: cosa salvare un attimo prima di lasciare la pagina (limite.js).
  function aggiungi({ manca = 0, lavoro = "", stile = "", poi, scelto, conv = "", prima } = {}) {
    if (negozio) return avviso("Nel credito non c'è abbastanza per finirlo.", 6000);
    let p = scelto || pacco(manca);
    const bottoni = pacchi.map((x) => { const b = tasto(x, () => { p = x; scegli(); }); b.setAttribute("role", "radio"); return b; }), gruppo = crea("div", "credito-pacchi", bottoni);
    gruppo.setAttribute("role", "radiogroup");
    gruppo.setAttribute("aria-label", tr("Aggiungi credito"));
    const si = foglio("Aggiungi credito", gruppo, conti?.prova ? "" : CONSENSO, async () => {
      const pacchetto = pacchi.indexOf(p);
      if (!conti?.prova) {
        const vai = await chiama("/api/pagamenti/crediti", { pacchetto, consenso: true, lavoro, stile, conv });
        if (vai.url) prima?.();
        return vai;
      }
      const r = await chiama("/api/credito/ricarica-finta", { pacchetto });
      if (!r.errore) { nuovo(r); poi?.(); }
      return r;
    });
    const scegli = () => { bottoni.forEach((b, i) => b.setAttribute("aria-checked", String(pacchi[i].paga === p.paga))); si.textContent = tr(`Paga ${E(p.paga)}`); };
    scegli();
  }
  // Tornati da Stripe col pagamento fatto: il lavoro che aspettava comincia da solo.
  async function tornato(lavoro, stile) {
    const c = await chiama("/api/credito/breve");
    if (!c.errore) prendi(c);
    if (/^(continua|scrivi|finisci-)/.test(lavoro)) return window.JackLimite.tornato(lavoro);
    avviso(lavoro ? "Fatto, il credito è arrivato: comincio subito." : "Fatto, il credito è arrivato.", 6000);
    if (lavoro) window.JackOpera.parti(lavoro, stile);
  }

  addEventListener("jack-account", (e) => prendi(e.detail?.credito));
  if (typeof statoAccount !== "undefined") prendi(statoAccount.credito); // i dati erano gia' arrivati
  return { pacco, aggiungi, apri, basta: (centesimi) => !negozio || (conti?.saldo || 0) >= centesimi, prendi, rileggi, tornato, saldo: () => (conti?.mostra ? E(conti.saldo) : "") };
})();
