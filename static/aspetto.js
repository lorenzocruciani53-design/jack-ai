// Gestione dell'aspetto (tema, colori, font, spaziatura, forma bolle).
// Impostazioni salvate nel browser (localStorage): ogni dispositivo può avere
// il suo aspetto. Caricato sia da login.html che da chat.html.

const CHIAVE_ASPETTO = "jack_aspetto";

// stile "gemini" (nome interno storico) = "arioso": niente bolla attorno alle risposte,
// tipografia piu' grande e gradiente sugli accenti. "classico" = bolle per tutti.
const TEMI_PRESET = {
  // La grafica di casa: notte con luci colorate che si muovono e pannelli di vetro (vedi style.css).
  aurora: { nome: "Aurora", sfondo: "#0b0d1a", accento: "#8b7bff", stile: "gemini" },
  gemini: { nome: "Chiaro", sfondo: "#fbfbfe", accento: "#4285F4", stile: "gemini" },
  oceano: { nome: "Azzurro", sfondo: "#f1f6f9", accento: "#0f7c9c", stile: "gemini" },
  natura: { nome: "Verde", sfondo: "#f3f6ef", accento: "#4f7a52" },
  lavanda: { nome: "Viola", sfondo: "#f6f4fb", accento: "#7c5cd6", stile: "gemini" },
  rosa: { nome: "Rosa", sfondo: "#fbf3f3", accento: "#c2577a" },
  caldo: { nome: "Arancione", sfondo: "#f7f4ee", accento: "#c2683d" },
  "gemini-scuro": { nome: "Scuro", sfondo: "#1a1b1e", accento: "#89a6ff", stile: "gemini" },
  inchiostro: { nome: "Nero", sfondo: "#000000", accento: "#8ab4ff", stile: "gemini" },
  mezzanotte: { nome: "Blu notte", sfondo: "#0f1623", accento: "#5aa9ff", stile: "gemini" },
  smeraldo: { nome: "Verde notte", sfondo: "#0f1a16", accento: "#3ecf8e", stile: "gemini" },
  scuro: { nome: "Marrone", sfondo: "#1e1c17", accento: "#d98a5e" },
};

const PREDEFINITI = {
  v: 3,
  preset: "aurora",
  sfondo: TEMI_PRESET.aurora.sfondo,
  accento: TEMI_PRESET.aurora.accento,
  stile: "gemini",
  grafica: "dinamica", // "dinamica" = luci che si muovono e vetro (style.css), "semplice" = solo i colori
  font: "moderno",
  dimensione: 15.5,
  densita: "comoda",
  forma: "arrotondate",
  fontRisposte: "uguale", // "uguale" = come il carattere dell'interfaccia
  larghezza: "media",
  animazioni: true,
};

const FONT_STACK = {
  moderno: '-apple-system, "Segoe UI", system-ui, sans-serif',
  elegante: 'Georgia, "Iowan Old Style", "Times New Roman", serif',
  leggibile: '"Trebuchet MS", Verdana, "Segoe UI", sans-serif',
  monospazio: 'ui-monospace, "Cascadia Code", Consolas, Menlo, monospace',
};

const LARGHEZZE = { stretta: "600px", media: "720px", ampia: "900px", piena: "1200px" };

const DENSITA_VALORI = {
  compatta: { righe: "10px", laterale: "16px", bolla: "7px 12px" },
  comoda: { righe: "18px", laterale: "24px", bolla: "10px 16px" },
  ampia: { righe: "26px", laterale: "32px", bolla: "13px 20px" },
};

const FORMA_VALORI = { arrotondate: "18px", squadrate: "6px" };

// --- Utilità colore ---

