// Le chat temporanee: vivono solo su questo dispositivo. Il server (app/temporanee.py) le vede passare mentre Jack risponde e
// dopo dieci minuti le dimentica; qui stanno cifrate, e quando scadono se ne va anche la chiave.
//
// Il resto della pagina non sa niente: chiede e manda alle solite /api/conversations/… e /api/chat. Per una chat il cui numero comincia
// con «tmp-» risponde questo file (vedi «Al posto del server»), cosi' aprire, fermare, riscrivere e scaricare funzionano come sempre.
(() => {
  "use strict";
  const DURATE = { chiusura: "Alla chiusura", ora: "1 ora", giorno: "24 ore", settimana: "7 giorni" };
  const MILLI = { ora: 36e5, giorno: 864e5, settimana: 7 * 864e5 };
  const RIAPERTA_DOPO = 5 * 60e3; // «alla chiusura»: una pagina che torna dopo piu' di cosi' era stata chiusa, non ricaricata
  const IC_TMP = svg('<path d="M9.2 20.3A9 9 0 0 1 4 16M3.1 11.8a9 9 0 0 1 2-5.4M8.3 3.8a9 9 0 0 1 7.4 0M18.9 6.4a9 9 0 0 1 2 5.4M20 16a9 9 0 0 1-5.2 4.3"/><path d="M12 8v4.3l2.6 1.6"/>');
  const e = (id) => typeof id === "string" && id.startsWith("tmp-");
  const leggi = (dove, k, seNo) => { try { return JSON.parse(dove.getItem(k)) ?? seNo; } catch { return seNo; } };
  const scrivi = (dove, k, v) => { try { dove.setItem(k, JSON.stringify(v)); } catch { /* memoria piena o spenta */ } };
  const reteVera = window.fetch.bind(window);

  // Le chat con la loro chiave: {id, titolo, durata, zero, padre, progetto, creata, quando, scade, messaggi, tenuta, inVolo}
  const voci = new Map();
  const indirizzi = new Map(); // /media/… → blob:, per i file gia' presi

  // ---- La memoria del dispositivo -------------------------------------------------------------------------------------------
  let base = null; // la promessa del database; null se il browser non lo da' (navigazione privata): allora solo in questa pagina
  function apriBase() {
    return base ||= new Promise((ok) => {
      let r;
      try { r = indexedDB.open("jack-temporanee", 1); } catch { return ok(null); }
      r.onupgradeneeded = () => { r.result.createObjectStore("chat", { keyPath: "id" }); r.result.createObjectStore("file", { keyPath: "id" }).createIndex("chat", "chat"); };
      r.onsuccess = () => { r.result.onversionchange = () => { r.result.close(); base = null; }; ok(r.result); };
      r.onerror = r.onblocked = () => ok(null);
    });
  }
  async function conBase(magazzino, modo, fa) {
    const b = await apriBase();
    if (!b) return undefined;
    return new Promise((ok) => {
      try {
        const t = b.transaction(magazzino, modo), r = fa(t.objectStore(magazzino));
        t.oncomplete = () => ok(r?.result);
        t.onerror = t.onabort = () => ok(undefined);
      } catch { ok(undefined); }
    });
  }

  // Le chiavi. «Alla chiusura» sta in sessionStorage: resta se ricarichi, sparisce con la pagina. Le altre hanno la scadenza accanto.
  const DI_QUI = "jack-tmp-chiavi", DEL_TEMPO = "jack-tmp-chiavi-tempo";
  const magazzinoDi = (durata) => (durata === "chiusura" ? [sessionStorage, DI_QUI] : [localStorage, DEL_TEMPO]);
  const in64 = (b) => btoa(String.fromCharCode(...new Uint8Array(b)));
  const da64 = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
  const chiaviPronte = new Map();
  function scriviChiave(v) {
    for (const d of ["chiusura", "ora"]) {
      const [dove, k] = magazzinoDi(d), tutte = leggi(dove, k, {});
      const sua = (d === "chiusura") === (v.durata === "chiusura");
      if (sua) tutte[v.id] = { k: v.chiave, scade: v.scade || 0 }; else delete tutte[v.id];
      scrivi(dove, k, tutte);
    }
  }
  function buttaChiave(id) {
    chiaviPronte.delete(id);
    for (const [dove, k] of [[sessionStorage, DI_QUI], [localStorage, DEL_TEMPO]]) {
      const tutte = leggi(dove, k, {});
      if (id in tutte) { delete tutte[id]; scrivi(dove, k, tutte); }
    }
  }
  async function chiaveDi(id, scritta) {
    if (!chiaviPronte.has(id)) chiaviPronte.set(id, crypto.subtle.importKey("raw", da64(scritta), "AES-GCM", false, ["encrypt", "decrypt"]));
    return chiaviPronte.get(id);
  }
  async function chiudi64(v, dati) {
    const iv = crypto.getRandomValues(new Uint8Array(12));
    return { iv, dati: await crypto.subtle.encrypt({ name: "AES-GCM", iv }, await chiaveDi(v.id, v.chiave), dati) };
  }
  const apri64 = async (id, chiave, x) => crypto.subtle.decrypt({ name: "AES-GCM", iv: x.iv }, await chiaveDi(id, chiave), x.dati);

  const canale = window.BroadcastChannel ? new BroadcastChannel("jack-temporanee") : null; // gli altri riquadri e le altre schede
  async function salva(v, avvisa = true) {
    voci.set(v.id, v);
    scriviChiave(v);
    const { chiave, ...resto } = v;
    try {
      const chiuso = await chiudi64(v, new TextEncoder().encode(JSON.stringify(resto)));
      if (voci.get(v.id) === v) await conBase("chat", "readwrite", (m) => m.put({ id: v.id, ...chiuso, scade: v.scade || 0, tocco: Date.now() }));
    } catch { /* senza cifratura non si scrive niente: resta in questa pagina */ }
    if (avvisa) canale?.postMessage({ id: v.id });
  }
  async function leggiVoce(id) {
    const chiave = (leggi(sessionStorage, DI_QUI, {})[id] || leggi(localStorage, DEL_TEMPO, {})[id])?.k;
    if (!chiave) return null;
    const x = await conBase("chat", "readonly", (m) => m.get(id));
    if (!x) return null;
    try { return { ...JSON.parse(new TextDecoder().decode(await apri64(id, chiave, x))), chiave }; } catch { return null; }
  }

  // ---- I file ---------------------------------------------------------------------------------------------------------------
  const RE_FILE = /\/media\/([0-9a-f]{32})\.([a-z0-9]{1,8})/gi;
  const fileDi = (testo) => [...String(testo || "").matchAll(RE_FILE)].map((m) => ({ url: m[0], id: m[1], nome: `${m[1]}.${m[2]}` }));
  const fileDella = (v) => [...new Map(v.messaggi.flatMap((m) => fileDi(m.content)).map((f) => [f.id, f])).values()];
  async function mettiFile(v, f, blob) {
    const vecchio = indirizzi.get(f.url);
    if (!vecchio) indirizzi.set(f.url, URL.createObjectURL(blob));
    try {
      const chiuso = await chiudi64(v, await blob.arrayBuffer());
      if (voci.has(v.id)) await conBase("file", "readwrite", (m) => m.put({ id: f.id, chat: v.id, tipo: blob.type, ...chiuso }));
    } catch { /* resta in questa pagina */ }
  }
  async function prendiFile(v, f) {
    if (indirizzi.has(f.url)) return (await reteVera(indirizzi.get(f.url))).blob();
    const x = await conBase("file", "readonly", (m) => m.get(f.id));
    if (!x) return null;
    try {
      const blob = new Blob([await apri64(v.id, v.chiave, x)], { type: x.tipo });
      if (!indirizzi.has(f.url)) indirizzi.set(f.url, URL.createObjectURL(blob));
      return blob;
    } catch { return null; }
  }
  // Quelli nuovi si prendono dal server subito, finche' se li ricorda.
  async function portaQui(v) {
    await Promise.all(fileDella(v).map(async (f) => {
      if (await prendiFile(v, f)) return;
      const r = await reteVera(f.url).catch(() => null);
      if (r?.ok) await mettiFile(v, f, await r.blob());
    }));
    for (const x of messaggiEl.querySelectorAll('[src^="/media/"], a[href^="/media/"]')) {
      const a = x.hasAttribute("src") ? "src" : "href", mio = indirizzi.get(x.getAttribute(a));
      if (mio && !(x.matches("audio, video") && !x.paused)) x.setAttribute(a, mio);
    }
  }
  // Prima di scrivere: i file che il server ha gia' dimenticato gli si rimandano, se no Jack non li puo' rileggere.
  async function rimandaFile(v, messaggi = v.messaggi) {
    const tutti = [...new Map(messaggi.flatMap((m) => fileDi(m.content)).map((f) => [f.id, f])).values()].slice(-40);
    if (!tutti.length) return;
    const r = await reteVera("/api/temporanee/mancano", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ chat: v.id, file: tutti.map((f) => f.id) }) });
    const mancano = new Set(r.ok ? (await r.json()).mancano : []);
    for (const f of tutti) {
      if (!mancano.has(f.id)) continue;
      const blob = await prendiFile(v, f);
      if (blob) await reteVera(`/api/temporanee/file/${v.id}/${f.nome}`, { method: "PUT", body: blob });
    }
  }

  // ---- Al posto del server ---------------------------------------------------------------------------------------------------
  const risposta = (dati, status = 200) => new Response(JSON.stringify(dati), { status, headers: { "Content-Type": "application/json" } });
  // Quello che il server sa e qui non e' ancora arrivato: risposta fermata, connessione caduta, chat lasciata mentre Jack scriveva.
  async function allinea(v) {
    if (!v.inVolo) return v;
    const erano = v.messaggi.length;
    const corso = await reteVera(`/api/chat/in-corso?conv=${v.id}`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    const r = await reteVera(`/api/conversations/${v.id}/messages`).catch(() => null);
    if (!corso || !r) return v; // senza rete: si riprova
    if (r.ok) {
      const loro = (await r.json()).messages || [];
      if (loro.length) v.messaggi = loro;
    }
    // Non e' in corso: o ha finito, o con la rete lenta la domanda non e' ancora arrivata. Si smette di cercarla solo se la risposta c'e', o dopo un minuto.
    if (!corso.in_corso && (v.messaggi.length > erano || Date.now() - v.inVolo > 60e3)) v.inVolo = 0;
    segnaTempo(v);
    await salva(v);
    portaQui(v);
    return v;
  }
  async function alPosto(url, opzioni) {
    await pronte;
    const m = /^\/api\/conversations\/(tmp-[0-9a-f]+)(\/messages)?(?:\?.*)?$/.exec(url);
    if (!m) return reteVera(url, opzioni);
    const v = voci.get(m[1]), metodo = (opzioni?.method || "GET").toUpperCase();
    if (!v) return risposta({ error: "Questa chat temporanea non c'è più." }, 404);
    if (m[2]) {
      await allinea(v);
      await Promise.all(fileDella(v).map((f) => prendiFile(v, f))); // prima di disegnare: le foto hanno gia' il loro indirizzo
      return risposta({ messages: v.messaggi });
    }
    if (metodo === "DELETE") { await butta(v.id, true, true, /[?&]solo_vuota=1/.test(url) ? null : ""); return risposta({ ok: true }); }
    if (metodo === "PATCH") {
      const corpo = JSON.parse(opzioni.body || "{}");
      if (corpo.title) { v.titolo = String(corpo.title).slice(0, 80); v.nominata = true; await salva(v); }
      return risposta({ ok: true });
    }
    return risposta({ error: "In una chat temporanea non si può." }, 400);
  }
  async function manda(v, opzioni) {
    const corpo = opzioni.body;
    corpo.set("temporanea", JSON.stringify({ zero: v.zero, padre: v.padre || "", progetto: v.progetto || "" }));
    corpo.set("storia", new Blob([JSON.stringify(v.messaggi)], { type: "application/json" }), "storia.json");
    v.inVolo = Date.now();
    if (!v.titolo) v.titolo = titoloDa(corpo.get("message"));
    segnaTempo(v);
    await salva(v);
    await rimandaFile(v).catch(() => {});
    return reteVera("/api/chat", opzioni);
  }
  window.fetch = (cosa, opzioni) => {
    if (typeof cosa === "string") {
      if (cosa.startsWith("/api/conversations/tmp-")) return alPosto(cosa, opzioni);
      if (cosa === "/api/chat" && opzioni?.body instanceof FormData) {
        const v = voci.get(opzioni.body.get("conversation_id"));
        if (v) return manda(v, opzioni);
      }
    }
    return reteVera(cosa, opzioni);
  };
  // La risposta e' arrivata (chat-invio.js): i messaggi nuovi si mettono da parte.
  async function ricevi(id, d) {
    const v = voci.get(id);
    if (!v || !d) return;
    v.messaggi = [...v.messaggi.slice(0, d.da), ...d.messaggi];
    for (const [i, r] of Object.entries(d.riassunti || {})) if (v.messaggi[i]) v.messaggi[i].extra = { ...v.messaggi[i].extra, riassunto: r };
    v.inVolo = 0;
    segnaTempo(v);
    await salva(v);
    portaQui(v);
  }

  // ---- Il tempo --------------------------------------------------------------------------------------------------------------
  function segnaTempo(v) {
    v.quando = Date.now();
    v.scade = MILLI[v.durata] ? v.quando + MILLI[v.durata] : 0; // dall'ultimo messaggio
  }
  function quantoResta(v) {
    if (!v.scade) return "Alla chiusura";
    const min = Math.max(1, Math.ceil((v.scade - Date.now()) / 6e4));
    return min < 60 ? `${min} min` : min < 48 * 60 ? `${Math.round(min / 60)} ore` : `${Math.round(min / 1440)} giorni`;
  }
  // La copia del progetto di una sessione di Code (rotte_code.py): se ne va con la chat, a meno che i file siano gia' al loro posto.
  const suaCopia = (v) => (v?.copia && { copia: v.copia === "progetto" }) || null;
  function buttaCopia(v) {
    return reteVera("/api/code/temporanea/butta", { method: "POST", keepalive: true, headers: { "Content-Type": "application/json" }, body: JSON.stringify({ progetto: v.progetto }) })
      .then(() => { progetti = progetti.filter((p) => p.id !== v.progetto || !p.temporaneo); }).catch(() => {});
  }
  // erede: la chat normale che la continua si tiene le pagine aperte nel Browser di Jack Code; se non c'e' si chiudono. null = una rimasta vuota: tornano da sole
  // alla schermata iniziale.
  async function butta(id, avvisa = true, conCopia = true, erede = "") {
    const v = voci.get(id) || await leggiVoce(id);
    if (conCopia && v?.copia) buttaCopia(v);
    voci.delete(id);
    if (erede !== null) chatVia([id], erede);
    buttaChiave(id);
    for (const f of v ? fileDella(v) : []) { const u = indirizzi.get(f.url); if (u) { indirizzi.delete(f.url); URL.revokeObjectURL(u); } }
    conversazioni = conversazioni.filter((c) => c.id !== id);
    await conBase("chat", "readwrite", (m) => m.delete(id));
    await conBase("file", "readwrite", (m) => { const r = m.index("chat").openKeyCursor(IDBKeyRange.only(id)); r.onsuccess = () => { const c = r.result; if (c) { m.delete(c.primaryKey); c.continue(); } }; });
    if (avvisa) {
      canale?.postMessage({ id });
      reteVera("/api/temporanee/chiudi", { method: "POST", keepalive: true, headers: { "Content-Type": "application/json" }, body: JSON.stringify({ chat: [id] }) }).catch(() => {});
    }
  }
  async function scadute() {
    const via = [...voci.values()].filter((v) => v.scade && v.scade <= Date.now());
    for (const v of via) {
      const aperta = v.id === conversazioneAttivaId;
      await butta(v.id);
      if (aperta) { avviso("Il tempo è finito: questa chat temporanea è sparita."); await lascia(v); }
    }
    if (via.length) renderizzaConversazioni();
  }
  let giro = 0;
  setInterval(() => {
    scadute();
    vesti();
    for (const x of document.querySelectorAll("[data-tmp-resta]")) { const v = voci.get(x.dataset.tmpResta), t = v && quantoResta(v); if (t && x.textContent !== t) x.textContent = t; }
    if (++giro % 20 === 0) for (const v of voci.values()) if (v.durata === "chiusura") conBase("chat", "readwrite", (m) => { const r = m.get(v.id); r.onsuccess = () => { if (r.result) m.put({ ...r.result, tocco: Date.now() }); }; });
  }, 30e3);
  // Una risposta lasciata a meta' (hai aperto un'altra chat, o la pagina): il server la tiene dieci minuti, si va a riprendere.
  setInterval(async () => {
    if (document.hidden) return;
    for (const v of [...voci.values()]) {
      if (!v.inVolo || (inviandoOra && v.id === conversazioneAttivaId)) continue;
      if (Date.now() - v.inVolo > 15 * 60e3) { v.inVolo = 0; salva(v); } else if (Date.now() - v.inVolo > 4e3) await allinea(v);
    }
  }, 5e3);

  // ---- All'avvio: quelle che ci sono ancora -------------------------------------------------------------------------------------
  addEventListener("pagehide", () => scrivi(sessionStorage, "jack-tmp-via", Date.now()));
  const pronte = (async () => {
    // Il browser che riapre una scheda chiusa le ridà anche la sua memoria: se e' passato troppo tempo era chiusa davvero.
    const andata = leggi(sessionStorage, "jack-tmp-via", 0);
    if (andata && Date.now() - andata > RIAPERTA_DOPO) sessionStorage.removeItem(DI_QUI);
    const tempo = leggi(localStorage, DEL_TEMPO, {});
    const chiavi = { ...tempo, ...leggi(sessionStorage, DI_QUI, {}) };
    if (!Object.keys(chiavi).length && !leggi(localStorage, "jack-tmp-usate", false)) return; // mai usate: non si apre niente
    for (const x of (await conBase("chat", "readonly", (m) => m.getAll())) || []) {
      const mia = chiavi[x.id];
      if (mia && !(mia.scade && mia.scade <= Date.now())) {
        const v = await leggiVoce(x.id);
        if (v) { voci.set(v.id, v); continue; }
      }
      // Senza chiave: scaduta, o di un'altra scheda aperta adesso (che la «tocca» ogni dieci minuti).
      if (mia || Date.now() - (x.tocco || 0) > 864e5) await butta(x.id);
    }
  })().catch(() => {}).then(() => { if (voci.size) { conversazioni = [...elenco(), ...conversazioni.filter((c) => !e(c.id))]; renderizzaConversazioni(true); } });
  if (canale) canale.onmessage = async ({ data }) => {
    if (!data?.id || inviandoOra && data.id === conversazioneAttivaId) return;
    const v = await leggiVoce(data.id);
    if (v) voci.set(v.id, v);
    else if (voci.delete(data.id)) { chatVia([data.id]); if (data.id === conversazioneAttivaId) await lascia({}); }
    conversazioni = [...elenco(), ...conversazioni.filter((c) => !e(c.id))];
    renderizzaConversazioni();
  };

  // ---- Aprirne una -------------------------------------------------------------------------------------------------------------
  const titoloDa = (t) => { const s = String(t || "").replace(/\s+/g, " ").trim(); return s.length > 48 ? s.slice(0, 47) + "…" : s || "Chat temporanea"; };
  const comeConv = (v) => ({ id: v.id, title: v.titolo || "Chat temporanea", updated_at: new Date(v.quando).toISOString(), created_at: new Date(v.creata).toISOString(),
    project_id: v.progetto || null, pinned: false, locked: false, protetta: false, nascosta: false, archived: false, temporanea: true, usata: !!v.usata });
  const elenco = () => [...voci.values()].sort((a, b) => b.quando - a.quando).map(comeConv);
  function nasce({ padre = "", titolo = "", progetto = "" } = {}) {
    const n = crypto.getRandomValues(new Uint8Array(16));
    const v = {
      id: "tmp-" + [...n].map((x) => x.toString(16).padStart(2, "0")).join(""), chiave: in64(crypto.getRandomValues(new Uint8Array(32))),
      durata: DURATE[leggi(localStorage, "jack-tmp-durata", "")] ? leggi(localStorage, "jack-tmp-durata", "") : "giorno",
      zero: !padre && !!leggi(localStorage, "jack-tmp-zero", false), padre, titolo, progetto, creata: Date.now(), messaggi: [], inVolo: 0,
      copia: APP_CODE ? (progetti.find((p) => p.id === progetto)?.copia ? "progetto" : "vuota") : "",
    };
    segnaTempo(v);
    scrivi(localStorage, "jack-tmp-usate", true);
    voci.set(v.id, v);
    conversazioni.unshift(comeConv(v));
    salva(v);
    return v;
  }
  const nuovaVuota = (v) => !!v && !v.messaggi.length && !v.padre && !inviandoOra;
  async function nuova() {
    if (APP_CODE) {
      const tasti = document.querySelectorAll("#btn-temporanea, #btn-temporanea-menu");
      tasti.forEach((b) => inCorso(b)); // per copiare un progetto grande ci vuole qualche secondo
      try { return await window.JackCode?.temporanea?.(); } finally { tasti.forEach((b) => inCorso(b, false)); }
    }
    if (!window.crypto?.subtle) return avviso("Su questo browser le chat temporanee non si possono aprire.");
    if (modoProtetto) await esciAreaProtetta({ naviga: false });
    const qui = voci.get(conversazioneAttivaId);
    if (nuovaVuota(qui)) return nuovaConversazione(qui.progetto || null); // premuta di nuovo: si torna a una chat normale
    const conv = conversazioni.find((c) => c.id === conversazioneAttivaId);
    const nostro = conv?.project_id && numMessaggi === 0 && progettiNormali().some((p) => p.id === conv.project_id) ? conv.project_id : "";
    mosseChat++;
    fermaLettura();
    if (inviandoOra) lasciaInvioInCorso?.();
    chiudiPaginaProgetti();
    scartaVuotaAttiva();
    await apriVuota({ progetto: nostro });
  }
  async function apriVuota(come) {
    if (inviandoOra) lasciaInvioInCorso?.();
    const v = nasce(come), seq = ++aperturaSeq;
    conversazioneAttivaId = v.id;
    numMessaggi = 0;
    if (isMobile()) chiudiSidebar();
    renderizzaConversazioni();
    await cambiaMessaggi(() => {});
    if (seq === aperturaSeq && !TASTIERA_TOUCH) inputEl.focus();
  }
  // Dove si va quando la chat aperta non c'e' piu'.
  async function lascia(v) {
    conversazioneAttivaId = null;
    numMessaggi = 0;
    if (v.padre && conversazioni.some((c) => c.id === v.padre)) return apriConversazione(v.padre);
    messaggiEl.replaceChildren();
    if (APP_CODE) return window.JackCode?.apriHome();
    return nuovaConversazione(null);
  }

  // ---- La parentesi privata: un pezzo di una chat normale che non resta ---------------------------------------------------------------
  const RE_PARENTESI = /^\W*(?:jack\W+)?(?:(?:questo|questa cosa|quello che (?:ti )?(?:dico|scrivo) (?:adesso|ora)|quanto segue)\W+)?(?:per favore\W+)?non (?:lo |la )?(?:ricordar(?:e|lo|la|ti|telo)|salvar(?:e|lo|la)|memorizzar(?:e|lo|la)|tener(?:e|lo) (?:a mente|in memoria))(?:\W+(?:questo|questa cosa|quello che (?:ti )?(?:dico|scrivo)(?: (?:adesso|ora))?))?(?=\W|$)|^\W*(?:jack\W+)?(?:please\W+)?(?:don'?t|do not) (?:remember|save|store) (?:this|what i(?: (?:say|write|tell you)|'m (?:about to say|telling you))(?: now| next)?)\b/i;
  // Solo se si parla di quello che si sta scrivendo: «non salvare questo file» e «non salvarlo in PDF» sono richieste normali.
  const chiede = (testo) => {
    const m = RE_PARENTESI.exec(testo);
    return !!m && /^\s*(?:$|[:;,.!\u2013\u2014-])/.test(testo.slice(m[0].length)) && /\b(?:quest[oa]|quello che|quanto segue|this|what i)\b|ricordar(?:lo|la|telo)$/i.test(m[0]);
  };
  const soloQuesto = (testo) => testo.replace(RE_PARENTESI, "").replace(/[\W_]+/g, "").length < 3;
  function vestiParentesi(righe) {
    const prima = document.createElement("div");
    prima.className = "tmp-prima";
    prima.inert = true;
    prima.append(...righe);
    const segna = document.createElement("div");
    segna.className = "tmp-divisorio";
    segna.innerHTML = `${IC_TMP}<span>Parentesi privata: da qui non si salva niente</span>`;
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = "Chiudi la parentesi";
    b.addEventListener("click", () => chiudi(conversazioneAttivaId));
    segna.append(b);
    messaggiEl.prepend(prima, segna);
  }
  function parentesi() {
    const conv = conversazioni.find((c) => c.id === conversazioneAttivaId);
    if (!conv || conv.temporanea || conv.protetta || APP_CODE || !numMessaggi || inviandoOra) return false;
    const v = nasce({ padre: conv.id, titolo: `Parentesi: ${conv.title || ""}`.slice(0, 80) });
    mosseChat++;
    aperturaSeq++;
    fermaLettura();
    const righe = [...messaggiEl.childNodes];
    conversazioneAttivaId = v.id;
    numMessaggi = 0;
    vestiParentesi(righe);
    window.togliProposteJack?.();
    aggiornaPulsantiRigenera();
    renderizzaConversazioni();
    Fondo.salta();
    if (!TASTIERA_TOUCH) inputEl.focus();
    return true;
  }
  // Riaperta (o ricaricata la pagina): sopra tornano i messaggi della chat in cui sta.
  async function ridisegnata(id) {
    const v = voci.get(id);
    if (!v?.padre || messaggiEl.querySelector(".tmp-divisorio")) return;
    const suoi = messaggiDallaCache(v.padre)?.messaggi || (await reteVera(`/api/conversations/${v.padre}/messages`).then((r) => (r.ok ? r.json() : {})).catch(() => ({}))).messages || [];
    if (conversazioneAttivaId !== id || messaggiEl.querySelector(".tmp-divisorio")) return;
    const miei = [...messaggiEl.childNodes];
    messaggiEl.replaceChildren();
    disegnaMessaggiInBlocco(suoi);
    vestiParentesi([...messaggiEl.childNodes]);
    messaggiEl.append(...miei);
    aggiornaPulsantiRigenera();
    Fondo.salta();
  }

  // ---- Tenere: tutto, una risposta, un file ------------------------------------------------------------------------------------------
  async function tieni(v, messaggi, { dove = "", titolo = "" } = {}) {
    await rimandaFile(v, messaggi).catch(() => {});
    const r = await api("/api/temporanee/tieni", { json: { messaggi: messaggi.map((m) => ({ role: m.role, content: m.content, extra: m.extra, created_at: m.created_at })), titolo, dove, progetto: v.progetto } });
    if (!r.ok) { avviso(await erroreDa(r)); return null; }
    const fatto = await r.json();
    if (fatto.file_persi) avviso(fatto.file_persi === 1 ? "Tenuta, ma un file non c'era più." : "Tenuta, ma alcuni file non c'erano più.");
    return fatto;
  }
  async function tieniTutta(id) {
    const v = voci.get(id);
    if (!v?.messaggi.length) return;
    if (v.inVolo) await allinea(v);
    const fatto = await tieni(v, v.messaggi, { dove: v.padre, titolo: v.titolo });
    if (!fatto) return;
    await butta(id, true, true, fatto.id);
    if (id === conversazioneAttivaId) conversazioneAttivaId = null;
    await caricaElencoConversazioni();
    await apriConversazione(fatto.id);
    if (!fatto.file_persi) avviso(v.padre ? "Fatto: la parentesi adesso fa parte della chat." : "Fatto: adesso è una chat normale, e resta.");
  }
  async function tieniPezzo(id, messaggio, che) {
    const v = voci.get(id);
    if (!v) return;
    const dove = v.tenuta && conversazioni.some((c) => c.id === v.tenuta) ? v.tenuta : v.padre;
    const fatto = await tieni(v, [messaggio], { dove, titolo: v.titolo });
    if (!fatto) return;
    v.tenuta = v.padre ? v.tenuta : fatto.id;
    v.tenuti = [...(v.tenuti || []), che];
    await salva(v);
    await caricaElencoConversazioni();
    renderizzaConversazioni();
    if (!fatto.file_persi) avviso(v.padre ? "Tenuta nella chat di prima." : "Tenuta in una chat normale: la trovi nel menu.");
  }
  // Sotto ogni risposta (chat-messaggi.js).
  function pulsanteTieni(riga, testo) {
    if (!e(conversazioneAttivaId)) return null;
    const id = conversazioneAttivaId;
    const b = creaPulsanteAzione(IC_TIENI, "Tieni questa risposta", async () => {
      inCorso(b);
      const v = voci.get(id), m = v?.messaggi[Number(riga.dataset.indice)];
      await tieniPezzo(id, m?.role === "assistant" ? m : { role: "assistant", content: testo }, "risposta");
      inCorso(b, false);
    });
    return b;
  }
  const IC_TIENI = svg('<path d="M19 21l-7-4.5L5 21V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/>');


  // ---- Jack Code: le modifiche della copia nel progetto vero ----------------------------------------------------------------------------
  const elencoFile = (nomi) => nomi.slice(0, 8).join("\n") + (nomi.length > 8 ? `\n+ ${nomi.length - 8}` : "");
  async function applica(id, tieniChat = false) {
    const v = voci.get(id), chiama = (altro) => api("/api/code/temporanea/applica", { json: { progetto: v.progetto, ...altro } });
    if (!v) return;
    if (v.inVolo) await allinea(v);
    let r = await chiama({ guarda: true });
    if (!r.ok) return avviso(await erroreDa(r), 8000);
    const c = await r.json(), tutti = [...c.nuovi, ...c.cambiati, ...c.tolti];
    if (!tutti.length && !tieniChat) return avviso("Nella copia non è cambiato niente.");
    if (c.conflitti.length) {
      const testo = `${elencoFile(c.conflitti)}\n\n${traduciFrase("Se vai avanti resta la versione della copia.")}`;
      if (!await chiediConferma({ titolo: "Questi file sono cambiati anche nel progetto", testo, ok: "Usa la copia" })) return;
    } else if (tutti.length && !await chiediConferma({ titolo: v.copia === "progetto" ? "Porto queste modifiche nel progetto?" : "Tengo questi file?", testo: elencoFile(tutti), ok: v.copia === "progetto" ? "Applica" : "Tieni" })) return;
    r = await chiama({ forza: c.conflitti.length > 0 });
    if (!r.ok) return avviso(await erroreDa(r), 8000);
    const fatto = await r.json(), aperta = id === conversazioneAttivaId;
    if (!fatto.applicato) return avviso("Il progetto è cambiato proprio adesso: riprova.");
    const conto = ricevuta(v);
    v.copia = ""; // da qui i file sono al loro posto: niente piu' da buttare
    v.progetto = fatto.progetto;
    if (tieniChat) {
      const tenuta = await tieni(v, v.messaggi, { titolo: v.titolo });
      if (!tenuta) return void salva(v);
      await butta(id, true, true, tenuta.id);
      if (aperta) conversazioneAttivaId = null;
      await caricaElencoConversazioni();
      await apriConversazione(tenuta.id);
      return avviso("Fatto: le modifiche sono nel progetto e la sessione resta.");
    }
    conto.resta.unshift(quanti(tutti.length, "1 file cambiato nel progetto", "{n} file cambiati nel progetto"));
    await butta(id);
    await caricaElencoConversazioni();
    if (aperta) await lascia(v); else renderizzaConversazioni();
    mostraRicevuta(conto);
  }

  // ---- Chiudere, con la ricevuta ---------------------------------------------------------------------------------------------------
  const quanti = (n, uno, tanti) => (n === 1 ? uno : tanti.replace("{n}", n));
  function ricevuta(v) {
    const via = [quanti(v.messaggi.length, "1 messaggio", "{n} messaggi")], nf = fileDella(v).length;
    if (nf) via.push(quanti(nf, "1 file", "{n} file"));
    if (v.copia === "progetto") via.push("La copia del progetto");
    const resta = v.messaggi.flatMap((m) => m.extra?.ricevute || []).map((r) => r?.testo).filter(Boolean);
    const tenuti = (v.tenuti || []).length;
    if (tenuti) resta.push(quanti(tenuti, "Una cosa che hai scelto di tenere", "{n} cose che hai scelto di tenere"));
    return { via, resta: [...new Set(resta)] };
  }
  function mostraRicevuta({ via, resta }) {
    const riga = (segnoSuo, t, classe) => `<li class="${classe}"><span aria-hidden="true">${segnoSuo}</span><span>${pulitoHtml(t)}</span></li>`;
    const ov = finestraApp(`<div class="tmp-ricevuta"><h3>Chat cancellata</h3>
      <ul>${via.map((t) => riga("✓", t, "via")).join("")}${riga("✓", "Nessun ricordo salvato", "via")}</ul>
      ${resta.length ? `<p>Resta quello che sta fuori da questa chat:</p><ul>${resta.slice(0, 12).map((t) => riga("•", t, "resta")).join("")}</ul>` : ""}
      <div class="pannello-conferma-azioni"><button type="button" class="btn-confermo">Va bene</button></div></div>`);
    ov.chiudi = () => chiudiFinestraApp(ov);
    ov.addEventListener("mousedown", (x) => { if (x.target === ov) ov.chiudi(); });
    ov.querySelector(".btn-confermo").addEventListener("click", ov.chiudi);
  }
  async function chiudi(id) {
    const v = voci.get(id);
    if (!v) return;
    const aperta = id === conversazioneAttivaId, conto = ricevuta(v);
    if (v.copia && v.messaggi.length && !await chiediConferma({ titolo: "Butto via tutto?", testo: v.copia === "progetto" ? "Le modifiche fatte qui si perdono. Il progetto vero resta com'è." : "I file creati qui si perdono.", ok: "Butta via", pericolo: true })) return;
    if (aperta && inviandoOra) lasciaInvioInCorso?.();
    await butta(id);
    if (aperta) await lascia(v);
    else renderizzaConversazioni();
    if (v.messaggi.length) mostraRicevuta(conto);
  }

  // ---- Quello che si vede ----------------------------------------------------------------------------------------------------------
  function cambiaDurata(v, d) {
    v.durata = d;
    v.scade = MILLI[d] ? Date.now() + MILLI[d] : 0;
    scrivi(localStorage, "jack-tmp-durata", d);
    salva(v);
    vesti();
    renderizzaConversazioni(true);
  }
  function cambiaZero(v, zero) {
    v.zero = zero;
    scrivi(localStorage, "jack-tmp-zero", zero);
    salva(v);
    vesti();
  }
  function menu(conv, x, y) {
    const v = voci.get(conv.id);
    if (!v) return;
    const voci_ = [];
    const copia = suaCopia(v);
    if (copia) {
      if (v.messaggi.length) voci_.push({ testo: copia.copia ? "Applica al progetto" : "Tieni i file", icona: IC.controlla, azione: () => applica(v.id) }, { testo: copia.copia ? "Applica e tieni la sessione" : "Tieni i file e la sessione", icona: IC_TIENI, azione: () => applica(v.id, true) });
    } else if (v.messaggi.length) voci_.push({ testo: v.padre ? "Tieni tutta la parentesi" : "Tieni tutta la chat", icona: IC_TIENI, azione: () => tieniTutta(v.id) });
    const file = v.messaggi.flatMap((m) => [...m.content.matchAll(/!\[([^\]]*)\]\((\/media\/[0-9a-f]{32}\.[a-z0-9]+)\)/gi)].map((f) => ({ marca: f[0], nome: f[1] || "File di Jack", role: m.role })));
    if (file.length) voci_.push({ testo: "Tieni un file", icona: IC.scarica, azione: () => mostraMenu(x, y, file.slice(-20).map((f) => ({ testo: f.nome, icona: IC.scarica, azione: () => tieniPezzo(v.id, { role: f.role, content: f.marca }, "file") })), { titolo: "Tieni un file" }) });
    voci_.push({ testo: "Quando sparisce", icona: IC_TMP, azione: () => mostraMenu(x, y, Object.entries(DURATE).map(([d, t]) => ({ testo: t, icona: d === v.durata ? IC.controlla : "", scelta: d === v.durata, azione: () => cambiaDurata(v, d) })), { titolo: "Quando sparisce" }) });
    if (!v.padre && !copia) voci_.push({ testo: v.zero ? "Usa quello che sai di me" : "Parti da zero", icona: IC.utente, azione: () => cambiaZero(v, !v.zero) });
    voci_.push({ separatore: true }, { testo: v.padre ? "Chiudi la parentesi" : copia ? "Butta via" : "Chiudi e cancella", icona: IC.cestino, pericolo: true, azione: () => chiudi(v.id) });
    mostraMenu(x, y, voci_, { titolo: conv.title, conv: conv.id });
  }

  const btn = document.getElementById("btn-temporanea"), pillola = document.getElementById("pill-temporanea");
  const benvenuto = document.querySelector(".benvenuto");
  const scelte = document.createElement("div");
  scelte.className = "tmp-scelte";
  scelte.hidden = true;
  const gruppo = (nome, opzioni, sceglie) => {
    const g = document.createElement("div");
    g.className = "tmp-gruppo";
    g.setAttribute("role", "group");
    g.setAttribute("aria-label", nome);
    for (const [k, t] of opzioni) {
      const b = document.createElement("button");
      b.type = "button";
      b.dataset.k = k;
      b.textContent = t;
      b.addEventListener("click", () => { const v = voci.get(conversazioneAttivaId); if (v) sceglie(v, k); });
      g.append(b);
    }
    return g;
  };
  const gDurata = gruppo("Quando sparisce", Object.entries(DURATE), cambiaDurata);
  const gZero = gruppo("Quello che Jack sa di te", [["", "Mi conosci"], ["1", "Parti da zero"]], (v, k) => cambiaZero(v, !!k));
  const spiega = document.createElement("p");
  scelte.innerHTML = "<h2>Chat temporanea</h2>";
  scelte.append(spiega, gDurata, gZero);
  benvenuto?.append(scelte);
  function vesti() {
    const v = voci.get(conversazioneAttivaId);
    document.body.classList.toggle("in-temporanea", !!v);
    const no = APP_CODE && !window.JackCode?.puoCopia?.(); // un computer che non sa ancora fare la copia
    const accesa = String(!APP_CODE && nuovaVuota(v));
    if (btn) { btn.hidden = APP_CODE; btn.setAttribute("aria-pressed", accesa); } // in Jack Code c'e' la casella «Temporanea»
    const nelMenu = document.getElementById("btn-temporanea-menu");
    if (nelMenu) { nelMenu.hidden = no; nelMenu.setAttribute("aria-pressed", accesa); }
    if (pillola) {
      pillola.hidden = !v;
      const t = v ? quantoResta(v) : "";
      if (v && pillola.lastElementChild.textContent !== t) pillola.lastElementChild.textContent = t;
    }
    scelte.hidden = !v;
    if (!v) return scrivi(sessionStorage, "jack-tmp-aperta", "");
    if (!RIQUADRO) scrivi(sessionStorage, "jack-tmp-aperta", v.id);
    const frase = v.copia ? (v.copia === "progetto" ? "Jack lavora su una copia: alla fine applichi le modifiche o butti via tutto." : "I file creati qui spariscono con la sessione, se non scegli di tenerli.") : v.zero ? "Resta solo su questo dispositivo. Jack non usa quello che sa di te." : "Resta solo su questo dispositivo. Jack ti conosce, ma non impara niente di nuovo.";
    if (spiega.textContent !== frase) spiega.textContent = frase;
    gZero.hidden = !!v.copia;
    for (const b of gDurata.children) b.setAttribute("aria-pressed", String(b.dataset.k === v.durata));
    for (const b of gZero.children) b.setAttribute("aria-pressed", String(!!b.dataset.k === v.zero));
  }
  btn?.addEventListener("click", nuova);
  // Col menu aperto l'intestazione non si vede: il tasto sta accanto a «Nuova chat» (finestre.js).
  function tastoMenu() {
    const b = btn.cloneNode(true);
    b.id = "btn-temporanea-menu";
    b.addEventListener("click", nuova);
    return b;
  }
  pillola?.addEventListener("click", () => {
    const conv = conversazioni.find((c) => c.id === conversazioneAttivaId), r = pillola.getBoundingClientRect();
    if (conv) menu(conv, r.left, r.bottom + 6);
  });
  const voceMenu = document.getElementById("piu-parentesi");
  voceMenu?.addEventListener("click", () => { document.getElementById("menu-piu").hidden = true; parentesi(); });
  document.getElementById("btn-allega")?.addEventListener("click", () => {
    const c = conversazioni.find((x) => x.id === conversazioneAttivaId);
    if (voceMenu) voceMenu.hidden = APP_CODE || !c || !!c.temporanea || !!c.protetta || !numMessaggi;
  }, true);

  window.svuotaTemporanee = () => { voci.clear(); chiaviPronte.clear(); };
  window.JackTemporanee = {
    e, nasce, apriVuota, icona: IC_TMP, pronte, elenco, tastoMenu, ricevi, menu, chiudi, nuova, vesti, parentesi, ridisegnata, pulsanteTieni, voci,
    indirizzo: (url) => indirizzi.get(url) || url,
    usata: (id) => { const v = voci.get(id); if (v) { v.usata = true; salva(v); } }, // usaSessione, in chat-messaggi.js
    resta: (id) => { const v = voci.get(id); return v ? quantoResta(v) : ""; },
    daRiaprire: () => { const id = leggi(sessionStorage, "jack-tmp-aperta", ""); return id && (leggi(sessionStorage, DI_QUI, {})[id] || leggi(localStorage, DEL_TEMPO, {})[id]) ? id : null; },
    // «Questo non ricordarlo: …» scritto in una chat normale. true: si e' aperta la parentesi e non c'e' altro da mandare.
    sente: (testo) => {
      if (!testo || !chiede(testo) || e(conversazioneAttivaId) || !parentesi()) return false;
      if (!soloQuesto(testo)) return false; // il messaggio parte, dentro la parentesi
      avviso("Da qui non salvo più niente. Quello che hai scritto prima resta nella chat.", 7000);
      return true;
    },
  };
})();
