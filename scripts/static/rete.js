// Dice cosa sta succedendo quando manca la rete o il server gratuito si sta svegliando.
(() => {
  const striscia = document.createElement("div");
  striscia.className = "striscia-rete";
  striscia.setAttribute("role", "status");
  striscia.hidden = true;
  document.body.appendChild(striscia);
  let inAttesa = 0;
  let lento = false;
  let caricamenti = 0;

  function aggiorna() {
    const testo = !navigator.onLine ? "Sei senza rete: Jack risponde quando torna." : lento ? "Sto svegliando Jack, un attimo…" : "";
    striscia.textContent = testo;
    striscia.hidden = !testo;
  }

  // Byte da mandare con la richiesta (foto, video, file): con una rete lenta inviarli richiede tempo
  // e non vuol dire che il server dorme.
  function pesoInvio(opzioni) {
    const corpo = opzioni && opzioni.body;
    if (!corpo || typeof corpo === "string") return 0;
    try {
      if (corpo instanceof Blob) return corpo.size;
      if (corpo instanceof ArrayBuffer || ArrayBuffer.isView(corpo)) return corpo.byteLength;
      if (typeof FormData !== "undefined" && corpo instanceof FormData) {
        let tot = 0;
        for (const [, v] of corpo.entries()) if (v instanceof Blob) tot += v.size;
        return tot;
      }
    } catch { /* corpo particolare: come una richiesta normale */ }
    return 0;
  }

  const vera = window.fetch.bind(window);
  let controllo = null;
  function controllaSonno() {
    if (lento || controllo) return;
    const stop = new AbortController();
    const tempo = setTimeout(() => stop.abort(), 3000);
    controllo = vera("/salute", { cache: "no-store", signal: stop.signal })
      .then((r) => { if (!r.ok) throw new Error(); })
      .catch(() => { if (inAttesa > 0 && navigator.onLine) { lento = true; aggiorna(); } })
      .finally(() => { clearTimeout(tempo); controllo = null; });
  }
  window.fetch = (...argomenti) => {
    inAttesa++;
    // Il server gratuito dopo un po' si addormenta: la prima richiesta puo' metterci quasi un minuto.
    // Se la richiesta porta un file, il tempo per caricarlo non conta (anche lento, ~50 KB al secondo).
    const peso = pesoInvio(argomenti[1]) || (argomenti[0] instanceof Request && argomenti[0].body ? 1e6 : 0);
    // Mentre un file sale, anche le altre richieste rallentano (la rete e' occupata): niente «sveglia».
    if (peso) caricamenti++;
    // Una richiesta lenta non vuol dire che il server dorme: puo' essere Jack che lavora (una risposta lunga, il
    // PC che disegna). Prima si chiede al server «ci sei?»: se risponde subito e' sveglio, e niente striscia
    // (21/12: «Sto svegliando Jack» compariva mentre Jack rispondeva).
    const timer = setTimeout(() => { if (!caricamenti || peso) controllaSonno(); }, 6000 + Math.min(peso / 50, 30 * 60 * 1000));
    return vera(...argomenti).finally(() => {
      if (peso) caricamenti--;
      clearTimeout(timer);
      if (--inAttesa === 0 || lento) lento = false;
      aggiorna();
    });
  };
  // Anche i file mandati direttamente all'archivio (XMLHttpRequest, con la barra di avanzamento).
  const inviaXhr = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.send = function (corpo) {
    if (!pesoInvio({ body: corpo })) return inviaXhr.apply(this, arguments);
    caricamenti++;
    let finito = false;
    const fine = () => { if (!finito) { finito = true; caricamenti--; } };
    this.addEventListener("loadend", fine, { once: true });
    try { return inviaXhr.apply(this, arguments); } catch (err) { fine(); throw err; }
  };
  addEventListener("online", aggiorna);
  addEventListener("offline", aggiorna);
  aggiorna();
})();
