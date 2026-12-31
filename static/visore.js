// Le foto e i video della chat a tutto schermo. Si scorrono col dito (o con le frecce), due dita o due tocchi ingrandiscono,
// verso il basso si chiude. Sotto, tre cose dette a parole: Salva, Condividi e, prima di mandarle, Togli.
// Quello che si apre: [{nome, url, tipo, qui, togli}]; «qui» e' quella toccata. Il PDF si apre da solo, col suo lettore.
const overlayMedia = document.getElementById("overlay-media");
const overlayMediaContenuto = document.getElementById("overlay-media-contenuto");
const visore = {
  conto: document.getElementById("overlay-media-conto"),
  salva: document.getElementById("overlay-media-salva"),
  condividi: document.getElementById("overlay-media-condividi"),
  togli: document.getElementById("overlay-media-togli"),
  apri: document.getElementById("overlay-media-apri"),
  prima: document.getElementById("overlay-media-prima"),
  dopo: document.getElementById("overlay-media-dopo"),
  voci: [], i: 0, nastro: null, zoom: null, prima_a_fuoco: null,
};

// Tutte le foto e i video della chat aperta, in ordine: da una si scorre alle altre.
function mediaDellaChat(toccato) {
  return [...messaggiEl.querySelectorAll("img[data-ingrandibile], .video-wrap > video")].map((e) => ({
    nome: e.alt || e.dataset.nome || "", url: e.getAttribute("src"), tipo: e.tagName === "VIDEO" ? "video" : "immagine", qui: e === toccato,
  }));
}

function apriOverlayMedia(nome, url, tipo, elenco) {
  visore.voci = elenco?.length ? [...elenco] : [{ nome, url, tipo, qui: true }];
  visore.i = Math.max(0, visore.voci.findIndex((v) => v.qui));
  visore.prima_a_fuoco = document.activeElement;
  overlayMediaContenuto.textContent = "";
  overlayMedia.classList.toggle("pdf", tipo === "pdf");
  overlayMedia.style.removeProperty("--via");
  overlayMedia.hidden = false;
  if (tipo === "pdf") {
    const iframe = document.createElement("iframe");
    iframe.src = url;
    overlayMediaContenuto.appendChild(iframe);
    visore.nastro = null;
  } else {
    visore.nastro = document.createElement("div");
    visore.nastro.className = "visore-nastro";
    visore.nastro.append(...visore.voci.map(() => Object.assign(document.createElement("div"), { className: "visore-foglio" })));
    overlayMediaContenuto.appendChild(visore.nastro);
    visore.nastro.scrollLeft = visore.i * visore.nastro.clientWidth;
    visore.nastro.addEventListener("scroll", scorsoVisore, { passive: true });
    gestiVisore(visore.nastro);
  }
  mostraVisore(true);
  overlayMedia.focus({ preventScroll: true }); // non sulla X: le compariva un cerchio blu attorno
}

function scorsoVisore() {
  const n = visore.nastro, i = n && n.clientWidth ? Math.round(n.scrollLeft / n.clientWidth) : visore.i;
  if (i === visore.i || !visore.voci[i]) return;
  visore.i = i;
  mostraVisore();
}
// Si riempiono solo quella che guardi e le due accanto: con cento foto nella chat la memoria resta poca.
function mostraVisore(appenaAperto) {
  const v = visore.voci[visore.i];
  if (!v) return chiudiOverlayMedia();
  azzeraZoom();
  [...(visore.nastro?.children || [])].forEach((foglio, k) => {
    if (Math.abs(k - visore.i) > 1) return void (foglio.firstChild && (foglio.textContent = ""));
    const video = foglio.querySelector("video");
    if (video && k !== visore.i) video.pause();
    if (foglio.firstChild) return;
    const x = visore.voci[k], e = document.createElement(x.tipo === "video" ? "video" : "img");
    if (x.tipo === "video") {
      e.controls = e.playsInline = true;
      e.preload = "metadata";
      if (k === visore.i && appenaAperto) e.autoplay = true;
    } else {
      e.decoding = "async";
      e.draggable = false;
      e.alt = "";
    }
    e.src = x.url;
    foglio.appendChild(e);
  });
  const tante = visore.voci.length > 1;
  visore.conto.textContent = tante ? `${visore.i + 1} di ${visore.voci.length}` : "";
  visore.prima.hidden = !tante || visore.i === 0;
  visore.dopo.hidden = !tante || visore.i === visore.voci.length - 1;
  visore.togli.hidden = !v.togli;
  const pdf = overlayMedia.classList.contains("pdf");
  visore.salva.hidden = pdf && nellAppAndroid(); // la galleria tiene foto e video
  visore.condividi.hidden = !nellAppAndroid() && !navigator.canShare;
  visore.apri.hidden = !pdf || nellAppAndroid(); // nell'app un'altra scheda non c'e'
}
function vaiVisore(passo) {
  const i = visore.i + passo;
  if (visore.nastro && visore.voci[i]) visore.nastro.scrollTo({ left: i * visore.nastro.clientWidth, behavior: "smooth" });
}
function chiudiOverlayMedia() {
  overlayMedia.hidden = true;
  overlayMediaContenuto.textContent = ""; // ferma i video e libera la memoria
  overlayMediaContenuto.style.transform = "";
  visore.nastro = null;
  visore.voci = [];
  visore.prima_a_fuoco?.focus?.({ preventScroll: true });
  visore.prima_a_fuoco = null;
}

