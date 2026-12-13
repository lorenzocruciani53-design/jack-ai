// Dice cosa sta succedendo quando manca la rete o il server gratuito si sta svegliando.
(() => {
  const striscia = document.createElement("div");
  striscia.className = "striscia-rete";
  striscia.setAttribute("role", "status");
  striscia.hidden = true;
  document.body.appendChild(striscia);
  let inAttesa = 0;
  let lento = false;

  function aggiorna() {
    const testo = !navigator.onLine ? "Sei senza rete: Jack risponde quando torna." : lento ? "Sto svegliando Jack, un attimo…" : "";
    striscia.textContent = testo;
    striscia.hidden = !testo;
  }

  const vera = window.fetch.bind(window);
  window.fetch = (...argomenti) => {
    inAttesa++;
    // Il server gratuito dopo un po' si addormenta: la prima richiesta puo' metterci quasi un minuto.
    const timer = setTimeout(() => { lento = true; aggiorna(); }, 6000);
    return vera(...argomenti).finally(() => {
      clearTimeout(timer);
      if (--inAttesa === 0 || lento) lento = false;
      aggiorna();
    });
  };
  addEventListener("online", aggiorna);
  addEventListener("offline", aggiorna);
  aggiorna();
})();
