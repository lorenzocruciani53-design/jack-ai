// Quando su questo dispositivo non c'e' piu' nessuno dentro (sei uscito, o qualcuno ti ha scollegato da lontano) restano
// solo le preferenze del dispositivo: aspetto, lingua, microfono, misure dei pannelli. Questo e' l'elenco di quello che
// RESTA, non di quello che se ne va: una cosa nuova salvata domani sparisce da sola, senza doversene ricordare qui.
// La chiamano la pagina di accesso (login.html), «Esci» (svuotaCacheJack, chat-messaggi.js) e, con «data-subito», la pagina di chi entra
// al posto di un altro che non era uscito (_al_posto_di, app/rotte_accesso.py).
(() => {
  "use strict";
  const RESTA = new Set([
    "jack_aspetto_v2", "jack_icona_app", "jack-lingua-app", "jack_sidebar", "jack_misure",
    "jack_code_pannello", "jack_code_viste", "jack_code_modo",
    // Non «jack_voce_chiama»: il microfono sempre in ascolto lo decide chi entra, non chi c'era prima.
    "jack_mic", "jack_voce_interrompi", "jack_voce_suggerito", "jack_voce_colori", "jack-interprete-lingue",
    "jack_notifiche", "jack_promemoria_telefono", "jack_notifiche_chieste", "jack_pausa",
    "jack-permesso-chiamate", "jack-permesso-blocco", "jack_app_nuova_rimandata",
    "jack_novita_viste", "jack_novita_vista",
    "jack_team_coda", // le schede del Team scritte senza rete: partono solo quando rientra chi le ha scritte (team-schede.js)
    "jack_entra_app", // l'accesso con Google cominciato nell'app: serve a finirlo (login.html)
  ]);
  const RESTA_CHI_COMINCIA = ["jack_code_largo_", "jack_code_sez_", "jack_gruppo_"];

  // I promemoria messi nella sveglia del telefono (avvisi.js) suonerebbero, col loro testo, anche dopo.
  function spegniSveglie() {
    const p = window.Capacitor?.isNativePlatform?.() && window.Capacitor.Plugins?.LocalNotifications;
    if (!p) return;
    const togli = (ids) => { if (ids.length) p.cancel({ notifications: ids.map((id) => ({ id })) })?.catch?.(() => {}); };
    try { togli(JSON.parse(localStorage.getItem("jack_promemoria_programmati") || "[]")); } catch { /* elenco rovinato: si chiede al telefono */ }
    try { p.getPending?.().then((r) => togli((r?.notifications || []).map((n) => n.id))).catch(() => {}); } catch { /* app vecchia */ }
  }

  // anche: altre cose da lasciare (la richiesta scritta sul sito, che la pagina di accesso deve ancora mostrare).
  window.pulisciDispositivo = (anche = []) => {
    spegniSveglie();
    try {
      for (const k of Object.keys(localStorage)) {
        if (/^jack/.test(k) && !RESTA.has(k) && !anche.includes(k) && !RESTA_CHI_COMINCIA.some((x) => k.startsWith(x))) localStorage.removeItem(k);
      }
      for (const k of Object.keys(sessionStorage)) if (/^jack/.test(k) && k !== "jack_apertura") sessionStorage.removeItem(k);
    } catch { /* memoria del browser spenta: non c'e' niente da togliere */ }
    try { window.svuotaTemporanee?.(); window.indexedDB?.deleteDatabase("jack-temporanee"); } catch { /* idem */ } // le chat temporanee (temporanee.js)
    try { window.caches?.delete("jack-saluti")?.catch?.(() => {}); } catch { /* idem */ } // le voci delle chiamate: c'e' il testo dei promemoria
    try { navigator.serviceWorker?.controller?.postMessage({ tipo: "dimentica" }); } catch { /* idem */ } // le pagine tenute pronte (sw.js)
  };
  if (document.currentScript?.hasAttribute("data-subito")) window.pulisciDispositivo(["jack_primo_lavoro"]);
})();
