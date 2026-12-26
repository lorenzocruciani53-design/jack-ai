/* Se passi di continuo da una chat all'altra, Jack se ne accorge e propone di metterle una accanto all'altra (idea di
   Lorenzo, 23/12/2026: faceva avanti e indietro senza sapere che si potessero affiancare). Ad affiancarle pensa finestre.js.
   Solo sul computer. Le visite restano in questa scheda del browser (anche passando da Chat a Code), mai sul server. */
window.JackFianco = (() => {
  if (!window.JackFinestre) return null; // telefoni e tablet: una chat alla volta
  const MINUTI = 6 * 60e3;     // «di continuo»: solo le ultime visite, non quelle di un'ora fa
  const SFUGGITA = 700;        // ms: una chat solo attraversata non conta
  const GIORNO = 24 * 3600e3;
  const VISITE = "jack-fianco-visite", RISPOSTA = "jack-fianco";
  const leggi = (dove, chiave, se_no) => { try { return JSON.parse(dove.getItem(chiave)) ?? se_no; } catch { return se_no; } };
  const scrivi = (dove, chiave, v) => { try { dove.setItem(chiave, JSON.stringify(v)); } catch { /* memoria piena: pazienza */ } };
  let scheda = null, attesa = 0, sparisce = 0;

  // Le chat fra cui vai avanti e indietro: le ultime visite sono sempre le stesse due (o tre), ognuna almeno due volte.
  function giro(visite) {
    for (const quante of [2, 3]) {
      const ultime = visite.slice(-2 * quante);
      const diverse = [...new Set(ultime)];
      if (ultime.length === 2 * quante && diverse.length === quante && diverse.every((id) => ultime.filter((x) => x === id).length === 2)) return diverse;
    }
    return null;
  }

  const affiancabile = (c) => c && !c.nascosta && !c.protetta && !c.locked && !c.archived && !c.temporanea;

  function passata(id) {
    clearTimeout(attesa);
    if (scheda && !scheda.ids.includes(id)) via(); // sei andato altrove: non serve piu'
    const adesso = Date.now();
    const visite = leggi(sessionStorage, VISITE, []).filter((v) => adesso - v.t < MINUTI);
    if (visite.length && adesso - visite.at(-1).t < SFUGGITA) visite.pop();
    if (visite.at(-1)?.id !== id) visite.push({ id, t: adesso });
    scrivi(sessionStorage, VISITE, visite.slice(-8));
    if (scheda || window.JackFinestre.aperti()) return;
    const ids = giro(visite.map((v) => v.id));
    if (!ids || innerWidth < (ids.length === 2 ? 1000 : 1300)) return;
    const r = leggi(localStorage, RISPOSTA, {});
    if ((r.no || 0) >= 3 || adesso < (r.fino || 0)) return;
    attesa = setTimeout(() => proponi(id, ids), 900); // prima la chat finisce di aprirsi
  }

  function proponi(id, ids) {
    if (scheda || conversazioneAttivaId !== id || window.JackFinestre.aperti() || document.querySelector(".avviso-app, .overlay-conferma:not([hidden])")) return;
    const chat = ids.map((x) => conversazioni.find((c) => c.id === x));
    if (!chat.every(affiancabile)) return;

    const n = (tag, classe, testo) => { const e = document.createElement(tag); if (classe) e.className = classe; if (testo) e.textContent = testo; return e; };
    const box = n("div", "fianco");
    box.setAttribute("role", "status");
    const disegno = n("div", "fianco-disegno"); // lo schermo diviso, coi titoli veri
    disegno.setAttribute("aria-hidden", "true");
    for (const c of chat) {
      const p = n("div", "fianco-pagina"), titolo = n("b", "", titoloConv(c));
      titolo.dir = "auto";
      titolo.dataset.noTraduci = "";
      p.append(titolo, n("i"), n("i"), n("i"));
      disegno.append(p);
    }
    const testi = n("div", "fianco-testi"), azioni = n("div", "fianco-azioni");
    testi.append(n("strong", "", chat.length === 2 ? "Vai avanti e indietro fra queste due chat" : "Vai avanti e indietro fra queste tre chat"),
      n("span", "", "Te le metto una accanto all'altra? Così le vedi e ci scrivi insieme."));
    const no = n("button", "rs-btn", "Non ora"), si = n("button", "rs-btn primario", "Affiancale");
    no.type = si.type = "button";
    no.addEventListener("click", () => { rispondi(1, 7 * GIORNO); via(); });
    si.addEventListener("click", () => {
      rispondi(0, 0);
      via();
      sessionStorage.removeItem(VISITE);
      for (const c of chat) if (c.id !== conversazioneAttivaId) window.JackFinestre.accanto(c);
    });
    azioni.append(no, si);
    testi.append(azioni);
    box.append(disegno, testi);
    document.body.append(box);
    scheda = { box, ids };
    // Non risponde: se ne va da sola e per oggi non torna. Col mouse sopra aspetta.
    const conta = () => { clearTimeout(sparisce); sparisce = setTimeout(() => { rispondi(null, GIORNO); via(); }, 15000); };
    box.addEventListener("pointerenter", () => clearTimeout(sparisce));
    box.addEventListener("pointerleave", conta);
    conta();
  }

  // no: 1 «Non ora» (al terzo non lo propone piu'), 0 ha accettato, null non ha risposto.
  function rispondi(no, pausa) {
    const r = leggi(localStorage, RISPOSTA, {});
    scrivi(localStorage, RISPOSTA, { no: no === null ? r.no || 0 : no ? (r.no || 0) + 1 : 0, fino: Date.now() + pausa });
  }

  function via() {
    clearTimeout(sparisce);
    const b = scheda?.box;
    scheda = null;
    if (!b) return;
    b.classList.add("via");
    setTimeout(() => b.remove(), 200);
  }

  return { passata, giro };
})();
