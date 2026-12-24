// A che punto e' ogni chat, a colpo d'occhio nel menu. Un segno solo, un piccolo sistema, che si trasforma:
//   lavora: una cometa gira attorno al nucleo, passandogli davanti e dietro;
//   finita: la cometa e' atterrata, resta un pianeta col suo anello finche' non apri la chat (da qualunque dispositivo);
//   serve:  l'orbita si alza in piedi e il pianeta bussa: Jack ha bisogno di te (attese.js).
// Col menu chiuso lo stesso segno sta sul pulsante che lo apre: dice la cosa piu' importante tra le altre chat.
// Chi lavora e chi ha finito lo dice il server (diretta.py). Si muovono solo trasformazioni: niente ricalcoli della pagina.
(() => {
  const lavora = new Set(), finite = new Set(), attese = new Map(); // attese: id della domanda -> chat
  const NOMI = { lavora: "Jack ci sta lavorando", finita: "Jack ha finito", serve: "Jack ha bisogno di te" };
  const LATO = 22, GIRO = 1900, CODA = 7;
  const INCLINA = (-24 * Math.PI) / 180, RX = 8.8, RY = 3.5;

  // Un giro in 24 punti: davanti al nucleo la cometa e' grande e accesa, dietro piccola e spenta. Cosi' l'orbita ha una profondita'.
  const giro = (scala, luce) => Array.from({ length: 25 }, (_, k) => {
    const t = (k / 24) * 2 * Math.PI, x = RX * Math.cos(t), y = RY * Math.sin(t), vicino = (Math.sin(t) + 1) / 2;
    const X = x * Math.cos(INCLINA) - y * Math.sin(INCLINA), Y = x * Math.sin(INCLINA) + y * Math.cos(INCLINA);
    return { transform: `translate(${X.toFixed(2)}px, ${Y.toFixed(2)}px) scale(${(scala * (0.68 + 0.42 * vicino)).toFixed(3)})`, opacity: (luce * (0.5 + 0.5 * vicino)).toFixed(3) };
  });
  const COMETA = Array.from({ length: CODA }, (_, i) => giro(1 - i * 0.1, i ? 0.72 - i * 0.1 : 1));

  const statoDi = (c) => {
    for (const chat of attese.values()) if (chat === c) return "serve";
    return lavora.has(c) ? "lavora" : finite.has(c) ? "finita" : "";
  };

  const arco = (davanti) => `<path d="M2.2 11a8.8 3.5 0 0 ${davanti ? 0 : 1} 17.6 0" transform="rotate(-24 11 11)"/>`;
  function crea() {
    const s = document.createElement("span");
    s.className = "sc";
    s.setAttribute("role", "img");
    s.innerHTML = `<svg viewBox="0 0 22 22" class="sc-dietro" aria-hidden="true">${arco(false)}</svg><b></b>` +
      `<svg viewBox="0 0 22 22" class="sc-davanti" aria-hidden="true">${arco(true)}</svg>${"<i></i>".repeat(CODA)}<u></u>`;
    return s;
  }
  // Il segno riparte sempre dallo stesso orologio: ridisegnando il menu la cometa non salta. Ogni chat e' a un punto suo.
  function gira(s, chiave) {
    if (s._gira || senzaMoto()) return;
    let seme = 0;
    for (const l of String(chiave)) seme = (seme * 31 + l.charCodeAt(0)) % GIRO;
    giraSeSiVede(s, [...s.querySelectorAll("i")].map((e, i) => {
      const a = e.animate?.(COMETA[i], { duration: GIRO, iterations: Infinity });
      if (a) a.startTime = a._da = i * 48 - seme;
      return a;
    }));
  }
  // Il menu entra scorrendo: le comete ripartono subito, non quando e' arrivato in fondo.
  const elenco = document.getElementById("sidebar");
  if (elenco) new MutationObserver(() => {
    if (!elenco.classList.contains("chiusa")) elenco.querySelectorAll(".sc").forEach(riprendiGiro);
  }).observe(elenco, { attributes: true, attributeFilter: ["class"] });
  function metti(s, stato, chiave) {
    const prima = s.dataset.stato || "";
    if (stato === prima) return;
    s.dataset.stato = stato;
    s.setAttribute("aria-label", NOMI[stato]);
    s.title = NOMI[stato];
    s.classList.toggle("sc-arriva", !!prima); // cambiato sotto i tuoi occhi: si vede il passaggio. Ridisegnato e basta: no
    if (stato === "lavora") return gira(s, chiave);
    smettiDiGirare(s);
  }

  // In una riga del menu (la chiama nodoConv, chat-menu.js) o dove dice `prima`.
  function segna(voce, chiave, stato, posa) {
    let s = voce.querySelector(":scope > .sc");
    if (!stato) { s?.remove(); voce.removeAttribute("data-stato-chat"); return; }
    if (!s) posa(s = crea());
    voce.dataset.statoChat = stato;
    metti(s, stato, chiave);
  }
  const riga = (voce, c) => segna(voce, c, statoDi(c),
    (s) => voce.insertBefore(s, voce.querySelector(":scope > :is(.code-quando, .azioni-conversazione)")));

  const piuImportante = (chat) => ["serve", "finita", "lavora"].find((q) => chat.some((c) => statoDi(c) === q)) || "";
  let inArrivo = 0;
  function aggiorna() {
    inArrivo ||= requestAnimationFrame(() => {
      inArrivo = 0;
      for (const v of document.querySelectorAll(".voce-conversazione[data-id]")) riga(v, v.dataset.id);
      const altre = conversazioni.filter((c) => !c.archived && c.id !== conversazioneAttivaId).map((c) => c.id);
      const menu = document.getElementById("btn-menu");
      if (menu) segna(menu, "menu", piuImportante(altre), (s) => menu.append(s));
    });
  }

  // --- L'hai vista: il segno sparisce, anche sugli altri dispositivi. Solo se la pagina e' davanti a qualcuno. ---
  const TELEFONO = !!window.matchMedia?.("(pointer: coarse)").matches;
  const cima = (() => { try { return window.parent.StatoChat ? window.parent : window; } catch { return window; } })();
  const davanti = () => !document.hidden && (TELEFONO || Date.now() - (cima.jackMosso || 0) < 60000);
  function vista(c = conversazioneAttivaId) {
    if (!c || !finite.has(c) || !davanti()) return;
    finite.delete(c);
    aggiorna();
    fetch("/api/chat/vista", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ c }) }).catch(() => {});
  }
  document.addEventListener("visibilitychange", () => vista());
  for (const t of ["pointerdown", "pointermove", "keydown", "wheel"]) addEventListener(t, () => { if (finite.size) vista(); }, { passive: true });

  // --- Dal server (diretta.js) e dalle schede (attese.js) ---
  function arriva(e) {
    switch (e.t) {
      case "pronto":
        for (const [mio, nuovi] of [[lavora, e.in_corso], [finite, e.finite]]) { mio.clear(); for (const c of nuovi || []) mio.add(c); }
        attese.clear();
        for (const a of e.attese || []) attese.set(a.id, a.c);
        break;
      case "inizio": case "lavora": lavora.add(e.c); finite.delete(e.c); break;
      case "fine": lavora.delete(e.c); if (e.nuova) finite.add(e.c); break;
      case "vista": finite.delete(e.c); break;
      case "attesa": attese.set(e.id, e.c); break;
      case "attesa-chiusa": attese.delete(e.id); break;
      default: return;
    }
    vista();
    aggiorna();
  }

  // Lo stesso segno in una scheda della chat (jackcode.js): «Jack ha bisogno di te».
  const segno = (stato) => { const s = crea(); metti(s, stato, stato); return s; };

  window.StatoChat = { arriva, riga, aggiorna, vista, segno, di: statoDi };
})();
