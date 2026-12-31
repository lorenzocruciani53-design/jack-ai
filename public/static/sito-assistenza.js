// L'assistenza del sito (pagina Aiuto): una chat che risponde con le domande e risposte della pagina stessa, cosi' sono sempre
// le stesse, gia' tradotte e con le sole cose accese. Niente AI: e' immediata, non costa e non inventa. Se non basta, il
// messaggio arriva a una persona (POST /api/assistenza/sito), anche da chi non ha un account.
(() => {
  const riquadro = document.getElementById("assistenza");
  if (!riquadro) return;
  const chat = riquadro.querySelector(".assist-chat"), scrivi = riquadro.querySelector(".assist-scrivi"), casella = scrivi.querySelector("input");
  const storia = [];   // per chi legge il messaggio: cosa ha gia' chiesto e cosa gli e' stato risposto
  const crea = (tag, classe, testo) => { const e = document.createElement(tag); if (classe) e.className = classe; if (testo) e.textContent = testo; return e; };
  const semplice = (t) => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^\p{L}\p{N}]+/gu, " ").trim();

  // Parole con cui la gente chiede la stessa cosa (in italiano): domanda della pagina -> altre parole. Con le virgole, senza spazi:
  // cosi' scripts/estrai_frasi.py non le prende per frasi da tradurre.
  const ALTRE = [
    [/dimenticato la password/i, "ricordo,ricordare,persa,recuperare,reimpostare,cambiare,password,accedere,entrare"],
    [/non mi arriva/i, "arriva,arrivato,ricevo,ricevuto,mail,email,codice,conferma,link,spam"],
    [/password sono sbagliate/i, "entrare,accedere,accesso,login,errata,sbagliata,riconosce"],
    [/perso il telefono/i, "autenticazione,authenticator,riserva,due,passaggi,cellulare,rubato"],
    [/troppi tentativi/i, "bloccato,bloccata,blocco,sospeso"],
    [/qualcuno è entrato/i, "hacker,rubato,rubata,hackerato,violato,accesso,strano,intruso"],
    [/non si apre/i, "funziona,carica,lento,bloccato,rotto,pagina,bianca,errore,problema"],
    [/addebito/i, "addebito,addebitato,pagamento,carta,soldi,banca,prelevato,preso,riconosco,strano"],
    [/rimborso/i, "rimborso,rimborsare,soldi,indietro,recesso,restituire,ripensato"],
    [/disdico il piano|prendere un piano/i, "disdire,disdetta,annullare,abbonamento,abbonarmi,prezzo,costo,costa,pagare,plus,pro,max"],
    [/elimino l'account/i, "eliminare,cancellare,chiudere,account,profilo"],
    [/scarico i miei dati/i, "scaricare,esportare,copia,dati,privacy"],
    [/collego il pc/i, "collegare,computer,portatile,mac,windows"],
    [/installo jack/i, "installare,scaricare,app,telefono,iphone,android"],
    [/come comincio/i, "iniziare,registrarmi,iscrivermi,creare,account,gratis"],
  ];
  const VUOTE = new Set("il,lo,la,le,li,un,di,da,in,ho,ha,mi,ti,si,se,al,ed,come,cosa,posso,voglio,vorrei,sono,della,delle,dello,degli,alla,alle,allo,agli,nella,nelle,dove,quando,perche,questo,questa,quello,quella,jack,fare,faccio,essere,avere,hai,con,per,una,uno,gli,dal,dalla,che,chi,non,mio,mia,miei,the,and".split(","));

  let argomenti = null;
  function leggi() {   // alla prima domanda: la traduzione della pagina ormai e' fatta
    return [...document.querySelectorAll("section.sezione")].map((s) => ({
      nome: s.querySelector("h2").textContent.trim(), id: s.id,
      voci: [...s.querySelectorAll("details")].map((d) => {
        const domanda = d.querySelector("summary").textContent.trim(), risposta = d.querySelector("p");
        const altre = ALTRE.filter(([re]) => re.test(domanda)).map((x) => x[1]).join(" ");
        return { domanda, risposta, forti: radici(domanda + " " + altre), deboli: radici(risposta.textContent) };
      }),
    })).filter((a) => a.voci.length);
  }
  function radici(testo) {   // «rimborsi» e «rimborso», «pagare» e «pagato»: conta l'inizio della parola
    return new Set(semplice(testo).split(" ").filter((p) => p.length > 1 && !VUOTE.has(p)).map((p) => p.length > 5 ? p.slice(0, Math.max(5, p.length - 3)) : p.length === 5 ? p.slice(0, 4) : p));
  }
  function cerca(testo) {
    const parole = [...radici(testo)];
    if (!parole.length) return [];
    return argomenti.flatMap((a) => a.voci).map((v) => ({ v, punti: parole.reduce((s, p) => s + (v.forti.has(p) ? 3 : v.deboli.has(p) ? 1 : 0), 0) }))
      .filter((x) => x.punti >= 3).sort((a, b) => b.punti - a.punti).slice(0, 3);
  }

  const giu = () => { chat.scrollTop = chat.scrollHeight; };
  function dice(testo) {
    const e = crea("div", "assist-jack");
    if (typeof testo === "string") e.append(crea("p", "", testo)); else e.append(testo);
    storia.push("Jack: " + e.textContent.trim());
    chat.append(e); giu();
  }
  function tu(testo) {
    const e = crea("div", "assist-tu", testo);
    e.dataset.noTraduci = "";
    storia.push("Persona: " + testo);
    chat.append(e); giu();
  }
  function scelte(voci) {   // [testo, cosa fa]: toccata una, le altre spariscono
    chat.querySelectorAll(".assist-scelte").forEach((x) => x.remove());
    const riga = crea("div", "assist-scelte");
    for (const [testo, fai] of voci) {
      const b = crea("button", "", testo);
      b.type = "button";
      b.onclick = () => { const detto = b.textContent; riga.remove(); tu(detto); fai(); };
      riga.append(b);
    }
    chat.append(riga); giu();
  }
  const PERSONA = ["Scrivi a una persona", () => modulo()];
  const inizio = () => scelte([...argomenti.map((a) => [a.nome, () => apri(a)]), PERSONA]);
  function apri(a) {
    dice("Qual è la tua domanda?");
    scelte([...a.voci.map((v) => [v.domanda, () => rispondi(v)]), ["Un altro argomento", inizio]]);
  }
  function rispondi(v) {
    const p = crea("p");
    p.append(...[...v.risposta.childNodes].map((n) => n.cloneNode(true)));
    dice(p);
    scelte([["Ho risolto", () => { dice("Bene! Se ti serve altro, sono qui."); inizio(); }], ["Un'altra domanda", inizio], PERSONA]);
  }

  function modulo() {
    chat.querySelectorAll(".assist-scelte, .assist-modulo").forEach((x) => x.remove());
    dice("Raccontaci cosa succede: lo legge una persona e ti risponde per email. Non scrivere password né numeri di carta.");
    const f = crea("form", "assist-modulo"), email = crea("input"), testo = crea("textarea"), trappola = crea("input", "assist-trappola");
    Object.assign(email, { type: "email", required: true, maxLength: 200, autocomplete: "email", placeholder: "La tua email" });
    Object.assign(testo, { required: true, rows: 4, maxLength: 2000, placeholder: "Cosa succede?" });
    Object.assign(trappola, { tabIndex: -1, autocomplete: "off" });
    trappola.setAttribute("aria-hidden", "true");
    email.setAttribute("aria-label", "La tua email"); testo.setAttribute("aria-label", "Cosa succede?");
    const nota = crea("small"), manda = crea("button", "bottone", "Manda");
    manda.classList.add("primo");
    nota.setAttribute("role", "status");
    const privacy = crea("a", "", "Come usiamo questi dati");
    privacy.href = "/privacy";
    const sotto = crea("small"); sotto.append(privacy);
    f.append(email, testo, trappola, manda, nota, sotto);
    f.onsubmit = async (e) => {
      e.preventDefault();
      if (manda.disabled) return;
      manda.disabled = true; nota.textContent = "";
      let r, dati = {};
      try {
        r = await fetch("https://jack-ai-eu.onrender.com/api/assistenza/sito", { method: "POST", headers: { "Content-Type": "text/plain" },
          body: JSON.stringify({ email: email.value, testo: testo.value, sito: trappola.value, conversazione: storia.join("\n").slice(-4000) }) });
        dati = await r.json();
      } catch { /* senza rete: lo dice la frase qui sotto */ }
      manda.disabled = false;
      if (!r?.ok) { nota.textContent = dati.error || "Il messaggio non è partito: riprova tra un minuto."; return giu(); }   // quello che ha scritto resta li'
      const scritto = testo.value;
      f.remove(); tu(scritto);
      dice("Il tuo messaggio è arrivato. Ti rispondiamo per email.");
      inizio();
    };
    chat.append(f); giu(); email.focus({ preventScroll: true });
  }

  scrivi.onsubmit = (e) => {
    e.preventDefault();
    const testo = casella.value.trim();
    if (!testo) return;
    casella.value = "";
    chat.querySelectorAll(".assist-scelte").forEach((x) => x.remove());
    tu(testo);
    const trovate = cerca(testo);
    if (/\b(persona|operatore|umano|parlare con)\b/i.test(testo)) return modulo();
    if (!trovate.length) { dice("Su questo non ho una risposta pronta. Scegli un argomento, o scrivi a una persona."); return inizio(); }
    if (trovate.length === 1 || trovate[0].punti >= trovate[1].punti + 3) return rispondi(trovate[0].v);
    dice("Quale di queste?");
    scelte([...trovate.map(({ v }) => [v.domanda, () => rispondi(v)]), ["Nessuna di queste", () => modulo()]]);
  };

  function parti() {
    argomenti = leggi();
    riquadro.hidden = false;
    dice("Ciao! In cosa ti aiuto?");
    inizio();
    if (new URLSearchParams(location.search).has("assistenza")) riquadro.scrollIntoView({ block: "center" });
  }
  // La traduzione della pagina parte all'apertura: un attimo dopo le domande sono gia' nella lingua di chi legge.
  if ((window.LINGUA_APP || "it") === "it") parti(); else addEventListener("load", () => setTimeout(parti, 400));
})();
