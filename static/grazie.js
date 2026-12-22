// «Grazie a te»: la schermata di chi si e' appena abbonato. La carica solo allora ritornoPagamento() (impostazioni.js).
// La classe «qz» le da' la base delle schermate intere (quiz.css) e il tasto Indietro (chat-avvio.js).
(() => {
  "use strict";
  const STILE = `dialog.grazie{--l:max(24px,50vw - 560px);--f:clamp(44px,min(8vw,13vh),104px);--v:-1;display:grid!important;grid-template-rows:1fr 1px 1fr;width:100%;height:100%;margin:0;border:0;border-radius:0;overflow:hidden auto;background:#1b1b1b;color:#ececec;color-scheme:dark;animation:gz-luce .25s}
dialog.grazie:not([open]){z-index:99999;opacity:0;pointer-events:none;transition:opacity .18s}
[dir=rtl] .grazie{--v:1}
.grazie p{margin:0;max-width:100%}
.grazie .gz-f{font-size:var(--f);font-weight:700;letter-spacing:-.05em;line-height:1;overflow-wrap:anywhere}
.gz-su{display:flex;flex-wrap:wrap;align-items:end;align-content:end;gap:12px 24px;padding:46px var(--l) calc(var(--f)*.16)}
.grazie .gz-tu{margin-inline-start:auto;margin-bottom:calc(26px - var(--f)*.16);font-size:.82em;font-weight:600}
.gz-linea{position:relative;z-index:1;background:linear-gradient(90deg,#0000,#ececec80 12% 88%,#0000)}
.gz-linea i{position:absolute;inset-inline-end:var(--l);top:-15.5px;width:32px;height:32px;border:1.5px solid #ecececc0;border-radius:50%}
.gz-linea i+i{margin-inline-end:7px;top:-8.5px;width:18px;height:18px;border:0;background:#fff;animation:gz-corre 1s .2s cubic-bezier(.2,.7,.2,1) backwards}
.gz-giu{position:relative;display:flex;flex-direction:column;padding:calc(var(--f)*.2) var(--l) calc(32px + env(safe-area-inset-bottom));background:linear-gradient(#131313,#161616 40%,#1b1b1b)}
.gz-giu:before{content:"";position:absolute;inset:0;background:linear-gradient(#f0aa6e33,#f0aa6e0d 34%,#0000 62%);animation:gz-luce .6s 1.2s backwards}
.gz-giu>*{position:relative}
.grazie .gz-g{overflow:hidden;margin:-.2em 0;line-height:1.2;color:#e39a6b}
.gz-g span{display:block;padding:.2em 0;animation:gz-sale .7s 1.3s cubic-bezier(.2,.8,.2,1) backwards}
.gz-fondo{display:flex;flex-wrap:wrap;align-items:end;justify-content:space-between;gap:22px 40px;margin-top:auto;padding-top:24px}
.gz-fondo p{flex:1 1 18em;max-width:27em;color:#a8a8a4}
.gz-fondo b{color:#ececec}
.gz-az{display:flex;flex-wrap:wrap;gap:10px}
.grazie button{padding:11px 22px;border:1px solid #4a4a48;border-radius:99px;background:none;color:#ececec;font:inherit;font-weight:600;cursor:pointer}
.grazie button:hover{opacity:.85}
.gz-az button:first-child{border-color:#fff;background:#fff;color:#1b1b1b}
.grazie .gz-x{position:absolute;top:calc(10px + env(safe-area-inset-top));inset-inline-end:10px;padding:13px;border:0;line-height:0}
@media(max-width:700px){dialog.grazie{--l:22px;--f:clamp(44px,14vw,64px)}.gz-az,.gz-az button{flex:1 0 100%}}
.gz-ferma,.gz-ferma *,.gz-ferma :before{animation:none!important}
@keyframes gz-luce{from{opacity:0}}
@keyframes gz-corre{from{transform:translateX(calc(var(--v)*(100vw - var(--l))))}}
@keyframes gz-sale{from{transform:translateY(100%)}}`;

  // ogni: "anno", "mese" o "" (non si sa). gratisFino: «10 gennaio», per chi e' ancora in prova.
  window.jackGrazie = ({ nome, piano, creato, ogni, gratisFino, lavoro, idea }) => {
    // Le stesse frasi del messaggio breve di ritornoPagamento().
    const rinnovo = gratisFino
      ? ogni === "anno" ? `Fino al ${gratisFino} è ancora gratis, poi si rinnova da solo ogni anno. Lo disdici quando vuoi.`
        : ogni === "mese" ? `Fino al ${gratisFino} è ancora gratis, poi si rinnova da solo ogni mese. Lo disdici quando vuoi.`
        : `Fino al ${gratisFino} è ancora gratis, poi si rinnova da solo. Lo disdici quando vuoi.`
      : ogni === "anno" ? "Si rinnova da solo ogni anno, e lo disdici quando vuoi."
        : ogni === "mese" ? "Si rinnova da solo ogni mese, e lo disdici quando vuoi."
        : "Si rinnova da solo, e lo disdici quando vuoi.";
    const dlg = document.createElement("dialog");
    dlg.classList.add("qz", "grazie");
    dlg.tabIndex = -1;
    dlg.setAttribute("aria-label", "Grazie a te.");
    dlg.setAttribute("aria-describedby", "gz-testo");
    dlg.innerHTML = `<style>${STILE}</style><div class="gz-su"><p class="gz-f">Tu vivi.</p><p class="gz-tu"></p></div><div class="gz-linea"><i></i><i></i></div>
      <div class="gz-giu"><p class="gz-f">Jack lavora.</p><p class="gz-f gz-g"><span>Grazie a te.</span></p>
      <div class="gz-fondo"><p id="gz-testo"><b><span data-no-traduci></span><span></span></b> <span>Jack non ha pubblicità: lo tieni acceso anche tu.</span> <span></span></p>
      <div class="gz-az"><button type="button">Dagli un lavoro</button><button type="button">Digli cosa manca</button></div></div></div>
      <button type="button" class="gz-x" aria-label="Chiudi"><svg viewBox="0 0 24 24" class="icona" aria-hidden="true"><path d="M5 5l14 14M19 5L5 19"/></svg></button>`;
    const pezzo = (dove) => dlg.querySelector(dove);
    if (nome) pezzo("[data-no-traduci]").textContent = nome + ", ";
    pezzo("b span+span").textContent = nome ? `da oggi hai ${piano}.` : `Da oggi hai ${piano}.`;
    // «dall'8» e «all'11 gennaio». Solo in italiano: le altre lingue traducono la frase scritta qui.
    const apostrofo = (f) => (window.LINGUA_APP === "it" ? f.replace(/l (?=(8|11) )/, "ll'") : f);
    pezzo("#gz-testo>span:last-child").textContent = apostrofo(rinnovo);
    const g = new Date(creato || NaN);
    const data = isNaN(g) ? "" : g.toLocaleDateString(window.LOCALE_APP || "it-IT", { day: "numeric", month: "long",
      year: g.getFullYear() === new Date().getFullYear() ? undefined : "numeric", timeZone: "Europe/Rome" });
    if (data) pezzo(".gz-tu").textContent = apostrofo(`Tu, dal ${data}`);

    // Un tocco, un tasto o le animazioni ridotte: si vede subito la fine.
    const ferma = () => dlg.classList.add("gz-ferma");
    if (document.documentElement.dataset.animazioni === "off" || matchMedia("(prefers-reduced-motion: reduce)").matches) ferma();
    dlg.addEventListener("pointerdown", ferma);
    dlg.addEventListener("keydown", (e) => { ferma(); e.stopPropagation(); }); // i tasti non arrivano alla pagina sotto
    dlg.addEventListener("close", () => setTimeout(() => dlg.remove(), 200));
    dlg.chiudi = () => dlg.close();
    dlg.querySelectorAll("button").forEach((b, i) => { b.onclick = () => { dlg.close(); [lavoro, idea][i]?.(); }; });
    document.body.append(dlg);
    dlg.showModal(); // chiudendola, il fuoco torna da solo dov'era
    dlg.focus();
  };
})();
