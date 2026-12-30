// Notifiche di Jack, uguali ovunque: nell'app Android passano dal telefono
// (plugin LocalNotifications), nel browser dalle notifiche web.
(function () {
  const CH_RISPOSTE = "jack_notifiche";
  const CH_PROMEMORIA = "jack_promemoria_telefono";
  const CH_PROGRAMMATI = "jack_promemoria_programmati";
  const CH_VECCHIA = "jack_push_vecchia"; // l'indirizzo da sostituire: resta finche' il server non ha preso quello nuovo

  const nellApp = () => !!window.Capacitor?.isNativePlatform?.();
  const plugin = () => (nellApp() && window.Capacitor.isPluginAvailable?.("LocalNotifications")
    ? window.Capacitor.Plugins.LocalNotifications : null);

  // Jack.app sul Mac: la finestra non ha le notifiche del browser, le manda il programma (desktop/avvisi_mac.py).
  const nelMac = () => /Macintosh/.test(navigator.userAgent) && typeof window.pywebview?.api?.avvisi === "function";
  const mac = async (comando) => { try { return (await window.pywebview.api.avvisi(comando)) || {}; } catch { return {}; } };

  // "si" | "chiedi" | "bloccate" | "vecchia" (app da aggiornare) | "no" (non supportate)
  async function stato() {
    if (nellApp()) {
      if (!plugin()) return "vecchia";
      const { display } = await plugin().checkPermissions();
      return display === "granted" ? "si" : display === "denied" ? "bloccate" : "chiedi";
    }
    if (nelMac()) return (await mac({ fai: "stato" })).stato || "no";
    if (!("Notification" in window)) return "no";
    return Notification.permission === "granted" ? "si" : Notification.permission === "denied" ? "bloccate" : "chiedi";
  }

  async function chiedi() {
    const s = await stato();
    if (s !== "chiedi") return s === "si";
    if (plugin()) return (await plugin().requestPermissions()).display === "granted";
    if (nelMac()) return (await mac({ fai: "chiedi" })).stato === "si";
    return (await Notification.requestPermission()) === "granted";
  }

  // Sul Mac i promemoria arrivano dal server al programma, anche a finestra chiusa. fai: "stato", "accendi", "riprendi", "spegni".
  async function sulMac(fai) {
    const { pc_id = "" } = await mac({ fai: "stato" });
    const r = await fetch("/api/push/pc", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ pc_id, fai }) });
    const d = await r.json().catch(() => ({}));
    return { ok: r.ok, accese: !!d.accese, errore: d.error || "" };
  }

  // Android vuole un numero intero come identificativo.
  const numero = (testo) => [...String(testo)].reduce((n, c) => (Math.imul(n, 31) + c.charCodeAt(0)) | 0, 7) & 0x7fffffff;

  async function mostra(titolo, corpo) {
    if ((await stato()) !== "si") return false;
    try {
      if (plugin()) {
        await plugin().schedule({ notifications: [{ id: numero(titolo + Date.now()), title: titolo, body: corpo }] });
        return true;
      }
      if (nelMac()) return !!(await mac({ fai: "mostra", titolo, corpo })).ok;
      const opzioni = { body: corpo, icon: "/static/icons/jack-192.png" };
      // Sui browser del telefono funziona solo passando dal service worker.
      const reg = await navigator.serviceWorker?.getRegistration();
      if (reg) await reg.showNotification(titolo, opzioni);
      else new Notification(titolo, opzioni);
      return true;
    } catch {
      return false;
    }
  }

  // Nell'app: i promemoria vengono messi nella sveglia del telefono, cosi' suonano
  // anche con Jack chiuso.
  let inCorso = false;
  async function programma() {
    const p = plugin();
    if (!p || inCorso) return;
    inCorso = true;
    try {
      const vecchi = JSON.parse(localStorage.getItem(CH_PROGRAMMATI) || "[]");
      const attivo = localStorage.getItem(CH_PROMEMORIA) === "1" && (await stato()) === "si";
      let elenco = [];
      if (attivo) {
        const r = await fetch("/api/promemoria/futuri");
        if (!r.ok && r.status !== 401) return;
        elenco = r.ok ? (await r.json()).promemoria || [] : []; // accesso chiuso da lontano: si tolgono quelle gia' messe
      }
      if (vecchi.length) await p.cancel({ notifications: vecchi.map((id) => ({ id })) });
      const nuovi = elenco.map((x) => ({
        id: numero(x.id), title: "Promemoria", body: x.testo,
        schedule: { at: new Date(x.quando), allowWhileIdle: true },
      }));
      if (nuovi.length) await p.schedule({ notifications: nuovi });
      localStorage.setItem(CH_PROGRAMMATI, JSON.stringify(nuovi.map((n) => n.id)));
    } catch {
      /* si riprova alla prossima apertura */
    } finally {
      inCorso = false;
    }
  }

  // Il browser si e' iscritto con la chiave che il server ha adesso? (Se non la dice, si lascia com'e'.)
  function conChiave(sub, chiave) {
    const sua = sub.options?.applicationServerKey;
    if (!sua || !chiave) return true;
    return btoa(String.fromCharCode(...new Uint8Array(sua))).replaceAll("+", "-").replaceAll("/", "_").replace(/=+$/, "") === chiave;
  }

  // L'iscrizione di questo browser con la chiave del server. Finche' ce n'e' una fatta con un'altra chiave il browser non
  // ne accetta una nuova: prima si toglie quella.
  async function iscrivi(reg, chiave) {
    const gia = await reg.pushManager.getSubscription();
    if (gia && !conChiave(gia, chiave)) await gia.unsubscribe();
    const lettere = atob(chiave.replaceAll("-", "+").replaceAll("_", "/"));
    return reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: Uint8Array.from(lettere, (c) => c.charCodeAt(0)) });
  }

  // Le riaccende il server, ma solo se in questo browser le aveva accese chi e' dentro adesso: se no, falso.
  async function riaccendi(sub, vecchia) {
    const r = await fetch("/api/push/sottoscrivi", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...sub.toJSON(), riprendi: true, vecchia }),
    });
    if (!r.ok) throw new Error(`stato ${r.status}`);
    return (await r.json()).ok;
  }

  // Il server ha cambiato chiave, e con l'iscrizione di prima non arriva piu' niente: si rifa' da sola, senza chiedere.
  async function rifai(reg, chiave) {
    const sub = await reg.pushManager.getSubscription();
    if (sub && !conChiave(sub, chiave)) {
      if (!(await riaccendi(sub))) return; // di un'altra persona: le ritrova lei, quando rientra
      localStorage.setItem(CH_VECCHIA, sub.endpoint);
    }
    const vecchia = localStorage.getItem(CH_VECCHIA); // anche se l'altra volta ci si era fermati a meta' (Jack chiuso, niente rete)
    if (vecchia && await riaccendi(await iscrivi(reg, chiave), vecchia)) localStorage.removeItem(CH_VECCHIA); // se no e' di chi c'era prima
  }

  // Le notifiche valgono finche' vale l'accesso (app/push.py): uscendo, o chiudendo gli altri dispositivi, il server le
  // spegne. Quando qui rientra la stessa persona si riaccendono da sole; per un'altra il server dice di no.
  async function riprendi({ notifiche_qui: accese, notifiche_chiave: chiave } = { notifiche_qui: false }, alTocco = false) {
    if (document.documentElement.classList.contains("finestra")) return; // ci pensa la pagina principale
    try {
      if (nellApp()) {
        if (accese !== false) return;
        localStorage.removeItem("jack-token-app"); // se no l'app lo rimanda solo domani (app-nuova.js)
        await window.notificheAppJack?.();
        return;
      }
      if (nelMac()) {
        if (accese === false && (await stato()) === "si") await sulMac("riprendi");
        return;
      }
      if (!("Notification" in window) || Notification.permission !== "granted") return;
      const reg = await navigator.serviceWorker?.getRegistration();
      const sub = await reg?.pushManager?.getSubscription();
      if (reg && chiave && ((sub && !conChiave(sub, chiave)) || localStorage.getItem(CH_VECCHIA))) {
        const vai = () => rifai(reg, chiave);
        await (navigator.locks ? navigator.locks.request("jack-notifiche", vai) : vai()); // due schede aperte insieme: una alla volta
      } else if (sub && accese === false) await riaccendi(sub);
    } catch {
      // Senza rete, o un browser che per iscriversi vuole un tocco: si riprova al primo, e poi alla prossima apertura.
      if (!alTocco) window.addEventListener("click", () => riprendi({ notifiche_qui: accese, notifiche_chiave: chiave }, true), { once: true });
    }
  }
  window.addEventListener("jack-account", (e) => setTimeout(() => riprendi(e.detail || {}), 4000), { once: true });

  window.JackAvvisi = { nellApp, nelMac, sulMac, stato, chiedi, mostra, programma, riprendi, iscrivi, conChiave, CH_RISPOSTE, CH_PROMEMORIA, CH_VECCHIA };

  // Il service worker non c'entra con la pagina di accesso: si programma solo dentro Jack.
  if (nellApp()) {
    programma();
    document.addEventListener("visibilitychange", programma);
  }
})();
