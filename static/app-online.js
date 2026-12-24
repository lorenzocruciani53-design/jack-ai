// La cornice di un'app online (_cornice, app/rotte_code.py). Nei browser piu' recenti l'app non puo' aprire niente verso l'esterno, nemmeno un
// collegamento toccato (pubblicate.da_aprire): lo chiede qui, e si apre in una scheda nuova, come negli altri. Solo dopo un tocco, e solo
// indirizzi che anche una pagina qualsiasi potrebbe aprire.
(() => {
  "use strict";
  const app = document.querySelector("iframe");
  addEventListener("message", (e) => {
    const chiesto = e.source === app.contentWindow && e.data && e.data.apri;
    if (typeof chiesto !== "string" || chiesto.length > 8000 || !navigator.userActivation?.isActive) return;
    let u;
    try { u = new URL(chiesto); } catch { return; }
    if (!/^(?:https?|mailto|tel|sms|geo|whatsapp):$/.test(u.protocol)) return;
    // Un indirizzo di Jack aperto da qui sembrerebbe chiesto da Jack: solo le pagine che sono di tutti.
    if (u.origin === location.origin && !/^\/(?:app|s)\//.test(u.pathname) && u.pathname + u.search !== "/") return;
    const a = document.createElement("a");
    a.href = u.href;
    a.rel = "noopener noreferrer";
    if (u.protocol.startsWith("http")) a.target = "_blank"; // una mail o una telefonata: ci pensa il telefono, senza una scheda vuota
    a.click();
  });
})();