// ---- i gesti
function azzeraZoom() {
  if (!visore.zoom) return;
  visore.zoom.foto.style.transform = "";
  visore.zoom = null;
  visore.nastro?.classList.remove("ingrandita");
}
function disegnaZoom() {
  const z = visore.zoom;
  if (z.scala <= 1.02) return azzeraZoom();
  const largo = Math.max(0, (z.foto.offsetWidth * z.scala - visore.nastro.clientWidth) / 2), alto = Math.max(0, (z.foto.offsetHeight * z.scala - visore.nastro.clientHeight) / 2);
  z.x = Math.min(largo, Math.max(-largo, z.x));
  z.y = Math.min(alto, Math.max(-alto, z.y));
  z.foto.style.transform = `translate3d(${z.x}px, ${z.y}px, 0) scale(${z.scala})`;
  visore.nastro.classList.add("ingrandita");
}
// Ingrandisce tenendo fermo il punto sotto le dita.
function ingrandisci(foto, scala, cx, cy) {
  const z = (visore.zoom ||= { foto, scala: 1, x: 0, y: 0 }), r = visore.nastro.getBoundingClientRect();
  const px = cx - r.left - r.width / 2, py = cy - r.top - r.height / 2, nuova = Math.min(5, Math.max(1, scala)), k = nuova / z.scala;
  z.x = px - (px - z.x) * k;
  z.y = py - (py - z.y) * k;
  z.scala = nuova;
  disegnaZoom();
}
function gestiVisore(nastro) {
  const dita = new Map();
  let fuoriDallaFoto = false, ultimoTocco = 0, dove = [0, 0], inizio = null, pizzico = 0;
  const foto = () => nastro.children[visore.i]?.querySelector("img");
  const distanza = () => { const [a, b] = [...dita.values()]; return Math.hypot(a[0] - b[0], a[1] - b[1]) || 1; };
  nastro.addEventListener("pointerdown", (e) => {
    if (e.pointerType === "mouse" && e.button) return;
    dita.set(e.pointerId, [e.clientX, e.clientY]);
    fuoriDallaFoto = false;
    inizio = dita.size === 1 ? { x: e.clientX, y: e.clientY, giu: 0, fuori: e.target.tagName !== "IMG" && e.target.tagName !== "VIDEO" } : null;
    if (dita.size === 2 && foto()) pizzico = distanza() / (visore.zoom?.scala || 1);
  });
  nastro.addEventListener("pointermove", (e) => {
    const era = dita.get(e.pointerId);
    if (!era) return;
    if (e.pointerType === "mouse" && !e.buttons) return void dita.delete(e.pointerId); // il tasto lasciato fuori dalla foto
    dita.set(e.pointerId, [e.clientX, e.clientY]);
    if (dita.size === 2 && foto()) {
      const [a, b] = [...dita.values()];
      return ingrandisci(foto(), distanza() / pizzico, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
    }
    if (visore.zoom) {
      visore.zoom.x += e.clientX - era[0];
      visore.zoom.y += e.clientY - era[1];
      return disegnaZoom();
    }
    if (!inizio || e.pointerType === "mouse" || e.target.tagName === "VIDEO") return;
    const giu = e.clientY - inizio.y;
    if (inizio.giu || (giu > 12 && giu > 1.5 * Math.abs(e.clientX - inizio.x))) {
      inizio.giu = Math.max(1, giu);
      overlayMediaContenuto.style.transform = `translate3d(0, ${inizio.giu}px, 0)`;
      overlayMedia.style.setProperty("--via", Math.min(1, inizio.giu / 400).toFixed(3));
    }
  });
  const su = (e) => {
    if (!dita.delete(e.pointerId)) return;
    const i = inizio, tocco = e.type === "pointerup" && i && Math.hypot(e.clientX - i.x, e.clientY - i.y) < 10;
    inizio = null;
    if (i?.giu) {
      if (e.type === "pointerup" && i.giu > 110) return chiudiOverlayMedia();
      overlayMediaContenuto.style.transform = "";
      overlayMedia.style.removeProperty("--via");
      return;
    }
    if (!tocco) return;
    if (i.fuori) return visore.zoom ? azzeraZoom() : void (fuoriDallaFoto = true);
    if (!foto()) return;
    const doppio = e.timeStamp - ultimoTocco < 320 && Math.hypot(e.clientX - dove[0], e.clientY - dove[1]) < 40;
    ultimoTocco = doppio ? 0 : e.timeStamp;
    dove = [e.clientX, e.clientY];
    if (doppio) visore.zoom ? azzeraZoom() : ingrandisci(foto(), 2.5, e.clientX, e.clientY);
  };
  nastro.addEventListener("pointerup", su);
  nastro.addEventListener("pointercancel", su);
  // Si chiude col clic, che arriva per ultimo: chiudendo prima, il clic cadeva sulla chat che c'e' sotto.
  nastro.addEventListener("click", () => { if (fuoriDallaFoto) chiudiOverlayMedia(); });
  nastro.addEventListener("wheel", (e) => {
    if (!e.ctrlKey || !foto()) return;
    e.preventDefault();
    ingrandisci(foto(), (visore.zoom?.scala || 1) * (e.deltaY < 0 ? 1.2 : 1 / 1.2), e.clientX, e.clientY);
  }, { passive: false });
}

// ---- salvare e condividere. Nell'app Android il browser non sa fare nessuna delle due: ci pensa l'app (IconaAppPlugin.java).
const nellAppAndroid = () => !!window.Capacitor?.isNativePlatform?.();
const TROPPO_PER_PAGINA = 20 * 1024 * 1024;
async function fileDi(v) {
  if (v.pronto) return v.pronto; // su iPhone, se prenderlo ci mette troppo, il telefono vuole un altro tocco: allora e' gia' qui
  const r = await fetch(v.url);
  if (!r.ok) throw new Error("media");
  const b = await r.blob(), est = (b.type.split("/")[1] || "jpg").replace("jpeg", "jpg").replace("quicktime", "mov").split(/[;+]/)[0];
  return v.pronto = new File([b], /\.\w{2,5}$/.test(v.nome) ? v.nome : `jack.${est}`, { type: b.type });
}
async function conLApp(comando, v) {
  const app = window.Capacitor.Plugins?.IconaApp;
  if (typeof app?.[comando] !== "function") return avviso("Per salvare e condividere da qui aggiorna l'app di Jack.", 6000);
  const dati = { nome: v.nome || "" };
  if (v.url.startsWith("/media/")) dati.percorso = v.url; // lo prende l'app da sola: la pagina non si ferma nemmeno con un video lungo
  else {
    const f = await fileDi(v);
    if (f.size > TROPPO_PER_PAGINA) return avviso("File troppo grande da salvare da qui.");
    dati.nome = f.name;
    dati.tipo = f.type;
    dati.dati = await new Promise((ok, no) => {
      const l = new FileReader();
      l.onload = () => ok(String(l.result).split(",")[1]);
      l.onerror = no;
      l.readAsDataURL(f);
    });
  }
  const fatto = await app[comando](dati);
  if (fatto?.salvato) avviso("Salvato nella galleria.");
}
async function conTasto(tasto, fai) {
  const v = visore.voci[visore.i];
  if (!v || tasto.disabled) return;
  tasto.disabled = true;
  tasto.classList.add("in-corso");
  try { await fai(v); } catch (e) {
    if (e?.name !== "AbortError") avviso("Qualcosa non ha funzionato, riprova.");
  }
  tasto.disabled = false;
  tasto.classList.remove("in-corso");
}
visore.salva.addEventListener("click", () => conTasto(visore.salva, async (v) => {
  if (nellAppAndroid()) return conLApp("salvaMedia", v);
  const a = document.createElement("a");
  a.href = v.url;
  a.download = v.nome || "";
  if (/^\/media\/r[bu]/.test(v.url)) a.target = "_blank"; // dall'archivio: arriva da un altro indirizzo, la chat resta dov'e'
  a.click();
}));
visore.condividi.addEventListener("click", () => conTasto(visore.condividi, async (v) => {
  if (nellAppAndroid()) return conLApp("condividiMedia", v);
  const f = await fileDi(v);
  if (navigator.canShare?.({ files: [f] })) return navigator.share({ files: [f] });
  avviso("Qualcosa non ha funzionato, riprova.");
}));
visore.togli.addEventListener("click", () => {
  const v = visore.voci[visore.i];
  if (!v?.togli) return;
  v.togli();
  visore.voci.splice(visore.i, 1);
  if (!visore.voci.length) return chiudiOverlayMedia();
  visore.nastro.children[visore.i].remove();
  visore.i = Math.min(visore.i, visore.voci.length - 1);
  visore.nastro.scrollLeft = visore.i * visore.nastro.clientWidth;
  mostraVisore();
});
visore.apri.addEventListener("click", () => window.open(visore.voci[visore.i]?.url, "_blank", "noopener,noreferrer"));
visore.prima.addEventListener("click", () => vaiVisore(-1));
visore.dopo.addEventListener("click", () => vaiVisore(1));
document.getElementById("overlay-media-chiudi").addEventListener("click", chiudiOverlayMedia);
document.addEventListener("keydown", (e) => {
  if (overlayMedia.hidden) return;
  if (e.key !== "Escape" && e.target.tagName === "VIDEO") return; // le frecce sono sue
  if (e.key === "Escape") chiudiOverlayMedia();
  else if (e.key === "ArrowLeft") vaiVisore(-1);
  else if (e.key === "ArrowRight") vaiVisore(1);
});
window.addEventListener("resize", () => {
  if (overlayMedia.hidden || !visore.nastro) return;
  azzeraZoom();
  visore.nastro.scrollLeft = visore.i * visore.nastro.clientWidth;
});