function hexToRgb(hex) {
  let h = hex.replace("#", "");
  if (h.length === 3) h = h.split("").map((c) => c + c).join("");
  const n = parseInt(h, 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

function rgbToHex([r, g, b]) {
  return (
    "#" +
    [r, g, b]
      .map((v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, "0"))
      .join("")
  );
}

function mix(hexA, hexB, t) {
  const a = hexToRgb(hexA);
  const b = hexToRgb(hexB);
  return rgbToHex(a.map((v, i) => v + (b[i] - v) * t));
}

function luminanza(hex) {
  const [r, g, b] = hexToRgb(hex).map((v) => {
    v /= 255;
    return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

// Testo/icona leggibili sopra uno sfondo colorato a piacere (es. il colore
// principale scelto dall'utente): sceglie bianco o quasi-nero in base al
// contrasto reale, invece di dare per scontato che vada sempre bene il bianco.
function testoLeggibileSu(hex) {
  return luminanza(hex) > 0.45 ? "#2b2820" : "#ffffff";
}

function derivaPalette(accento, sfondo) {
  const scuro = luminanza(sfondo) < 0.5;
  const testo = scuro ? "#f0ece2" : "#2b2820";
  return {
    bg: sfondo,
    bgCard: scuro ? mix(sfondo, "#ffffff", 0.12) : "#ffffff",
    testo,
    // 0.35 tiene il testo secondario sopra il contrasto 4.5:1 (con 0.45 era ~3.4:1, poco leggibile).
    muto: mix(testo, sfondo, 0.35),
    bordo: mix(sfondo, testo, 0.12),
    accento,
    accentoHover: scuro ? mix(accento, "#ffffff", 0.18) : mix(accento, "#000000", 0.18),
    accentoTesto: testoLeggibileSu(accento),
    bollaUtente: mix(accento, sfondo, 0.82),
  };
}

// Dispositivo vecchio o lento: pochi core, poca memoria, o "riduci movimento" attivo.
const DISPOSITIVO_LEGGERO = (() => {
  try {
    const core = navigator.hardwareConcurrency || 8;
    const memoria = navigator.deviceMemory || 8;
    const ridotto = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
    return ridotto || core <= 4 || memoria <= 3;
  } catch {
    return false;
  }
})();
window.JACK_DISPOSITIVO_LEGGERO = DISPOSITIVO_LEGGERO;
if (DISPOSITIVO_LEGGERO) document.documentElement.classList.add("leggero");

// --- Caricamento / salvataggio ---

const RE_HEX = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i;

function caricaAspetto() {
  let salvato;
  try {
    salvato = JSON.parse(localStorage.getItem(CHIAVE_ASPETTO) || "{}");
  } catch {
    salvato = {};
  }
  if (!salvato || typeof salvato !== "object") salvato = {};
  // Aspetti salvati prima che esistesse lo "stile": senza questo, il default "gemini"
  // toglieva le bolle anche a chi aveva scelto Caldo/Scuro/Chiaro/Natura.
  if (salvato.preset !== undefined && !salvato.stile) {
    salvato.stile = (TEMI_PRESET[salvato.preset] && TEMI_PRESET[salvato.preset].stile) || "classico";
  }
  // La grafica nuova si vede una volta su ogni dispositivo, anche dove era salvato un altro
  // tema; chi preferiva il suo lo rimette in Impostazioni → Aspetto.
  if (salvato.preset !== undefined && (salvato.v || 0) < 3) {
    salvato = { ...salvato, preset: "aurora", sfondo: PREDEFINITI.sfondo, accento: PREDEFINITI.accento, stile: "gemini" };
  }
  // Le risposte col carattere dell'interfaccia: chi preferisce quello elegante lo rimette da Aspetto.
  if (salvato.preset !== undefined && (salvato.v || 0) < 4) {
    if (salvato.preset === "aurora" && salvato.sfondo === "#0b0d1a") salvato.sfondo = PREDEFINITI.sfondo;
  }
  // Il carattere elegante delle risposte torna com'era (per poco era passato a quello dei menu).
  if (salvato.v === 4 && salvato.fontRisposte === "uguale") salvato.fontRisposte = "elegante";
  // Torna la grafica dinamica di prima (via quella sobria e il cielo): lo sfondo originale dell'Aurora.
  if (salvato.preset !== undefined && (salvato.v || 0) < 6) {
    if (salvato.sfondo === "#101117") salvato.sfondo = TEMI_PRESET.aurora.sfondo;
    salvato.grafica = "dinamica";
  }
  // Un solo carattere in tutta l'app: le risposte come l'interfaccia (quello elegante si rimette da Aspetto).
  if (salvato.preset !== undefined && (salvato.v || 0) < 7 && salvato.fontRisposte === "elegante") salvato.fontRisposte = "uguale";
  const a = { ...PREDEFINITI, ...salvato, v: 7 };
  if (a.grafica !== "semplice") a.grafica = "dinamica";
  // Valori corrotti (modificati a mano o da una versione vecchia) non devono rompere il CSS.
  if (!RE_HEX.test(a.accento) || !RE_HEX.test(a.sfondo)) {
    a.accento = PREDEFINITI.accento;
    a.sfondo = PREDEFINITI.sfondo;
    a.preset = PREDEFINITI.preset;
    a.stile = PREDEFINITI.stile;
  }
  const dim = Number(a.dimensione);
  a.dimensione = Number.isFinite(dim) ? Math.min(19, Math.max(13, dim)) : PREDEFINITI.dimensione;
  return a;
}

function salvaAspetto(impostazioni) {
  try {
    localStorage.setItem(CHIAVE_ASPETTO, JSON.stringify(impostazioni));
  } catch {
    /* navigazione privata o spazio pieno: l'aspetto vale comunque per questa sessione */
  }
}

function applicaAspetto(impostazioni) {
  const p = derivaPalette(impostazioni.accento, impostazioni.sfondo);
  const radice = document.documentElement.style;
  // Dice al browser se il tema è scuro o chiaro: evita che sovrapponga un suo stile
  // nativo scuro su pulsanti/campi che non segue i colori scelti qui.
  radice.setProperty("color-scheme", luminanza(impostazioni.sfondo) < 0.5 ? "dark" : "light");
  radice.setProperty("--bg", p.bg);
  // La barra in alto del telefono (iPhone, Android) prende il colore del tema, non sempre il crema.
  const barra = () => document.querySelector('meta[name="theme-color"]')?.setAttribute("content", p.bg);
  barra();
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", barra, { once: true });
  radice.setProperty("--bg-card", p.bgCard);
  radice.setProperty("--bg-input", p.bgCard);
  radice.setProperty("--testo", p.testo);
  radice.setProperty("--muto", p.muto);
  radice.setProperty("--bordo", p.bordo);
  radice.setProperty("--accento", p.accento);
  radice.setProperty("--accento-hover", p.accentoHover);
  radice.setProperty("--accento-testo", p.accentoTesto);
  radice.setProperty("--bolla-utente", p.bollaUtente);

  radice.setProperty("--font-corpo", FONT_STACK[impostazioni.font] || FONT_STACK.moderno);
  radice.setProperty("--dim-testo", `${impostazioni.dimensione}px`);
  const fontRisposte = FONT_STACK[impostazioni.fontRisposte];
  radice.setProperty("--font-risposte", fontRisposte || "var(--font-corpo)");
  radice.setProperty("--larghezza-chat", LARGHEZZE[impostazioni.larghezza] || LARGHEZZE.media);
  // Animazioni decise dal dispositivo, non dall'utente: piene sui telefoni recenti,
  // ridotte su quelli vecchi o lenti (e per chi ha chiesto meno movimento al sistema).
  document.documentElement.dataset.animazioni = DISPOSITIVO_LEGGERO ? "off" : "on";

  const d = DENSITA_VALORI[impostazioni.densita] || DENSITA_VALORI.comoda;
  radice.setProperty("--spazio-righe", d.righe);
  radice.setProperty("--spazio-laterale", d.laterale);
  radice.setProperty("--padding-bolla", d.bolla);

  radice.setProperty("--raggio-bolla", FORMA_VALORI[impostazioni.forma] || FORMA_VALORI.arrotondate);

  // Stile visivo globale (gemini / classico): condiziona la presenza delle bolle,
  // la tipografia dei messaggi e l'uso del gradiente sugli accenti.
  const presetScelto = TEMI_PRESET[impostazioni.preset];
  const stile = impostazioni.stile || (presetScelto && presetScelto.stile) || "classico";
  document.documentElement.dataset.stile = stile;
  const dinamica = impostazioni.grafica !== "semplice";
  document.documentElement.dataset.tema = dinamica ? "aurora" : "";
  coloriDinamici(dinamica ? impostazioni : null, p);
}

// --- Grafica dinamica coi colori scelti ---
// Con i colori originali dell'Aurora non tocca niente (valgono quelli scritti in style.css);
// con altri colori ricalcola luci, sfumature e pannelli partendo dal colore principale e dallo sfondo.
const VARIABILI_DINAMICHE = ["--au-card", "--au-testo", "--au-muto", "--au-bordo", "--au-hover", "--au-vetro", "--au-ombra", "--au-forza",
  "--au-sopra", "--au-anteprima", "--au-lato", "--au-casella", "--au1", "--au2", "--au3", "--gt1", "--gt2", "--gt3",
  "--lb1", "--lb2", "--lb3", "--lb4", "--bu1", "--bu2", "--ag", "--ag2", "--ag3", "--ag4", "--ag5"];

function rgbToHsl([r, g, b]) {
  r /= 255; g /= 255; b /= 255;
  const max = Math.max(r, g, b), min = Math.min(r, g, b), l = (max + min) / 2;
  if (max === min) return [0, 0, l];
  const d = max - min, s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
  const h = max === r ? (g - b) / d + (g < b ? 6 : 0) : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [h * 60, s, l];
}

// Una tinta vicina al colore principale, come "r, g, b" per le rgba() del CSS.
function tinta(h, s, l) {
  h = ((h % 360) + 360) % 360;
  const a = s * Math.min(l, 1 - l);
  const f = (n) => { const k = (n + h / 30) % 12; return l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)); };
  return [f(0), f(8), f(4)].map((v) => Math.round(v * 255)).join(", ");
}

function coloriDinamici(impostazioni, p) {
  const radice = document.documentElement.style;
  const originali = impostazioni && impostazioni.accento.toLowerCase() === TEMI_PRESET.aurora.accento && impostazioni.sfondo.toLowerCase() === TEMI_PRESET.aurora.sfondo;
  if (!impostazioni || originali) {
    for (const v of VARIABILI_DINAMICHE) radice.removeProperty(v);
    return;
  }
  const { accento, sfondo } = impostazioni;
  const chiaro = luminanza(sfondo) >= 0.5;
  // Il colore originale (#8b7bff) ha tinta 248: le altre luci stanno alla stessa distanza da quella scelta.
  const [h, sat] = rgbToHsl(hexToRgb(accento));
  const s = Math.max(0.35, sat);
  const imposta = (nome, valore) => radice.setProperty(nome, valore);
  imposta("--au1", tinta(h - 26, s, 0.68)); imposta("--au2", tinta(h + 18, s, 0.71)); imposta("--au3", tinta(h + 89, s, 0.72));
  // La bolla dei tuoi messaggi ha il testo bianco: i colori chiari (verde, giallo, azzurro) si scuriscono finché si legge.
  const perBianco = (hh, l) => {
    let c = tinta(hh, s, l);
    while (l > 0.25 && luminanza(rgbToHex(c.split(", ").map(Number))) > 0.24) c = tinta(hh, s, (l -= 0.03));
    return c;
  };
  imposta("--bu1", perBianco(h - 24, chiaro ? 0.58 : 0.65)); imposta("--bu2", perBianco(h + 15, chiaro ? 0.6 : 0.68));
  imposta("--lb1", tinta(h - 14, s, 0.62)); imposta("--lb2", tinta(h + 32, s, 0.65)); imposta("--lb3", tinta(h + 85, s, 0.65)); imposta("--lb4", tinta(h - 53, s, 0.5));
  const [r, g, b] = hexToRgb(accento);
  imposta("--ag", `${r}, ${g}, ${b}`);
  imposta("--ag2", hexToRgb(mix(accento, "#ffffff", 0.3)).join(", "));
  imposta("--ag3", tinta(h - 4, s, 0.7)); imposta("--ag4", tinta(h - 6, s, 0.67)); imposta("--ag5", tinta(h + 12, s, 0.7));
  if (chiaro) {
    imposta("--gt1", tinta(h - 28, s, 0.5)); imposta("--gt2", tinta(h + 19, s, 0.5)); imposta("--gt3", tinta(h + 89, s, 0.52));
    imposta("--au-card", "#ffffff"); imposta("--au-testo", p.testo); imposta("--au-muto", p.muto);
    imposta("--au-bordo", "rgba(20, 20, 60, 0.1)"); imposta("--au-hover", p.accentoHover);
    imposta("--au-vetro", "rgba(255, 255, 255, 0.62)"); imposta("--au-ombra", "0 10px 34px rgba(40, 40, 90, 0.1)");
    imposta("--au-forza", "0.55"); imposta("--au-sopra", "rgba(0, 0, 0, 0.05)");
    imposta("--au-anteprima", mix(sfondo, "#ffffff", 0.6)); imposta("--au-lato", mix(sfondo, "#ffffff", 0.5));
    imposta("--au-casella", "rgba(255, 255, 255, 0.94)");
  } else {
    imposta("--gt1", tinta(h - 28, s, 0.74)); imposta("--gt2", tinta(h + 19, s, 0.78)); imposta("--gt3", tinta(h + 89, s, 0.78));
    const card = mix(mix(sfondo, "#ffffff", 0.045), accento, 0.07);
    imposta("--au-card", card); imposta("--au-testo", mix("#f4f4f8", accento, 0.05));
    imposta("--au-muto", mix(mix("#f4f4f8", accento, 0.05), sfondo, 0.38));
    imposta("--au-bordo", "rgba(255, 255, 255, 0.11)"); imposta("--au-hover", mix(accento, "#ffffff", 0.2));
    imposta("--au-vetro", "rgba(255, 255, 255, 0.055)"); imposta("--au-ombra", "0 10px 34px rgba(0, 0, 0, 0.35)");
    imposta("--au-forza", "1"); imposta("--au-sopra", "rgba(255, 255, 255, 0.07)");
    imposta("--au-anteprima", mix(card, sfondo, 0.3)); imposta("--au-lato", mix(card, sfondo, 0.45));
    imposta("--au-casella", hexToRgb(card).join(", ").replace(/^(.*)$/, "rgba($1, 0.92)"));
  }
}

// Applica subito, appena il file è letto (prima ancora del resto della pagina).
applicaAspetto(caricaAspetto());

// Cambi il tema in una scheda: le altre schede di Jack aperte lo seguono subito.
window.addEventListener("storage", (e) => {
  if (e.key === CHIAVE_ASPETTO) {
    applicaAspetto(caricaAspetto());
    window.dispatchEvent(new Event("jack-aspetto-esterno"));
  }
});

// --- Icona dell'app (scheda del browser e schermata Home) ---------------------------------
// La scelta vive nelle preferenze dell'account; qui se ne tiene una copia per mostrarla
// subito, prima che arrivi la risposta del server.
const CHIAVE_ICONA = "jack_icona_app";
const ICONE_VALIDE = /^[a-z]{3,30}$/;

function applicaIconaApp(id) {
  const scelta = ICONE_VALIDE.test(id || "") ? id : "atomo";
  try { localStorage.setItem(CHIAVE_ICONA, scelta); } catch { /* modalita' privata */ }
  const predefinita = scelta === "atomo";
  const favicon = predefinita ? "/static/icons/jack-favicon.png" : `/static/icons/app/${scelta}-64.png`;
  const home = predefinita ? "/static/icons/jack-apple-180.png" : `/static/icons/app/${scelta}-180.png`;
  document.querySelectorAll('link[rel="icon"]').forEach((l) => { if (!l.href.includes(favicon)) l.href = favicon; });
  document.querySelectorAll('link[rel="apple-touch-icon"]').forEach((l) => { if (!l.href.includes(home)) l.href = home; });
  // App Android: l'icona sulla schermata Home cambia quando esci dall'app.
  try { window.Capacitor?.Plugins?.IconaApp?.imposta({ id: scelta }); } catch { /* app vecchia senza plugin */ }
}
window.applicaIconaApp = applicaIconaApp;

try {
  const salvata = localStorage.getItem(CHIAVE_ICONA);
  if (salvata && salvata !== "atomo") applicaIconaApp(salvata);
} catch { /* niente */ }
