// Conversazione vocale con Jack: parli, Jack risponde a voce, e si ricomincia da solo.
//
// - Ascolto: vedi ascolto.js (parole mentre parli, si ferma quando smetti).
// - Voce: Jack comincia a parlare mentre sta ancora scrivendo. La risposta arriva a pezzi
//   (evento "jack-pezzo" da chat.js), si divide in frasi e ogni frase diventa un mp3
//   (/api/voce/parla) preparato mentre suona la precedente.
// - Un solo lettore audio, sbloccato al primo tocco: su iPhone l'audio che non parte da
//   un tocco viene bloccato, ed era per questo che Jack a volte non parlava.
// - Tutto passa dalla chat normale: domande e risposte restano scritte nella conversazione.

(function () {
  "use strict";

  const btn = document.getElementById("btn-voce");
  if (!btn) return;

  const leggero = !!window.JACK_DISPOSITIVO_LEGGERO;
  // Un decimo di secondo di silenzio (WAV costruito qui): serve solo a sbloccare l'audio.
  const SILENZIO = (() => {
    const campioni = 800, b = new DataView(new ArrayBuffer(44 + campioni * 2));
    const scrivi = (o, t) => [...t].forEach((c, i) => b.setUint8(o + i, c.charCodeAt(0)));
    scrivi(0, "RIFF"); b.setUint32(4, 36 + campioni * 2, true); scrivi(8, "WAVEfmt ");
    b.setUint32(16, 16, true); b.setUint16(20, 1, true); b.setUint16(22, 1, true);
    b.setUint32(24, 8000, true); b.setUint32(28, 16000, true); b.setUint16(32, 2, true); b.setUint16(34, 16, true);
    scrivi(36, "data"); b.setUint32(40, campioni * 2, true);
    return URL.createObjectURL(new Blob([b], { type: "audio/wav" }));
  })();

  let stato = "spento"; // spento | ascolto | pensa | parla | pausa
  let turno = 0; // ogni domanda ha il suo numero: l'audio di un turno vecchio non parla piu'
  let lettore = null;
  let ascolto = null;
  let voci = null;
  let vocePref = null;

  const el = document.createElement("div");
  el.className = "voce-schermo";
  el.hidden = true;
  el.setAttribute("role", "dialog");
  el.setAttribute("aria-label", "Conversazione vocale con Jack");
  el.innerHTML = `
    <div class="voce-alto">
      <button type="button" class="voce-pill" data-azione="voci" aria-label="Scegli la voce">
        <span class="voce-pill-nome">Voce</span>
        <svg viewBox="0 0 24 24" class="icona"><polyline points="6 9 12 15 18 9"/></svg>
      </button>
    </div>
    <button type="button" class="voce-sfera" data-azione="sfera" aria-label="Tocca per parlare o interrompere">
      <span class="voce-anello"></span><span class="voce-nucleo"></span>
    </button>
    <p class="voce-stato" aria-live="polite">Tocca la sfera e parla</p>
    <p class="voce-sottotitolo"></p>
    <div class="voce-dialogo" aria-live="polite"></div>
    <div class="voce-basso">
      <button type="button" class="voce-tasto" data-azione="muto" aria-label="Pausa">
        <svg viewBox="0 0 24 24" class="icona"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/></svg>
      </button>
      <button type="button" class="voce-tasto voce-chiudi" data-azione="chiudi" aria-label="Termina">
        <svg viewBox="0 0 24 24" class="icona"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
      </button>
    </div>
    <div class="voce-elenco" hidden></div>`;
  document.body.appendChild(el);
  if (leggero) el.classList.add("statica");
  const onde = window.JackAscolto.onde();
  el.querySelector(".voce-stato").before(onde.el);

  const $ = (sel) => el.querySelector(sel);
  const testoStato = $(".voce-stato");
  const sottotitolo = $(".voce-sottotitolo");
  const elenco = $(".voce-elenco");
  const dialogo = $(".voce-dialogo");

  // --- Quello che dici e quello che Jack scrive, visibile mentre succede -----------------
  let bollaTu = null;
  let bollaJack = null;
  let disegnoJack = 0;

  function nuovaBolla(chi, testo = "") {
    const d = document.createElement("div");
    d.className = "voce-bolla " + chi;
    d.textContent = testo;
    dialogo.appendChild(d);
    while (dialogo.children.length > 12) dialogo.firstChild.remove();
    el.classList.add("con-dialogo");
    dialogo.scrollTop = dialogo.scrollHeight;
    return d;
  }

  function scrivi(bolla, testo, classe) {
    if (!bolla) return;
    bolla.textContent = testo;
    bolla.className = "voce-bolla " + (bolla.classList.contains("tu") ? "tu" : "jack") + (classe ? " " + classe : "");
    dialogo.scrollTop = dialogo.scrollHeight;
  }

  // Testo leggibile, senza simboli di formattazione.
  function semplice(t) {
    return String(t || "")
      .replace(/```[\s\S]*?(```|$)/g, "\n[codice in chat]\n")
      .replace(/^#{1,6}\s+/gm, "")
      .replace(/^\s*\|?\s*:?-{2,}[-|:\s]*$/gm, "")
      .replace(/\*\*|__|`/g, "")
      .replace(/(^|\s)\*(\S)/g, "$1$2")
      .replace(/^\s*[-*+]\s+/gm, "• ")
      .replace(/!\[[^\]]*\]\([^)]*\)/g, "")
      .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
      .replace(/\n{3,}/g, "\n\n")
      .trim();
  }

  function aggiornaJack() {
    disegnoJack = 0;
    if (!bollaJack || !risposta) return;
    const t = semplice(risposta.tutto);
    if (t) scrivi(bollaJack, t);
  }

  function imposta(nuovo, messaggio) {
    stato = nuovo;
    el.dataset.stato = nuovo;
    testoStato.textContent = messaggio || {
      ascolto: "Ti ascolto…",
      pensa: "Ci penso…",
      parla: "Tocca la sfera per interrompermi",
      pausa: "In pausa: tocca la sfera per parlare",
    }[nuovo] || "";
  }

  // --- Voci -----------------------------------------------------------------------------
  async function caricaVoci() {
    if (voci) return voci;
    try {
      const [rv, rp] = await Promise.all([fetch("/api/voce/voci"), fetch("/api/preferenze")]);
      voci = (await rv.json()).voci || [];
      vocePref = (await rp.json()).preferenze?.voce || voci[0]?.id;
    } catch {
      voci = [];
    }
    aggiornaPill();
    return voci;
  }
  function aggiornaPill() {
    const v = (voci || []).find((x) => x.id === vocePref);
    $(".voce-pill-nome").textContent = v ? v.nome : "Voce";
  }
  async function apriElencoVoci() {
    await caricaVoci();
    elenco.replaceChildren(...voci.map((v) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "voce-scelta" + (v.id === vocePref ? " selezionata" : "");
      b.innerHTML = `<strong></strong><span></span>`;
      b.querySelector("strong").textContent = v.nome;
      b.querySelector("span").textContent = v.descr;
      b.addEventListener("click", () => {
        vocePref = v.id;
        aggiornaPill();
        for (const x of elenco.children) x.classList.toggle("selezionata", x === b);
        fetch("/api/preferenze", { method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ voce: v.id }) });
        anteprima(`Ciao, sono ${v.nome}. Ti piace questa voce?`);
      });
      return b;
    }));
    elenco.hidden = !elenco.hidden;
  }

  // --- Audio ------------------------------------------------------------------------------
  function sbloccaAudio() {
    // Chiamata dentro un tocco: da qui in poi questo lettore puo' suonare anche da solo.
    if (!lettore) {
      lettore = new Audio();
      lettore.setAttribute("playsinline", "");
    }
    lettore.src = SILENZIO;
    lettore.play().catch(() => {});
  }

  function fermaAudio() {
    if (!lettore) return;
    lettore.onended = lettore.onerror = lettore.onpause = null;
    lettore.pause();
    if (lettore.src.startsWith("blob:") && lettore.src !== SILENZIO) URL.revokeObjectURL(lettore.src);
  }

  async function mp3(testo) {
    const r = await fetch("/api/voce/parla", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ testo, voce: vocePref }),
    });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || "Voce non disponibile.");
    return r.blob();
  }

  function suona(blob) {
    return new Promise((fatto) => {
      fermaAudio();
      lettore.src = URL.createObjectURL(blob);
      const fine = () => { lettore.onended = lettore.onerror = null; fatto(); };
      lettore.onended = fine;
      lettore.onerror = fine;
      lettore.play().catch(fine);
    });
  }

  async function anteprima(testo) {
    fermaAudio();
    try { await suona(await mp3(testo)); } catch { /* anteprima: pazienza */ }
  }

  // --- Risposta letta a frasi --------------------------------------------------------------
  // tutto: il testo arrivato finora; letto: fin dove e' gia' stato diviso in frasi.
  let risposta = null;

  function nuovaRisposta() {
    risposta = { turno, tutto: "", letto: 0, codice: false, frasi: [], finita: false, inCorso: false, avvisa: null, detto: false };
  }

  // Divide il testo in frasi da leggere, saltando i blocchi di codice.
  function estraiFrasi(finale) {
    const r = risposta;
    let resto = r.tutto.slice(r.letto);
    const nuove = [];
    while (resto) {
      if (r.codice) {
        const chiusura = resto.indexOf("```");
        if (chiusura < 0) { if (finale) { r.letto += resto.length; resto = ""; } break; }
        r.codice = false;
        r.letto += chiusura + 3;
        resto = resto.slice(chiusura + 3);
        continue;
      }
      const apertura = resto.indexOf("```");
      const zona = apertura >= 0 ? resto.slice(0, apertura) : resto;
      // Fine frase: punto, ! ? … seguiti da spazio, oppure un a capo. La prima frase puo'
      // essere corta (per partire subito), le altre si raggruppano un po' (meno richieste).
      const minimo = r.frasi.length || r.detto ? 60 : 18;
      let taglio = -1;
      const re = /[.!?…:;](?=\s)|\n+/g;
      let m;
      while ((m = re.exec(zona))) {
        const fine = m.index + m[0].length;
        if (fine >= minimo) { taglio = fine; break; }
      }
      if (taglio < 0 && apertura >= 0) taglio = apertura;
      if (taglio < 0 && finale) taglio = zona.length;
      if (taglio < 0) break;
      const frase = zona.slice(0, taglio).trim();
      if (frase) nuove.push(frase);
      r.letto += taglio;
      resto = resto.slice(taglio);
      if (apertura >= 0 && taglio === apertura) {
        r.codice = true;
        r.letto += 3;
        resto = resto.slice(3);
        nuove.push("Il codice te l'ho scritto in chat.");
      }
    }
    for (const f of nuove) if (/[\p{L}\p{N}]/u.test(f)) r.frasi.push({ testo: f, audio: null });
    if (finale) r.finita = true;
    if (r.avvisa) { const a = r.avvisa; r.avvisa = null; a(); }
    if (!r.inCorso && r.frasi.length) leggiRisposta(r);
  }

  async function leggiRisposta(r) {
    r.inCorso = true;
    const prepara = (f) => { if (f && !f.audio) f.audio = mp3(f.testo).catch((e) => e); };
    while (r.turno === turno && stato !== "spento") {
      if (!r.frasi.length) {
        if (r.finita) break;
        await new Promise((ok) => { r.avvisa = ok; });
        continue;
      }
      const frase = r.frasi.shift();
      prepara(frase);
      prepara(r.frasi[0]); // la prossima si prepara mentre suona questa
      const audio = await frase.audio;
      if (r.turno !== turno || stato === "spento") return;
      if (audio instanceof Error) { sottotitolo.textContent = audio.message; continue; }
      imposta("parla");
      r.detto = true;
      await suona(audio);
    }
    r.inCorso = false;
    if (r.turno !== turno || stato === "spento") return;
    if (!r.detto) {
      imposta("pausa", "Non sono riuscito a risponderti a voce: tocca la sfera e riprova.");
      return;
    }
    ascolta();
  }

  window.addEventListener("jack-pezzo", (e) => {
    if (!risposta || stato === "spento" || risposta.turno !== turno) return;
    risposta.tutto += e.detail || "";
    if (!disegnoJack) disegnoJack = requestAnimationFrame(aggiornaJack);
    estraiFrasi(false);
  });
  window.addEventListener("jack-pezzo-reset", () => {
    // Jack ricomincia la risposta (ha cambiato servizio AI): si riparte da capo, in silenzio.
    if (!risposta || risposta.turno !== turno) return;
    fermaAudio();
    turno += 1;
    nuovaRisposta();
    scrivi(bollaJack, "", "attesa");
    imposta("pensa");
  });
  window.addEventListener("jack-risposta", (e) => {
    if (!risposta || stato === "spento" || risposta.turno !== turno) return;
    // Se il testo non e' arrivato a pezzi (o era diverso), si legge quello finale.
    if (!risposta.tutto.trim()) risposta.tutto = e.detail || "";
    aggiornaJack();
    estraiFrasi(true);
  });
  window.addEventListener("jack-invio-finito", () => {
    setTimeout(() => {
      if (bollaJack && stato !== "spento" && !bollaJack.textContent.trim()) {
        aggiornaJack();
        if (!bollaJack.textContent.trim()) { bollaJack.remove(); bollaJack = null; }
      }
      if (!risposta || stato === "spento" || risposta.turno !== turno || risposta.finita) return;
      // Nessuna risposta normale (errore, conferma da dare, Stop): si legge quello che c'e'.
      estraiFrasi(true);
      if (!risposta.frasi.length && !risposta.inCorso && !risposta.detto) {
        imposta("pausa", "Qualcosa non ha funzionato: guarda la chat, poi tocca la sfera.");
      }
    }, 400);
  });

  // --- Ascoltare (vedi ascolto.js) ----------------------------------------------------------
  async function ascolta() {
    fermaAudio();
    smettiDiAscoltare();
    turno += 1;
    const mio = turno;
    risposta = null;
    sottotitolo.textContent = "";
    bollaTu = null;
    bollaJack = null;
    imposta("ascolto");
    window.JackAscolto.suono(true);
    ascolto = window.JackAscolto.avvia({
      livello(v) {
        onde.livello(v);
        if (!leggero) el.style.setProperty("--livello", v.toFixed(3));
      },
      parole(testo) {
        if (mio !== turno || stato !== "ascolto") return;
        if (!bollaTu) bollaTu = nuovaBolla("tu");
        scrivi(bollaTu, testo, "parziale");
      },
      fine(testo) {
        if (mio !== turno || stato !== "ascolto") return;
        ascolto = null;
        window.JackAscolto.suono(false);
        if (testo) invia(testo);
        else { togliBollaTuVuota(true); imposta("pausa", "Non ti ho sentito: tocca la sfera e riprova."); }
      },
      errore(messaggio) {
        if (mio !== turno) return;
        ascolto = null;
        togliBollaTuVuota(true);
        imposta("pausa", messaggio);
      },
    });
  }

  function smettiDiAscoltare() {
    el.style.setProperty("--livello", "0");
    ascolto?.annulla();
    ascolto = null;
  }

  // --- Domanda e risposta ------------------------------------------------------------------
  function togliBollaTuVuota(sempre) {
    if (bollaTu && (sempre || !bollaTu.textContent.trim() || bollaTu.classList.contains("attesa"))) bollaTu.remove();
    bollaTu = null;
    if (!dialogo.children.length) el.classList.remove("con-dialogo");
  }

  function invia(testo) {
    smettiDiAscoltare();
    turno += 1;
    nuovaRisposta();
    if (!bollaTu) bollaTu = nuovaBolla("tu");
    scrivi(bollaTu, testo);
    bollaJack = nuovaBolla("jack");
    scrivi(bollaJack, "", "attesa");
    imposta("pensa");
    window.inviaMessaggioJack(testo, { vocale: true });
  }

  // --- Apri / chiudi -----------------------------------------------------------------------
  function apri() {
    el.hidden = false;
    elenco.hidden = true;
    dialogo.textContent = "";
    el.classList.remove("con-dialogo");
    document.body.classList.add("voce-attiva");
    window.JACK_VOCE_ATTIVA = true;
    sbloccaAudio();
    window.JackAscolto.sblocca();
    caricaVoci();
    ascolta();
  }

  function chiudi() {
    turno += 1;
    risposta = null;
    imposta("spento", "");
    smettiDiAscoltare();
    fermaAudio();
    el.hidden = true;
    document.body.classList.remove("voce-attiva");
    window.JACK_VOCE_ATTIVA = false;
  }

  el.addEventListener("click", (e) => {
    const azione = e.target.closest("[data-azione]")?.dataset.azione;
    if (azione === "chiudi") chiudi();
    else if (azione === "voci") apriElencoVoci();
    else if (azione === "muto") {
      if (stato === "ascolto") { smettiDiAscoltare(); imposta("pausa"); }
      else if (stato === "parla" || stato === "pensa") { turno += 1; fermaAudio(); imposta("pausa"); }
      else if (stato === "pausa") { sbloccaAudio(); ascolta(); }
    } else if (azione === "sfera") {
      elenco.hidden = true;
      sbloccaAudio();
      if (stato === "parla") ascolta(); // interrompi Jack e parla tu
      else if (stato === "ascolto") {
        // Tocco mentre ascolto: "ho finito di parlare".
        ascolto?.stop();
      } else if (stato === "pausa") ascolta();
    }
  });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !el.hidden) chiudi(); });
  btn.addEventListener("click", apri);
})();
