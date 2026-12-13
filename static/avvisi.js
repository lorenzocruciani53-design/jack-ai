// Notifiche di Jack, uguali ovunque: nell'app Android passano dal telefono
// (plugin LocalNotifications), nel browser dalle notifiche web.
(function () {
  const CH_RISPOSTE = "jack_notifiche";
  const CH_PROMEMORIA = "jack_promemoria_telefono";
  const CH_PROGRAMMATI = "jack_promemoria_programmati";

  const nellApp = () => !!window.Capacitor?.isNativePlatform?.();
  const plugin = () => (nellApp() && window.Capacitor.isPluginAvailable?.("LocalNotifications")
    ? window.Capacitor.Plugins.LocalNotifications : null);

  // "si" | "chiedi" | "bloccate" | "vecchia" (app da aggiornare) | "no" (non supportate)
  async function stato() {
    if (nellApp()) {
      if (!plugin()) return "vecchia";
      const { display } = await plugin().checkPermissions();
      return display === "granted" ? "si" : display === "denied" ? "bloccate" : "chiedi";
    }
    if (!("Notification" in window)) return "no";
    return Notification.permission === "granted" ? "si" : Notification.permission === "denied" ? "bloccate" : "chiedi";
  }

  async function chiedi() {
    const s = await stato();
    if (s !== "chiedi") return s === "si";
    if (plugin()) return (await plugin().requestPermissions()).display === "granted";
    return (await Notification.requestPermission()) === "granted";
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
        if (!r.ok) return;
        elenco = (await r.json()).promemoria || [];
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

  window.JackAvvisi = { nellApp, stato, chiedi, mostra, programma, CH_RISPOSTE, CH_PROMEMORIA };

  // Il service worker non c'entra con la pagina di accesso: si programma solo dentro Jack.
  if (nellApp()) {
    programma();
    document.addEventListener("visibilitychange", programma);
  }
})();
