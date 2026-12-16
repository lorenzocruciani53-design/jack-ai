// Atmosfera viva: dietro a Jack c'è il cielo vero di dove sei.
// - Sole e Luna sono dove stanno davvero (calcolati qui, con le formule astronomiche di Meeus):
//   la Luna ha la sua fase reale, con la parte illuminata girata verso il Sole; le eclissi di
//   Luna (che diventa rossa) e di Sole (il disco coperto, il cielo che si scurisce) compaiono
//   quando succedono davvero e da dove sei si vedono.
// - Il colore del cielo segue l'altezza del Sole: alba, giorno, tramonto, sera, notte.
// - Il meteo vero (Open-Meteo, gratuito) decide pioggia, diluvio, temporale con i lampi, neve
//   (anche quella già a terra), nebbia, nuvole, vento e gelo.
// - La neve si posa sui messaggi seguendone la forma (angoli arrotondati compresi): quando è
//   troppa scivola giù dai bordi; a terra si accumula e lo spazzaneve la porta nel cestino; con
//   le nevicate forti compare il pupazzo di neve. La pioggia lascia gocce che rotolano giù.
// - Le stagioni: fiori e petali in primavera, sabbia e granchio d'estate (lucciole la sera),
//   foglie che cadono e si ammucchiano d'autunno.
// - Le feste: Natale, Vigilia, Capodanno, Befana, San Valentino, Carnevale, Pasqua, Festa della
//   Repubblica, Ferragosto, Halloween, e le notti delle stelle cadenti.
// Due tele, un solo ciclo, ferme quando Jack non si vede: deve restare fluido su ogni dispositivo.
(() => {
  "use strict";

  const CHIAVE = "jack_atmosfera", CHIAVE_METEO = "jack_atmosfera_meteo", CHIAVE_POS = "jack_atmosfera_pos";
  const leggi = (k, d) => { try { const v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch { return d; } };
  const scrivi = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* memoria piena */ } };
  let scelte = { viva: true, posizione: false, prova: "auto", neveInverno: false, ...leggi(CHIAVE, {}) };
  if (!scelte.v2) { scelte.neveInverno = false; scelte.v2 = true; } // la neve «decorativa» ora si accende a mano: di base nevica solo se nevica davvero

  const radice = document.documentElement;
  const toccoSolo = matchMedia("(pointer: coarse)").matches;
  let TELEFONO = innerWidth <= 760 || (toccoSolo && Math.min(innerWidth, innerHeight) < 560);
  const pocoMoto = matchMedia("(prefers-reduced-motion: reduce)");
  const caso = (a, b) => a + Math.random() * (b - a);
  const scegli = (lista) => lista[Math.floor(Math.random() * lista.length)];
  const limita = (v, a, b) => (v < a ? a : v > b ? b : v);
  const RAD = Math.PI / 180, DEG = 180 / Math.PI;
  const norm = (a) => ((a % 360) + 360) % 360;
  const DUE_PI = Math.PI * 2;

  // ================================================================ astronomia
  function posSole(T) {
    const L0 = 280.46646 + 36000.76983 * T, M = 357.52911 + 35999.05029 * T, Mr = M * RAD;
    const C = (1.914602 - 0.004817 * T) * Math.sin(Mr) + (0.019993 - 0.000101 * T) * Math.sin(2 * Mr) + 0.000289 * Math.sin(3 * Mr);
    const e = 0.016708634 - 0.000042037 * T, v = (M + C) * RAD;
    const R = (1.000001018 * (1 - e * e)) / (1 + e * Math.cos(v));
    return { lon: norm(L0 + C - 0.00569 - 0.00478 * Math.sin((125.04 - 1934.136 * T) * RAD)), lat: 0, dist: R * 149597870.7 };
  }
  // Termini principali della teoria lunare (Meeus, cap. 47): errore di pochi primi d'arco.
  const LUNA_L = [
    [0, 0, 1, 0, 6288774, -20905355], [2, 0, -1, 0, 1274027, -3699111], [2, 0, 0, 0, 658314, -2955968], [0, 0, 2, 0, 213618, -569925],
    [0, 1, 0, 0, -185116, 48888], [0, 0, 0, 2, -114332, -3149], [2, 0, -2, 0, 58793, 246158], [2, -1, -1, 0, 57066, -152138],
    [2, 0, 1, 0, 53322, -170733], [2, -1, 0, 0, 45758, -204586], [0, 1, -1, 0, -40923, -129620], [1, 0, 0, 0, -34720, 108743],
    [0, 1, 1, 0, -30383, 104755], [2, 0, 0, -2, 15327, 10321], [0, 0, 1, 2, -12528, 0], [0, 0, 1, -2, 10980, 79661],
    [4, 0, -1, 0, 10675, -34782], [0, 0, 3, 0, 10034, -23210], [4, 0, -2, 0, 8548, -21636], [2, 1, -1, 0, -7888, 24208],
    [2, 1, 0, 0, -6766, 30824], [1, 0, -1, 0, -5163, -8379], [1, 1, 0, 0, 4987, -16675], [2, -1, 1, 0, 4036, -12831], [2, 0, 2, 0, 3994, -10445],
  ];
  const LUNA_B = [
    [0, 0, 0, 1, 5128122], [0, 0, 1, 1, 280602], [0, 0, 1, -1, 277693], [2, 0, 0, -1, 173237], [2, 0, -1, 1, 55413], [2, 0, -1, -1, 46271],
    [2, 0, 0, 1, 32573], [0, 0, 2, 1, 17198], [2, 0, 1, -1, 9266], [0, 0, 2, -1, 8822], [2, -1, 0, -1, 8216], [2, 0, -2, -1, 4324],
    [2, 0, 1, 1, 4200], [2, 1, 0, -1, -3359], [2, -1, -1, 1, 2463],
  ];
  function posLuna(T) {
    const Lp = norm(218.3164477 + 481267.88123421 * T), D = norm(297.8501921 + 445267.1114034 * T);
    const M = norm(357.5291092 + 35999.0502909 * T), Mp = norm(134.9633964 + 477198.8675055 * T), F = norm(93.272095 + 483202.0175233 * T);
    const E = 1 - 0.002516 * T;
    let sl = 0, sr = 0, sb = 0;
    for (const [d, m, mp, f, l, r] of LUNA_L) {
      const a = (d * D + m * M + mp * Mp + f * F) * RAD, k = m === 0 ? 1 : m === 1 || m === -1 ? E : E * E;
      sl += l * k * Math.sin(a); sr += r * k * Math.cos(a);
    }
    for (const [d, m, mp, f, b] of LUNA_B) {
      const k = m === 0 ? 1 : E;
      sb += b * k * Math.sin((d * D + m * M + mp * Mp + f * F) * RAD);
    }
    const A1 = (119.75 + 131.849 * T) * RAD, A2 = (53.09 + 479264.29 * T) * RAD, A3 = (313.45 + 481266.484 * T) * RAD;
    sl += 3958 * Math.sin(A1) + 1962 * Math.sin((Lp - F) * RAD) + 318 * Math.sin(A2);
    sb += -2235 * Math.sin(Lp * RAD) + 382 * Math.sin(A3) + 175 * Math.sin(A1 - F * RAD) + 175 * Math.sin(A1 + F * RAD) + 127 * Math.sin((Lp - Mp) * RAD) - 115 * Math.sin((Lp + Mp) * RAD);
    return { lon: norm(Lp + sl / 1e6), lat: sb / 1e6, dist: 385000.56 + sr / 1000 };
  }
  function equatoriale(p, T) {
    const eps = (23.439291 - 0.0130042 * T) * RAD, l = p.lon * RAD, b = p.lat * RAD;
    return {
      ra: Math.atan2(Math.sin(l) * Math.cos(eps) - Math.tan(b) * Math.sin(eps), Math.cos(l)),
      dec: Math.asin(Math.sin(b) * Math.cos(eps) + Math.cos(b) * Math.sin(eps) * Math.sin(l)),
      dist: p.dist,
    };
  }
  function topocentrica(q, H, fi) { // la Luna vista da dove sei, non dal centro della Terra
    const sp = 6378.14 / q.dist, cf = Math.cos(fi);
    const dA = Math.atan2(-cf * sp * Math.sin(H), Math.cos(q.dec) - cf * sp * Math.cos(H));
    return { ra: q.ra + dA, dec: Math.atan2((Math.sin(q.dec) - Math.sin(fi) * sp) * Math.cos(dA), Math.cos(q.dec) - cf * sp * Math.cos(H)), dist: q.dist };
  }
  function altaz(q, lst, fi) {
    const H = lst - q.ra;
    return {
      alt: Math.asin(Math.sin(fi) * Math.sin(q.dec) + Math.cos(fi) * Math.cos(q.dec) * Math.cos(H)),
      az: Math.atan2(Math.sin(H), Math.cos(H) * Math.sin(fi) - Math.tan(q.dec) * Math.cos(fi)) + Math.PI,
      q: Math.atan2(Math.sin(H), Math.tan(fi) * Math.cos(q.dec) - Math.sin(q.dec) * Math.cos(H)), // angolo parallattico
    };
  }
  const separa = (a, b) => Math.acos(limita(Math.sin(a.dec) * Math.sin(b.dec) + Math.cos(a.dec) * Math.cos(b.dec) * Math.cos(a.ra - b.ra), -1, 1));
  // Direzione sullo schermo (con lo zenit in alto) da un astro verso un altro punto del cielo.
  function direzione(da, verso, q) {
    const chi = Math.atan2(Math.cos(verso.dec) * Math.sin(verso.ra - da.ra), Math.sin(verso.dec) * Math.cos(da.dec) - Math.cos(verso.dec) * Math.sin(da.dec) * Math.cos(verso.ra - da.ra));
    const a = chi - q;
    return { x: -Math.sin(a), y: -Math.cos(a) };
  }
  function copertura(r1, r2, d) { // parte del disco 1 coperta dal disco 2
    if (d >= r1 + r2) return 0;
    if (d <= Math.abs(r2 - r1)) return Math.min(1, (r2 * r2) / (r1 * r1));
    const a = r1 * r1 * Math.acos((d * d + r1 * r1 - r2 * r2) / (2 * d * r1)) + r2 * r2 * Math.acos((d * d + r2 * r2 - r1 * r1) / (2 * d * r2))
      - 0.5 * Math.sqrt((-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2));
    return a / (Math.PI * r1 * r1);
  }
  // Dove disegnare un astro: guardi verso sud (verso nord sotto l'equatore), est a sinistra.
  function sulloSchermo(aa, lat) {
    let rel = aa.az - (lat >= 0 ? Math.PI : 0);
    rel = Math.atan2(Math.sin(rel), Math.cos(rel));
    return { x: 0.5 + (rel / Math.PI) * 0.62, y: 0.8 - (aa.alt / (Math.PI / 2)) * 0.72 };
  }

  function cielo(ms, lat, lon) {
    const J = ms / 864e5 + 2440587.5, T = (J - 2451545) / 36525, fi = lat * RAD;
    const lst = norm(280.46061837 + 360.98564736629 * (J - 2451545) + 0.000387933 * T * T + lon) * RAD;
    const ps = posSole(T), pl = posLuna(T);
    const se = equatoriale(ps, T), le = equatoriale(pl, T);
    const lt = topocentrica(le, lst - le.ra, fi);
    const aaS = altaz(se, lst, fi), aaL = altaz(lt, lst, fi);
    const au = ps.dist / 149597870.7, sS = 0.2666 / au, piS = 0.002443 / au;
    const piL = Math.asin(6378.14 / pl.dist) * DEG, sL = 0.272481 * piL;
    // fase della Luna
    const el = separa(se, le);
    const i = Math.atan2(ps.dist * Math.sin(el), pl.dist - ps.dist * Math.cos(el));
    const luna = { alt: aaL.alt, az: aaL.az, fraz: (1 + Math.cos(i)) / 2, crescente: norm(pl.lon - ps.lon) < 180, verso: direzione(lt, se, aaL.q), pos: sulloSchermo(aaL, lat), ombra: null, giro: aaL.q };
    // eclissi di Luna: l'ombra della Terra è nel punto opposto al Sole
    const anti = { ra: se.ra + Math.PI, dec: -se.dec };
    const dL = separa(le, anti) * DEG, ru = 1.02 * (piL - sS + piS), rp = 1.02 * (piL + sS + piS);
    const penombra = (rp + sL - dL) / (2 * sL);
    if (penombra > 0) {
      const v = direzione(le, anti, aaL.q);
      luna.ombra = { x: (v.x * dL) / sL, y: (v.y * dL) / sL, ru: ru / sL, rp: rp / sL, umbra: (ru + sL - dL) / (2 * sL), penombra };
    }
    // eclissi di Sole, vista da qui
    const sole = { alt: aaS.alt, az: aaS.az, pos: sulloSchermo(aaS, lat), eclissi: null };
    const dS = separa(lt, se) * DEG, rL = sL * 1.012;
    if (dS < sS + rL) {
      const v = direzione(se, lt, aaS.q);
      sole.eclissi = { x: (v.x * dS) / sS, y: (v.y * dS) / sS, r: rL / sS, coperto: copertura(sS, rL, dS) };
    }
    return { sole, luna };
  }

  // ================================================================ calendario
  function pasquaDi(y) {
    const a = y % 19, b = Math.floor(y / 100), c = y % 100, d = Math.floor(b / 4), e = b % 4, f = Math.floor((b + 8) / 25);
    const g = Math.floor((b - f + 1) / 3), h = (19 * a + b - d - g + 15) % 30, i = Math.floor(c / 4), k = c % 4;
    const l = (32 + 2 * e + 2 * i - h - k) % 7, m = Math.floor((a + 11 * h + 22 * l) / 451);
    return new Date(y, Math.floor((h + l - 7 * m + 114) / 31) - 1, ((h + l - 7 * m + 114) % 31) + 1);
  }
  function festeDi(d, italia) {
    const m = d.getMonth() + 1, g = d.getDate(), o = d.getHours(), f = new Set();
    const giorni = Math.round((new Date(d.getFullYear(), d.getMonth(), g) - pasquaDi(d.getFullYear())) / 864e5);
    if ((m === 12 && g >= 8) || (m === 1 && g <= 6)) f.add("natale");
    if (m === 12 && ((g === 24 && o >= 17) || g === 25)) f.add("slitta");
    if ((m === 12 && g === 31 && o >= 20) || (m === 1 && g === 1 && o < 3)) f.add("fuochi");
    if (m === 1 && ((g === 5 && o >= 16) || g === 6)) f.add("befana");
    if (m === 2 && g === 14) f.add("cuori");
    if (giorni >= -52 && giorni <= -47) f.add("carnevale");
    if (giorni === 0 || giorni === 1) f.add("pasqua");
    if (italia && m === 6 && g === 2 && o >= 10 && o < 19) f.add("frecce");
    if (m === 8 && g === 15 && o >= 20) f.add("fuochi");
    if ((m === 10 && g === 31 && o >= 16) || (m === 11 && g === 1 && o < 3)) f.add("halloween");
    return f;
  }
  // Notti delle stelle cadenti (sciami principali): quante in più se ne vedono.
  function sciameDi(d) {
    const m = d.getMonth() + 1, g = d.getDate();
    if (m === 8 && g >= 9 && g <= 14) return { nome: "le Perseidi (San Lorenzo)", volte: g >= 11 && g <= 13 ? 5 : 3 };
    if (m === 12 && g >= 12 && g <= 15) return { nome: "le Geminidi", volte: g === 13 || g === 14 ? 5 : 3 };
    if (m === 1 && g >= 2 && g <= 4) return { nome: "le Quadrantidi", volte: 3 };
    if (m === 4 && g >= 21 && g <= 23) return { nome: "le Liridi", volte: 2 };
    if (m === 11 && g >= 16 && g <= 18) return { nome: "le Leonidi", volte: 2 };
    return null;
  }

  // ================================================================ dove sei e che tempo fa
  const FUSI = {
    "Europe/Rome": [41.9, 12.5], "Europe/London": [51.5, -0.1], "Europe/Paris": [48.9, 2.35], "Europe/Berlin": [52.5, 13.4],
    "Europe/Madrid": [40.4, -3.7], "Europe/Zurich": [47.4, 8.5], "Europe/Vienna": [48.2, 16.4], "Europe/Athens": [38, 23.7],
    "Europe/Amsterdam": [52.4, 4.9], "Europe/Brussels": [50.8, 4.4], "Europe/Lisbon": [38.7, -9.1], "Europe/Warsaw": [52.2, 21],
    "America/New_York": [40.7, -74], "America/Chicago": [41.9, -87.6], "America/Los_Angeles": [34, -118.2], "America/Toronto": [43.7, -79.4],
    "America/Sao_Paulo": [-23.5, -46.6], "America/Argentina/Buenos_Aires": [-34.6, -58.4], "America/Mexico_City": [19.4, -99.1],
    "Asia/Tokyo": [35.7, 139.7], "Asia/Dubai": [25.2, 55.3], "Asia/Shanghai": [31.2, 121.5], "Asia/Kolkata": [19.1, 72.9],
    "Australia/Sydney": [-33.9, 151.2], "Africa/Cairo": [30, 31.2], "Africa/Johannesburg": [-26.2, 28],
  };
  const fuso = () => { try { return Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch { return ""; } };
  const posizione = () => (scelte.posizione && leggi(CHIAVE_POS, null)) || FUSI[fuso()] || [41.9, 12.5];

  const INTENSITA = {
    51: 0.18, 53: 0.28, 55: 0.38, 56: 0.3, 57: 0.45, 61: 0.42, 63: 0.66, 65: 1, 66: 0.42, 67: 0.8, 80: 0.48, 81: 0.72, 82: 1,
    71: 0.38, 73: 0.66, 75: 1, 77: 0.3, 85: 0.55, 86: 0.95, 95: 0.8, 96: 0.92, 99: 1,
  };
  function categoria(c) {
    if (c == null) return "sereno";
    if (c >= 95) return "temporale";
    if ((c >= 71 && c <= 77) || c === 85 || c === 86) return "neve";
    if ((c >= 51 && c <= 67) || (c >= 80 && c <= 82)) return "pioggia";
    if (c === 45 || c === 48) return "nebbia";
    return c >= 3 ? "coperto" : c >= 1 ? "nuvole" : "sereno";
  }

  // ================================================================ prove
  const PROVE = [
    ["auto", "Automatica: il cielo vero di adesso"], ["alba-inverno", "Alba d'inverno"], ["sera-neve", "Sera con la neve"],
    ["nevicata", "Nevicata forte (col pupazzo)"], ["notte-stelle", "Notte stellata"], ["luna-piena", "Luna piena"],
    ["eclissi-luna", "Eclissi di Luna"], ["eclissi-sole", "Eclissi di Sole"], ["pioggia", "Pioggia"], ["temporale", "Temporale, diluvio"],
    ["nebbia", "Nebbia"], ["primavera", "Primavera in fiore"], ["pasqua", "Pasqua"], ["estate", "Estate al mare"],
    ["estate-notte", "Notte d'estate"], ["autunno", "Tramonto d'autunno"], ["halloween", "Halloween"], ["natale", "Vigilia di Natale"],
    ["capodanno", "Capodanno"], ["carnevale", "Carnevale"], ["san-valentino", "San Valentino"],
  ];
  const SCENE_PROVA = {
    "alba-inverno": { fase: "alba", stagione: "inverno", meteo: "sereno", temperatura: -2 },
    "sera-neve": { fase: "sera", stagione: "inverno", meteo: "neve", intensita: 0.6, temperatura: -1 },
    nevicata: { fase: "giorno", stagione: "inverno", meteo: "neve", intensita: 1, nuvole: 0.9, temperatura: -3, neveAlSuolo: 12 },
    "notte-stelle": { fase: "notte", stagione: "primavera", meteo: "sereno", calma: true, luna: { fraz: 0.22, crescente: true } },
    "luna-piena": { fase: "notte", stagione: "autunno", meteo: "sereno", calma: true, luna: { fraz: 1, crescente: true } },
    "eclissi-luna": { fase: "notte", stagione: "estate", meteo: "sereno", calma: true, luna: { fraz: 1, crescente: true, ombra: { x: 0.35, y: -0.25, ru: 2.6, rp: 4.4, umbra: 1.1, penombra: 2 } } },
    "eclissi-sole": { fase: "giorno", stagione: "estate", meteo: "sereno", calma: true, sole: { eclissi: { x: 0.12, y: -0.08, r: 1.03, coperto: 0.93 } } },
    pioggia: { fase: "giorno", stagione: "autunno", meteo: "pioggia", intensita: 0.6, nuvole: 0.95, temperatura: 11 },
    temporale: { fase: "sera", stagione: "estate", meteo: "temporale", intensita: 1, nuvole: 1, temperatura: 19 },
    nebbia: { fase: "alba", stagione: "autunno", meteo: "nebbia", nuvole: 0.7, temperatura: 6 },
    primavera: { fase: "giorno", stagione: "primavera", meteo: "nuvole", nuvole: 0.3, temperatura: 18 },
    pasqua: { fase: "giorno", stagione: "primavera", meteo: "sereno", feste: ["pasqua"], temperatura: 19 },
    estate: { fase: "giorno", stagione: "estate", meteo: "sereno", temperatura: 31 },
    "estate-notte": { fase: "notte", stagione: "estate", meteo: "sereno", temperatura: 24, luna: { fraz: 0.6, crescente: false } },
    autunno: { fase: "tramonto", stagione: "autunno", meteo: "nuvole", nuvole: 0.5, temperatura: 12 },
    halloween: { fase: "sera", stagione: "autunno", meteo: "sereno", feste: ["halloween"], temperatura: 10, luna: { fraz: 0.97, crescente: true } },
    natale: { fase: "sera", stagione: "inverno", meteo: "neve", intensita: 0.45, feste: ["natale", "slitta"], temperatura: -1, luna: { fraz: 0.8, crescente: true } },
    capodanno: { fase: "notte", stagione: "inverno", meteo: "sereno", feste: ["natale", "fuochi"], temperatura: 2, calma: true },
    carnevale: { fase: "giorno", stagione: "inverno", meteo: "sereno", feste: ["carnevale"], temperatura: 9, calma: true },
    "san-valentino": { fase: "tramonto", stagione: "inverno", meteo: "sereno", feste: ["cuori"], temperatura: 8, calma: true },
  };

  let meteo = leggi(CHIAVE_METEO, null);
  const FASI_BUIE = new Set(["sera", "notte"]);

  function scena() {
    const adesso = new Date(), [lat, lon] = posizione();
    const prova = SCENE_PROVA[scelte.prova];
    if (prova) {
      const buio = FASI_BUIE.has(prova.fase);
      const s = {
        prova: true, fase: prova.fase, stagione: prova.stagione, meteo: prova.meteo, intensita: prova.intensita || 0,
        nuvole: prova.nuvole ?? { coperto: 0.95, pioggia: 0.95, temporale: 1, neve: 0.85, nebbia: 0.6, nuvole: 0.4 }[prova.meteo] ?? 0,
        temperatura: prova.temperatura ?? 10, vento: 12, feste: new Set(prova.feste || []), sciame: null,
        neveAlSuolo: prova.neveAlSuolo || 0, pioggiaRecente: 0, calma: !!prova.calma, lat,
        sole: prova.fase === "giorno" || prova.fase === "tramonto" || prova.fase === "alba"
          ? { pos: { x: prova.fase === "giorno" ? 0.74 : 0.82, y: prova.fase === "giorno" ? 0.2 : 0.7 }, alt: prova.fase === "giorno" ? 0.7 : 0.02, eclissi: prova.sole ? prova.sole.eclissi : null } : null,
        luna: buio || prova.luna ? { pos: { x: 0.8, y: 0.17 }, alt: 0.7, fraz: 0.55, crescente: true, ombra: null, ...(prova.luna || {}) } : null,
        stelle: buio ? 1 : prova.fase === "alba" ? 0.25 : 0,
      };
      if (s.luna) s.luna.verso = s.luna.fraz >= 1 ? { x: 0, y: -1 } : { x: s.luna.crescente ? 0.94 : -0.94, y: 0.34 };
      return s;
    }
    const astro = cielo(adesso.getTime(), lat, lon);
    const altS = astro.sole.alt * DEG, mattina = astro.sole.az < Math.PI, ora = adesso.getHours();
    let fase;
    if (altS >= 6) fase = "giorno";
    else if (altS >= -6) fase = mattina ? "alba" : "tramonto";
    else if (altS >= -12) fase = mattina ? "alba" : "sera";
    else fase = ora >= 12 && ora < 23 ? "sera" : "notte";
    const cat = categoria(meteo && meteo.codice);
    const nuvole = meteo && meteo.nuvole != null ? meteo.nuvole / 100 : 0;
    let vento = Math.min(55, ((meteo && meteo.vento) || 6) * 1.3);
    if (meteo && meteo.direzione != null) vento *= Math.sin(meteo.direzione * RAD) >= 0 ? (lat >= 0 ? 1 : -1) : lat >= 0 ? -1 : 1;
    const lunaSu = astro.luna.alt > 0;
    const lucenaLuna = lunaSu ? astro.luna.fraz : 0;
    return {
      prova: false, fase, stagione: stagioneDi(adesso, lat), meteo: cat, intensita: (meteo && INTENSITA[meteo.codice]) || 0,
      nuvole, temperatura: meteo ? meteo.temperatura : null, vento, feste: festeDi(adesso, fuso() === "Europe/Rome"), sciame: sciameDi(adesso),
      neveAlSuolo: (meteo && meteo.neveAlSuolo) || 0, pioggiaRecente: (meteo && meteo.pioggiaRecente) || 0, calma: false, lat,
      sole: astro.sole.alt > -0.02 ? astro.sole : null,
      luna: lunaSu ? astro.luna : null,
      stelle: limita((-altS - 6) / 10, 0, 1) * (1 - 0.55 * lucenaLuna),
      astro,
    };
  }
  function stagioneDi(adesso, lat) {
    const m = (adesso.getMonth() + (lat < 0 ? 6 : 0)) % 12;
    return ["inverno", "inverno", "primavera", "primavera", "primavera", "estate", "estate", "estate", "autunno", "autunno", "autunno", "inverno"][m];
  }

  function effetti(s) {
    const buio = FASI_BUIE.has(s.fase), bagnato = s.meteo === "pioggia" || s.meteo === "temporale";
    const e = {
      neve: 0, pioggia: 0, lampi: false, petali: 0, foglie: 0, lucciole: false, nebbia: s.meteo === "nebbia",
      suolo: null, pozzanghere: false, pupazzo: false, gelo: s.temperatura != null && s.temperatura <= 0.5,
      nuvole: Math.max(s.nuvole, { pioggia: 0.85, temporale: 1, neve: 0.75, nebbia: 0.4 }[s.meteo] || 0),
      vento: s.vento, f: s.feste,
    };
    if (s.meteo === "neve") e.neve = Math.max(0.25, s.intensita) * (buio ? 1.1 : 1);
    else if (bagnato) { e.pioggia = Math.max(0.25, s.intensita); e.lampi = s.meteo === "temporale"; }
    else if (!s.calma && s.stagione === "inverno" && scelte.neveInverno && (s.temperatura == null || s.temperatura <= 9)) e.neve = buio ? 0.3 : 0.14;
    if (!bagnato && !s.calma) {
      if (s.stagione === "primavera") e.petali = buio ? 0.35 : 1;
      if (s.stagione === "autunno") e.foglie = 1 + Math.abs(s.vento) / 25;
      if (s.stagione === "estate" && buio) e.lucciole = true;
    }
    if (e.neve > 0 || s.neveAlSuolo > 0.5) e.suolo = "neve";
    else if (s.stagione === "estate") e.suolo = "sabbia";
    else if (s.stagione === "primavera" || s.feste.has("pasqua")) e.suolo = "erba";
    if (e.suolo !== "neve" && (bagnato || s.pioggiaRecente > 0.2)) e.pozzanghere = true;
    e.pupazzo = e.suolo === "neve" && (s.intensita >= 0.6 || s.neveAlSuolo >= 4);
    e.stelle = s.stelle * (1 - Math.min(1, e.nuvole) * 0.92);
    return e;
  }

  // ================================================================ tele e immagini pronte
  const dietro = document.createElement("canvas"), davanti = document.createElement("canvas");
  dietro.id = "cielo-dietro"; davanti.id = "cielo-davanti";
  for (const c of [dietro, davanti]) c.setAttribute("aria-hidden", "true");
  const cd = dietro.getContext("2d"), cv = davanti.getContext("2d");
  let L = innerWidth, A = innerHeight, SC = 1;
  let S = { fase: "giorno", feste: new Set(), stagione: "inverno" }, E = effetti({ ...S, meteo: "sereno", nuvole: 0, vento: 6, stelle: 0, neveAlSuolo: 0, temperatura: 10 });

  const sprite = (w, h, disegna) => { const c = document.createElement("canvas"); c.width = w; c.height = h; disegna(c.getContext("2d"), w, h); return c; };
  const alone = (rgb, forza = 1) => sprite(64, 64, (g) => {
    const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    r.addColorStop(0, `rgba(${rgb},${forza})`); r.addColorStop(0.3, `rgba(${rgb},${0.4 * forza})`); r.addColorStop(1, `rgba(${rgb},0)`);
    g.fillStyle = r; g.fillRect(0, 0, 64, 64);
  });
  const BAGLIORE = alone("210,255,140"), BAGLIORE_CALDO = alone("255,190,90"), LUCI = ["255,70,70", "255,205,80", "90,230,120", "110,170,255", "255,140,220", "255,240,220"].map((c) => alone(c));
  const STELLA = alone("255,255,255");
  const FIOCCO = sprite(48, 48, (g) => {
    const r = g.createRadialGradient(24, 24, 0, 24, 24, 24);
    r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(0.28, "rgba(255,255,255,.92)"); r.addColorStop(0.55, "rgba(245,248,255,.38)"); r.addColorStop(1, "rgba(240,245,255,0)");
    g.fillStyle = r; g.fillRect(0, 0, 48, 48);
  });
  const GRANA = sprite(128, 128, (g) => { // grana finissima: niente gradini nelle sfumature
    const img = g.createImageData(128, 128);
    for (let k = 0; k < img.data.length; k += 4) { const v = Math.random() * 255; img.data[k] = img.data[k + 1] = img.data[k + 2] = v; img.data[k + 3] = 255; }
    g.putImageData(img, 0, 0);
  });
  let motivoGrana = null;

  // ---------------------------------------------------------------- nuvole e nebbia vere
  // Rumore frattale (quello dei programmi di grafica per le nuvole): bordi sfrangiati, pieni e
  // vuoti naturali, mai due uguali, niente rettangoli. Il campo si ripete in orizzontale senza
  // giunture, così scorre col vento all'infinito; in verticale ha la prospettiva: sopra la testa
  // le nuvole sono grandi, verso l'orizzonte piccole e fitte.
  function campoRumore(w, h, celle, ottave, seme, curva) {
    const out = new Float32Array(w * h);
    let amp = 1, tot = 0, s = seme;
    const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    const righe = new Float32Array(h);
    for (let y = 0; y < h; y++) righe[y] = curva ? curva(y / (h - 1)) : y / (h - 1);
    const ix = new Int32Array(w), fxs = new Float32Array(w);
    for (let o = 0; o < ottave; o++) {
      const cx = celle[0] << o, cy = Math.max(2, celle[1] << o);
      const gr = new Float32Array(cx * (cy + 2));
      for (let k = 0; k < gr.length; k++) gr[k] = rnd();
      for (let x = 0; x < w; x++) { const fx = (x / w) * cx, q = Math.floor(fx), u = fx - q; ix[x] = q; fxs[x] = u * u * (3 - 2 * u); }
      for (let y = 0; y < h; y++) {
        const fy = righe[y] * cy, q = Math.min(cy, Math.floor(fy)), u = fy - q, sy = u * u * (3 - 2 * u);
        const r0 = q * cx, r1 = r0 + cx, base = y * w;
        for (let x = 0; x < w; x++) {
          const i0 = ix[x], i1 = i0 + 1 === cx ? 0 : i0 + 1, sx = fxs[x];
          const a = gr[r0 + i0], b = gr[r0 + i1], c = gr[r1 + i0], d = gr[r1 + i1];
          const su = a + (b - a) * sx;
          out[base + x] += amp * (su + (c + (d - c) * sx - su) * sy);
        }
      }
      tot += amp; amp *= 0.5;
    }
    for (let k = 0; k < out.length; k++) out[k] /= tot;
    const campione = [];
    for (let k = 0; k < out.length; k += 5) campione.push(out[k]);
    campione.sort((a, b) => a - b);
    const c = document.createElement("canvas"); c.width = w; c.height = h;
    return { w, h, d: out, c, g: c.getContext("2d"), x: Math.random() * w, q: (p) => campione[limita(Math.round(p * (campione.length - 1)), 0, campione.length - 1)] };
  }
  const NUBI = { pronte: false };
  function preparaNubi() {
    if (NUBI.pronte) return;
    const [w, h] = TELEFONO ? [336, 200] : [560, 320];
    const prosp = (v) => (1 / (1 - 0.72 * v) - 1) / (1 / 0.28 - 1);
    NUBI.cumuli = campoRumore(w, h, [5, 5], 7, 1234567, prosp);
    NUBI.cirri = campoRumore(w, Math.round(h * 0.5), [3, 12], 6, 7654321, prosp);
    NUBI.nebbia = campoRumore(Math.round(w * 0.7), Math.round(h * 0.3), [4, 2], 5, 2468013, null);
    NUBI.pronte = true;
  }
  // Colora un campo: dove è più denso c'è nuvola; il lato verso la luce è chiaro, la pancia scura.
  function coloraCampo(st, o) {
    const { w, h, d, g } = st, img = g.createImageData(w, h), p = img.data;
    const s0 = o.soglia, larg = o.morbido, lx = Math.round(o.luceDa[0]), ly = Math.round(o.luceDa[1]);
    const L1 = o.luce, O1 = o.ombra;
    for (let y = 0; y < h; y++) {
      const v = y / (h - 1), inv = o.inviluppo(v);
      if (inv <= 0) continue;
      const ys = limita(y + ly, 0, h - 1) * w;
      for (let x = 0; x < w; x++) {
        const k = y * w + x, dv = d[k];
        let a = (dv - s0) / larg;
        if (a <= 0) continue;
        a = a >= 1 ? 1 : a * a * (3 - 2 * a);
        let xs = x + lx; if (xs < 0) xs += w; else if (xs >= w) xs -= w;
        const luce = limita(0.58 + (dv - d[ys + xs]) * o.rilievo, 0, 1);
        const m = luce * (1 - limita((dv - s0) / (larg * 3.2), 0, 1) * o.scuro);
        const i = k * 4;
        p[i] = O1[0] + (L1[0] - O1[0]) * m; p[i + 1] = O1[1] + (L1[1] - O1[1]) * m; p[i + 2] = O1[2] + (L1[2] - O1[2]) * m;
        p[i + 3] = 255 * a * inv * o.alfa;
      }
    }
    g.putImageData(img, 0, 0);
    // la trama messa due volte di fila: si legge un pezzo continuo, mai una cucitura
    if (!st.doppia) { st.doppia = document.createElement("canvas"); st.doppia.width = w * 2; st.doppia.height = h; }
    const gd = st.doppia.getContext("2d");
    gd.clearRect(0, 0, w * 2, h); gd.drawImage(st.c, 0, 0); gd.drawImage(st.c, w, 0);
  }

  // ---------------------------------------------------------------- i colori veri del cielo
  // Colori del cielo sereno allo zenit e all'orizzonte secondo l'altezza del Sole (dalla notte
  // fonda al pieno giorno, passando per l'ora blu e l'ora d'oro). Poi il cielo si fa grigio con le
  // nuvole e si abbassa di luce quanto serve per leggerci sopra, come visto da un vetro fumé.
  const TAPPE = [ // [gradi, zenit, orizzonte]
    [-90, [3, 4, 10], [6, 7, 14]], [-18, [4, 6, 14], [9, 11, 22]], [-12, [7, 12, 30], [18, 22, 44]],
    [-8, [13, 22, 54], [46, 42, 76]], [-4, [21, 36, 82], [122, 76, 92]], [-1, [30, 54, 108], [208, 108, 72]],
    [2, [42, 80, 146], [234, 148, 92]], [6, [50, 100, 174], [232, 184, 140]], [15, [56, 118, 198], [168, 196, 224]],
    [40, [50, 122, 212], [176, 206, 234]], [90, [42, 114, 208], [168, 200, 232]],
  ];
  const TAPPE_NUBI = [ // [gradi, parte illuminata, parte in ombra]
    [-90, [30, 31, 40], [13, 14, 20]], [-12, [40, 40, 54], [18, 19, 28]], [-7, [112, 80, 116], [40, 37, 62]],
    [-3, [232, 128, 126], [80, 62, 94]], [0, [255, 156, 108], [116, 86, 102]], [4, [255, 204, 160], [146, 136, 148]],
    [10, [250, 244, 236], [156, 164, 182]], [40, [252, 253, 255], [168, 178, 196]], [90, [252, 253, 255], [168, 178, 196]],
  ];
  const mescola = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
  const per = (c, k) => [c[0] * k, c[1] * k, c[2] * k];
  function tappa(lista, h) {
    for (let i = 1; i < lista.length; i++) if (h <= lista[i][0]) {
      const [h0, a0, b0] = lista[i - 1], [h1, a1, b1] = lista[i], k = (h - h0) / (h1 - h0);
      return [mescola(a0, a1, k), mescola(b0, b1, k)];
    }
    return [lista[lista.length - 1][1], lista[lista.length - 1][2]];
  }
  const luceUI = (h) => (h >= 10 ? 0.47 : h >= 0 ? 0.55 - h * 0.008 : h >= -8 ? 0.74 - (h + 8) * 0.02375 : Math.min(1, 0.74 + (-8 - h) * 0.026));
  const ORIZZONTE = 0.8; // dove sta l'orizzonte sullo schermo (come per Sole e Luna)
  function altezzaSole() {
    if (S.astro) return S.astro.sole.alt * DEG;
    if (S.sole) return S.sole.alt * DEG;
    return S.fase === "sera" ? -9 : -26;
  }
  let T = null; // la tavolozza di adesso
  function tavolozza() {
    const h = altezzaSole(), [zen0, ori0] = tappa(TAPPE, h);
    const sp = S.astro ? S.astro.sole.pos : S.sole ? S.sole.pos : { x: 0.86, y: 1.25 };
    const nub = limita(E.nuvole, 0, 1), cupo = E.pioggia > 0 || E.lampi ? 0.35 + 0.3 * E.pioggia : E.neve > 0.3 ? 0.2 : 0;
    const caldo = limita(1 - (h + 1) / 12, 0, 1) * limita((h + 9) / 7, 0, 1); // Sole basso: luce calda
    const lunaLuce = S.luna && h < -6 ? S.luna.fraz * limita(S.luna.alt * 3, 0, 1) : 0;
    const grigio = (c, k) => { const l = c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11; return mescola(c, [l * 0.95, l * 0.99, l * 1.07], k); };
    const zen = grigio(mescola(zen0, [zen0[0] + 8, zen0[1] + 13, zen0[2] + 26], lunaLuce * 0.6), nub * 0.85);
    const ori = grigio(ori0, nub * 0.7);
    const dim = luceUI(h) * (1 - cupo * 0.3);
    let [nl, no] = tappa(TAPPE_NUBI, h);
    nl = mescola(nl, [118, 126, 150], lunaLuce * 0.5);
    nl = mescola(nl, mescola(no, [nl[0], nl[1], nl[2]], 0.35), cupo * 0.75 + nub * 0.12);
    no = per(no, 1 - cupo * 0.35);
    return {
      h, sp, zen, ori, nub, cupo, caldo, dim, lunaLuce,
      sole: mescola([255, 247, 232], [255, 136, 60], caldo), forza: limita((h + 9) / 9, 0, 1) * (1 - nub * 0.8),
      citta: h < -4 ? [24, 17, 11] : [0, 0, 0],
      nubiLuce: per(nl, dim), nubiOmbra: per(no, dim),
      foschia: per(mescola(ori, [190, 196, 210], h > 0 ? 0.45 : 0.15), dim),
    };
  }
  const CIELO = document.createElement("canvas"); CIELO.width = 112; CIELO.height = 84;
  function dipingiCielo() {
    const t = T, w = CIELO.width, hh = CIELO.height, g = CIELO.getContext("2d"), img = g.createImageData(w, hh), p = img.data;
    const as = L / A, sx = t.sp.x, sy = t.sp.y, f = t.forza;
    for (let y = 0; y < hh; y++) {
      const v = y / (hh - 1), m = Math.pow(Math.min(1, v / ORIZZONTE), 1.7), sotto = v > ORIZZONTE ? 1 - (v - ORIZZONTE) * 1.1 : 1;
      const cittaK = Math.pow(Math.min(1, v / ORIZZONTE), 6) * (1 + t.nub * 1.6);
      const banda = f * t.caldo * 0.6 * Math.exp(-((ORIZZONTE - v) * (ORIZZONTE - v)) / 0.035);
      for (let x = 0; x < w; x++) {
        const u = x / (w - 1), dx = (u - sx) * as, dy = v - sy, d2 = dx * dx + dy * dy;
        const luce = f * (0.55 * Math.exp(-d2 / 0.0035) + 0.3 * Math.exp(-Math.sqrt(d2) / 0.2)) + banda * Math.exp(-Math.abs(dx) / 1.2);
        const k = (y * w + x) * 4;
        for (let c = 0; c < 3; c++) p[k + c] = ((t.zen[c] + (t.ori[c] - t.zen[c]) * m) * sotto + t.sole[c] * luce + t.citta[c] * cittaK) * t.dim;
        p[k + 3] = 255;
      }
    }
    g.putImageData(img, 0, 0);
  }
  function ricolora() {
    T = tavolozza();
    if (!cieloPieno()) return;
    dipingiCielo();
    preparaNubi();
    const t = T, sole = t.h > -2, dir = sole ? [(t.sp.x - 0.5) * 6, (t.sp.y - 0.45) * 6] : [0, 3];
    const c = limita(E.nuvole, 0, 1);
    NUBI.vediCumuli = c > 0.04;
    if (NUBI.vediCumuli) {
      const st = NUBI.cumuli, copre = Math.min(0.985, c * 0.98 + (E.pioggia > 0 ? 0.1 : 0));
      coloraCampo(st, {
        soglia: st.q(1 - copre), morbido: c > 0.8 ? 0.11 : 0.075, luceDa: dir, luce: t.nubiLuce, ombra: t.nubiOmbra,
        rilievo: c > 0.85 ? 5 : 9, scuro: c > 0.85 ? 0.55 : 0.4, alfa: 0.96,
        inviluppo: (v) => { const k = limita((v - 0.62) / 0.38, 0, 1); return 1 - k * k * (3 - 2 * k) * (c > 0.85 ? 0.55 : 1); },
      });
    }
    NUBI.vediCirri = c > 0.06 && c < 0.75 && t.h > -10;
    if (NUBI.vediCirri) {
      const st = NUBI.cirri;
      coloraCampo(st, {
        soglia: st.q(0.62), morbido: 0.16, luceDa: [0, 0], luce: mescola(t.nubiLuce, per(t.sole, t.dim), 0.25), ombra: t.nubiLuce,
        rilievo: 0, scuro: 0, alfa: 0.42 * (1 - c * 0.6), inviluppo: (v) => (v < 0.85 ? 1 : 1 - (v - 0.85) * 6),
      });
    }
    if (E.nebbia) {
      const st = NUBI.nebbia, fo = t.foschia;
      coloraCampo(st, {
        soglia: st.q(0.05), morbido: 0.42, luceDa: [0, 0], luce: fo, ombra: per(fo, 0.82),
        rilievo: 0, scuro: 0.2, alfa: 0.8, inviluppo: (v) => Math.min(1, v * 2.2),
      });
    }
  }
  const cieloPieno = () => radice.dataset.tema === "aurora" || !radice.dataset.tema;
  function disegnaStrato(g, st, y0, y1, larghezza) {
    larghezza = Math.max(larghezza, ((y1 - y0) * st.w) / st.h * 0.85); // sugli schermi alti non si stira in verticale
    larghezza = Math.max(larghezza, L);
    g.drawImage(st.doppia, st.x % st.w, 0, st.w, st.h, 0, y0, larghezza, y1 - y0);
  }
  // La faccia della Luna (nord in alto): i mari dove sono davvero, i crateri più luminosi, il bordo più scuro.
  const LUNA_TEX = sprite(256, 256, (g) => {
    g.scale(1.6, 1.6);
    const c = 80, R = 78, P = (u) => c + u * R;
    const base = g.createRadialGradient(c - 18, c - 18, 6, c, c, R);
    base.addColorStop(0, "#fbf7ec"); base.addColorStop(1, "#e2d9c4");
    g.fillStyle = base; g.beginPath(); g.arc(c, c, R, 0, DUE_PI); g.fill();
    g.save(); g.beginPath(); g.arc(c, c, R, 0, DUE_PI); g.clip();
    const mari = [[-0.48, 0.02, 0.4, 0.5], [-0.22, -0.4, 0.3, 0.55], [0.17, -0.33, 0.18, 0.55], [0.33, -0.06, 0.22, 0.5], [0.56, 0.22, 0.15, 0.45],
      [0.7, -0.3, 0.12, 0.6], [-0.15, 0.4, 0.19, 0.4], [-0.46, 0.43, 0.11, 0.45], [0.41, 0.34, 0.09, 0.4], [0.03, -0.14, 0.1, 0.4],
      [-0.25, -0.68, 0.1, 0.35], [0.05, -0.7, 0.09, 0.35], [0.3, -0.62, 0.07, 0.3], [-0.62, -0.25, 0.14, 0.4], [0.12, 0.12, 0.08, 0.3]];
    for (const [x, y, r, a] of mari) {
      const q = g.createRadialGradient(P(x), P(y), 0, P(x), P(y), r * R);
      q.addColorStop(0, `rgba(118,112,104,${a})`); q.addColorStop(0.65, `rgba(125,118,108,${a * 0.75})`); q.addColorStop(1, "rgba(130,122,110,0)");
      g.fillStyle = q; g.beginPath(); g.arc(P(x), P(y), r * R, 0, DUE_PI); g.fill();
    }
    let seme = 7; const rnd = () => ((seme = (seme * 16807) % 2147483647) / 2147483647);
    for (let i = 0; i < 260; i++) { // piccoli crateri
      const a = rnd() * DUE_PI, d = Math.sqrt(rnd()) * R, r = 0.5 + rnd() * 1.6;
      g.fillStyle = rnd() < 0.5 ? "rgba(255,255,250,.16)" : "rgba(90,85,78,.12)";
      g.beginPath(); g.arc(c + Math.cos(a) * d, c + Math.sin(a) * d, r, 0, DUE_PI); g.fill();
    }
    g.strokeStyle = "rgba(255,255,248,.18)"; g.lineWidth = 1; // i raggi di Tycho
    for (let i = 0; i < 14; i++) { const a = (i / 14) * DUE_PI + 0.2; g.beginPath(); g.moveTo(P(-0.1), P(0.72)); g.lineTo(P(-0.1) + Math.cos(a) * R * 0.75, P(0.72) + Math.sin(a) * R * 0.75); g.stroke(); }
    for (const [x, y, r] of [[-0.1, 0.72, 4], [-0.3, -0.06, 3.4], [-0.6, -0.2, 2.6], [-0.48, -0.06, 2.2]]) {
      g.fillStyle = "rgba(255,255,252,.85)"; g.beginPath(); g.arc(P(x), P(y), r, 0, DUE_PI); g.fill();
    }
    const bordo = g.createRadialGradient(c, c, R * 0.55, c, c, R);
    bordo.addColorStop(0, "rgba(80,70,60,0)"); bordo.addColorStop(1, "rgba(80,70,60,.3)");
    g.fillStyle = bordo; g.fillRect(0, 0, 160, 160);
    g.restore();
  });
  let BRINA = null;
  function preparaBrina() {
    const lato = Math.round(Math.min(260, Math.max(140, Math.min(L, A) * 0.32)));
    BRINA = sprite(lato, lato, (g, w) => {
      const r = g.createRadialGradient(0, 0, 0, 0, 0, w);
      r.addColorStop(0, "rgba(225,238,255,.34)"); r.addColorStop(0.45, "rgba(225,238,255,.12)"); r.addColorStop(1, "rgba(225,238,255,0)");
      g.fillStyle = r; g.fillRect(0, 0, w, w);
      g.strokeStyle = "rgba(235,245,255,.35)"; g.lineWidth = 0.8; g.lineCap = "round";
      const ramo = (x, y, ang, lung, liv) => {
        if (liv > 3 || lung < 4) return;
        const x2 = x + Math.cos(ang) * lung, y2 = y + Math.sin(ang) * lung;
        g.beginPath(); g.moveTo(x, y); g.lineTo(x2, y2); g.stroke();
        for (let k = 1; k <= 3; k++) {
          const t = k / 4, px = x + (x2 - x) * t, py = y + (y2 - y) * t;
          ramo(px, py, ang + 0.9, lung * 0.38, liv + 1); ramo(px, py, ang - 0.9, lung * 0.38, liv + 1);
        }
      };
      for (let i = 0; i < 9; i++) ramo(0, 0, caso(0.05, Math.PI / 2 - 0.05), caso(w * 0.25, w * 0.6), 0);
    });
  }

  let qualita = 1;
  let stelle = [], erba = [], fiori = [], uova = [], conchiglie = [];
  function dimensiona() {
    const dpr = Math.max(1, Math.min(2, window.devicePixelRatio || 1) * qualita);
    L = innerWidth; A = innerHeight; SC = TELEFONO ? 0.78 : 1;
    for (const c of [dietro, davanti]) { c.width = Math.round(L * dpr); c.height = Math.round(A * dpr); }
    cd.setTransform(dpr, 0, 0, dpr, 0, 0); cv.setTransform(dpr, 0, 0, dpr, 0, 0);
    stelle = Array.from({ length: Math.round((L * A) / (TELEFONO ? 5200 : 6200)) }, () => ({
      x: caso(0, L), y: Math.pow(Math.random(), 1.35) * A * 0.82, r: Math.random() < 0.08 ? caso(1.1, 1.7) : caso(0.35, 1),
      f: caso(0, 7), v: caso(0.5, 2.4), col: scegli(["255,255,255", "255,255,255", "210,225,255", "255,236,210"]),
    }));
    cd.imageSmoothingQuality = "high";
    if (T && cieloPieno()) dipingiCielo();
    preparaBrina();
    terreno.n = 0; ultimoElenco = -1e9;
  }
  function preparaSuolo() { // erba, fiori, uova e conchiglie sempre negli stessi posti finché non cambia la finestra
    const x0 = terreno.x0, x1 = terreno.x1, largo = x1 - x0;
    erba = Array.from({ length: Math.round(largo / (TELEFONO ? 7 : 5)) }, () => ({ x: caso(x0, x1), h: caso(8, 19) * SC, f: caso(0, 6), col: scegli(["#3f8a4a", "#4c9e55", "#2f7340", "#5bb062"]) }));
    fiori = Array.from({ length: Math.round(largo / 55) }, () => ({ x: caso(x0, x1), h: caso(13, 25) * SC, f: caso(0, 6), tipo: scegli(["margherita", "tulipano", "tulipano", "campanula", "margherita"]), col: scegli(["#ff6b8a", "#ffd34d", "#c886ff", "#ff8f5a", "#ff5a6e"]) }));
    uova = Array.from({ length: Math.max(3, Math.round(largo / 230)) }, () => ({ x: caso(x0 + 20, x1 - 20), r: caso(-0.3, 0.3), c1: scegli(["#ffb3c7", "#b5e3ff", "#ffe48a", "#c9b5ff", "#b8f0c4"]), c2: scegli(["#ff6f91", "#4fa3ff", "#ffb020", "#8c6cff", "#3cc46c"]) }));
    conchiglie = Array.from({ length: Math.max(2, Math.round(largo / 380)) }, () => ({ x: caso(x0 + 10, x1 - 10), tipo: Math.random() < 0.55 ? "c" : "s", r: caso(-0.4, 0.4) }));
  }

  // ================================================================ superfici dove si posano le cose
  const SUPERFICI = "#messaggi .riga.utente .msg, #form-invio, #suggerimenti button, .barra-dettatura";
  const strati = new WeakMap();
  let elementi = [], attive = [], precedenti = [], ultimoElenco = -1e9, rettMsg = null, areaMsg = null;
  const libere = { sx: null, dx: null };
  function aggiornaSuperfici(t) {
    if (t - ultimoElenco > 400) {
      ultimoElenco = t;
      const area = document.querySelector(".area-principale");
      const ra = area && area.offsetWidth ? area.getBoundingClientRect() : { left: 0, right: L };
      if (terreno.dimensiona(ra.left, ra.right)) preparaSuolo();
      misuraFila();
      const m = document.getElementById("messaggi");
      areaMsg = m && m.offsetParent ? m : null;
      elementi = [];
      for (const el of document.querySelectorAll(SUPERFICI)) {
        if (!el.offsetParent) continue;
        const r = el.getBoundingClientRect();
        if (r.bottom > -60 && r.top < A + 60 && r.width >= 30) elementi.push(el);
      }
      // dove c'è terreno libero ai lati della casella (per pupazzo, cestino, zucche…)
      const form = document.getElementById("form-invio"), fr = form && form.offsetParent ? form.getBoundingClientRect() : null;
      const inFondo = fr && fr.bottom > A - 90;
      const sx = { a: terreno.x0 + 6, b: inFondo ? fr.left - 10 : terreno.x0 + (terreno.x1 - terreno.x0) * 0.4 };
      const dx = { a: inFondo ? fr.right + 10 : terreno.x0 + (terreno.x1 - terreno.x0) * 0.6, b: terreno.x1 - 6 };
      libere.sx = sx.b - sx.a >= 70 ? sx : null;
      libere.dx = dx.b - dx.a >= 56 ? dx : null;
    }
    rettMsg = areaMsg ? areaMsg.getBoundingClientRect() : null;
    precedenti = attive;
    attive = [];
    for (const el of elementi) {
      if (!el.isConnected) continue;
      const r = el.getBoundingClientRect();
      if (r.width < 30 || r.bottom < 0 || r.top > A) continue;
      const nelleChat = rettMsg && el.closest("#messaggi");
      if (nelleChat && (r.top < rettMsg.top + 2 || r.top > rettMsg.bottom - 6)) continue;
      const n = Math.max(3, Math.floor(r.width / 4));
      let s = strati.get(el);
      if (!s || s.n !== n) {
        const st = getComputedStyle(el);
        s = { n, h: new Float32Array(n), max: (el.id === "form-invio" ? 11 : 8) * SC, rad: Math.min(parseFloat(st.borderTopLeftRadius) || 0, r.height / 2, r.width / 2), perle: [], posate: 0, trabocco: 0 };
        strati.set(el, s);
      }
      s.r = r; s.el = el; s.clip = nelleChat ? rettMsg : null; s.visto = t;
      attive.push(s);
    }
    // un messaggio sparito (cancellato, chat cambiata): la sua neve cade giù
    for (const s of precedenti) if (!s.el.isConnected && s.visto !== t) sbriciola(s);
  }
  // Altezza vera del bordo in alto, angoli arrotondati compresi: la neve sta attaccata alla forma.
  function bordo(s, x) {
    const dx = Math.min(x - s.r.left, s.r.right - x), rad = s.rad;
    if (dx >= rad) return s.r.top;
    const k = rad - Math.max(0, dx);
    return s.r.top + rad - Math.sqrt(Math.max(0, rad * rad - k * k));
  }
  const colonna = (s, x) => limita(Math.floor(((x - s.r.left) / s.r.width) * s.n), 0, s.n - 1);
  const xColonna = (s, j) => s.r.left + ((j + 0.5) * s.r.width) / s.n;
  function tetto(s, j) { // sugli angoli tondi non regge: lì la neve scivola via
    const x = xColonna(s, j), dx = Math.min(x - s.r.left, s.r.right - x);
    return s.max * limita((dx - s.rad * 0.45) / (s.rad * 0.8 + 8), 0, 1);
  }
  const sopra = (s, x) => bordo(s, x) - s.h[colonna(s, x)];
  const PESI = [0.3, 0.65, 1, 0.65, 0.3];
  function deposita(s, x, quanto) {
    const i = colonna(s, x);
    let resto = 0;
    for (let k = -2; k <= 2; k++) {
      const j = i + k, q = quanto * PESI[k + 2];
      if (j < 0 || j >= s.n) { resto += q; continue; }
      const t = tetto(s, j), prima = s.h[j];
      s.h[j] = Math.min(t, prima + q);
      resto += q - (s.h[j] - prima);
    }
    s.trabocco += resto;
    if (s.trabocco > 1.1) { s.trabocco -= 1.1; scivola(s, x < s.r.left + s.r.width / 2 ? -1 : 1, 1.6); }
  }
  // Un pezzetto di neve che scivola dal bordo e cade.
  function scivola(s, lato, r) {
    if (fiocchi.length >= MAX_FIOCCHI + 40) return;
    const x = lato < 0 ? s.r.left + 1 : s.r.right - 1;
    fiocchi.push({ x, y: bordo(s, x) - 1, r, vy: 10, vx: lato * caso(8, 22), ox: 0, amp: 0, f: 0, t: 0, a: 0.95, cade: true, salta: s });
  }
  // La neve si assesta: niente spuntoni, e quella in più scivola giù dai lati.
  function assesta(s, dt) {
    const h = s.h, n = s.n, passo = Math.min(1, dt * 6);
    for (let j = 0; j < n - 1; j++) {
      const d = h[j] - h[j + 1];
      if (d > 1.3 || d < -1.3) { const m = (d - Math.sign(d) * 1.3) * 0.5 * passo; h[j] -= m; h[j + 1] += m; }
    }
    for (const j of [0, 1, n - 2, n - 1]) {
      if (j < 0 || j >= n) continue;
      const t = tetto(s, j);
      if (h[j] > t + 0.4) { s.trabocco += h[j] - t; h[j] = t; }
    }
    if (s.trabocco > 1.1) { s.trabocco -= 1.1; scivola(s, Math.random() < 0.5 ? -1 : 1, 1.5); }
  }
  function cerca(x, y0, y1, salta) {
    for (const s of attive) {
      if (s === salta || x < s.r.left + 1 || x > s.r.right - 1) continue;
      const top = sopra(s, x);
      if (y0 <= top + 0.5 && y1 >= top) return s;
    }
    return null;
  }

  // ================================================================ terreno
  const terreno = {
    tipo: null, n: 0, x0: 0, x1: 0, w: 5, h: new Float32Array(0),
    dimensiona(x0, x1) {
      const n = Math.max(4, Math.ceil((x1 - x0) / this.w)), cambiato = n !== this.n || Math.abs(x0 - this.x0) > 1;
      this.x0 = x0; this.x1 = x1;
      if (n !== this.n) { const vecchio = this.h; this.n = n; this.h = new Float32Array(n); this.h.set(vecchio.subarray(0, Math.min(n, vecchio.length))); }
      return cambiato;
    },
    max() { return (TELEFONO ? 10 : 16); },
    col(x) { return limita(Math.floor((x - this.x0) / this.w), 0, this.n - 1); },
    alto(x) { return this.tipo === "sabbia" ? duna(x) : this.tipo === "neve" && this.n ? this.h[this.col(x)] : 0; },
    deposita(x, q) {
      const i = this.col(x);
      for (let k = -2; k <= 2; k++) { const j = i + k; if (j >= 0 && j < this.n) this.h[j] = Math.min(this.max(), this.h[j] + q * PESI[k + 2]); }
    },
  };
  const xCestino = () => (libere.dx ? Math.max(libere.dx.a + 16 * SC, libere.dx.b - 78 * SC) : null);
  const duna = (x) => (TELEFONO ? 8 : 13) + 3.5 * Math.sin(x / 83 + 1) + 2.5 * Math.sin(x / 31);

  // ================================================================ cose che si muovono
  let fiocchi = [], gocce = [], schizzi = [], cerchi = [], cadenti = [], posate = [], granelli = [], lucciole = [];
  let razzi = [], scintille = [], lampiFuochi = [], pipistrelli = [], cuori = [], cadenti_stelle = [];
  const acc = { neve: 0, pioggia: 0, foglie: 0, granelli: 0, coriandoli: 0, cuori: 0 };
  const lampo = { prossimo: 0, luce: 0, saetta: null, fino: 0 };
  const tempi = { cometa: 0, raffica: 0, razzo: 0, pipistrello: 0, slitta: 0, frecce: 0, coniglio: 12000 };
  let viaggio = null; // slitta, Befana o Frecce tricolori in volo
  const spazzaneve = { attivo: false, x: 0, fase: "va", carico: 0, ultima: -1e9, attesa: 0 };
  const cestino = { pieno: 0 }; // quanta neve c'è dentro (0..1)
  const pupazzo = { fatto: 0 };   // 0..1 quanto è costruito
  const granchio = { attivo: false, x: 0, dir: 1, prossimo: 9000 };
  const coniglio = { attivo: false, x: 0, dir: 1 };
  const COLORI_FOGLIE = ["#d9772b", "#c2452d", "#e3a72f", "#a8572a", "#d89a3c", "#b8862f"];
  const COLORI_PETALI = ["#ffc6dc", "#ffb0cc", "#fff0f6", "#ffd9e6", "#ffe3ef"];
  const COLORI_CORIANDOLI = ["#ff5a6e", "#ffd34d", "#4fc3ff", "#7cf08a", "#c886ff", "#ff9a3d"];
  let MAX_FIOCCHI = 340;

  function genera(dt) {
    const largo = Math.max(0.45, L / 1300); // sui telefoni stretti e alti non deve sembrare vuoto
    acc.neve += E.neve * 30 * largo * dt;
    while (acc.neve >= 1) {
      acc.neve--;
      if (fiocchi.length >= MAX_FIOCCHI) { acc.neve = 0; break; }
      const z = Math.random(), sfocato = Math.random() < 0.025;
      if (sfocato) { fiocchi.push({ x: caso(-60, L + 60), y: -30, r: caso(5, 9) * SC, vy: caso(95, 140), vx: 0, ox: caso(0.4, 0.9), amp: caso(10, 30), f: caso(0, 7), t: 0, a: 0.2, z: 2 }); continue; }
      fiocchi.push({ x: caso(-60, L + 60), y: -8, r: (0.55 + z * z * (E.neve > 0.6 ? 2.6 : 1.9)) * (TELEFONO ? 0.9 : 1), vy: 18 + z * 58, vx: 0, ox: caso(0.6, 1.6), amp: caso(4, 20) * (0.4 + z), f: caso(0, 7), t: 0, a: 0.35 + z * 0.6, z, fine: z < 0.3 ? A * caso(0.55, 0.95) : 0 });
    }
    acc.pioggia += E.pioggia * (80 + 190 * E.pioggia) * largo * dt; // più fitta quando diluvia
    while (acc.pioggia >= 1) {
      acc.pioggia--;
      if (gocce.length >= (TELEFONO ? 130 : 340)) { acc.pioggia = 0; break; }
      const z = Math.random();
      gocce.push({ x: caso(-80, L + 40), y: caso(-40, -5), vy: (520 + z * 560) * (0.85 + E.pioggia * 0.2), l: (6 + z * 16) * (0.75 + E.pioggia * 0.4), z, fine: z < 0.35 ? A * caso(0.5, 0.97) : 0 });
    }
    acc.foglie += (E.foglie * 0.8 + E.petali * 2) * largo * dt;
    while (acc.foglie >= 1) {
      acc.foglie--;
      if (cadenti.length > (TELEFONO ? 18 : 36)) { acc.foglie = 0; break; }
      const petalo = E.petali > 0;
      cadenti.push({ x: caso(-60, L), y: -14, vy: petalo ? caso(24, 44) : caso(32, 58), s: (petalo ? caso(4, 6.5) : caso(6, 10)) * SC, rot: caso(0, 6.3), vr: caso(-2.4, 2.4), f: caso(0, 7), t: 0, tipo: petalo ? "petalo" : "foglia", col: scegli(petalo ? COLORI_PETALI : COLORI_FOGLIE) });
    }
    if (E.f.has("carnevale")) {
      acc.coriandoli += 9 * largo * dt;
      while (acc.coriandoli >= 1) { acc.coriandoli--; if (cadenti.length < (TELEFONO ? 40 : 80)) cadenti.push({ x: caso(0, L), y: -10, vy: caso(40, 70), s: caso(2.2, 3.4), rot: caso(0, 6.3), vr: caso(-6, 6), f: caso(0, 7), t: 0, tipo: "coriandolo", col: scegli(COLORI_CORIANDOLI) }); }
    }
    if (E.f.has("cuori")) {
      acc.cuori += 0.5 * largo * dt;
      while (acc.cuori >= 1) { acc.cuori--; if (cuori.length < 14) cuori.push({ x: caso(terreno.x0, terreno.x1), y: A + 20, vy: caso(22, 40), s: caso(5, 11) * SC, f: caso(0, 7) }); }
    }
    const nLucciole = E.lucciole ? (TELEFONO ? 9 : 18) : 0;
    while (lucciole.length < nLucciole) lucciole.push({ x: caso(0, L), y: caso(A * 0.4, A * 0.92), dir: caso(0, 6.3), f: caso(0, 7) });
    if (lucciole.length > nLucciole) lucciole.length = nLucciole;
    if (terreno.tipo === "sabbia" && E.pioggia === 0 && Math.abs(E.vento) > 4) {
      acc.granelli += (Math.abs(E.vento) / 10) * largo * dt * 5;
      while (acc.granelli >= 1) { acc.granelli--; if (granelli.length > 70) break; const x = caso(terreno.x0, terreno.x1); granelli.push({ x, y: A - duna(x), vx: Math.sign(E.vento) * caso(40, 90), vy: caso(-26, -8), vita: caso(0.6, 1.4) }); }
    }
  }

  const togli = (lista, i) => { lista[i] = lista[lista.length - 1]; lista.pop(); };
  const suolo = (x) => A - terreno.alto(x);

  function muovi(dt, t) {
    const vento = E.vento * (0.65 + 0.35 * Math.sin(t / 5200)) + Math.sin(t / 1700) * 3;
    // neve
    for (let i = fiocchi.length - 1; i >= 0; i--) {
      const f = fiocchi[i], y0 = f.y;
      f.t += dt;
      if (f.cade) { f.vy += 380 * dt; f.x += f.vx * dt; } else f.x += (Math.sin(f.t * f.ox + f.f) * f.amp + vento * 0.55) * dt;
      f.y += f.vy * dt;
      if (f.z !== undefined && (f.z < 0.3 || f.z > 1)) { // lontani o vicinissimi: non toccano niente
        if (f.y > (f.fine || A + 30) || f.x < -80 || f.x > L + 80) togli(fiocchi, i);
        continue;
      }
      const s = cerca(f.x, y0, f.y, f.salta);
      if (f.nelCestino) { if (f.vy > 0 && f.y >= A - 31 * SC) togli(fiocchi, i); continue; }
      if (s) { deposita(s, f.x, f.r * 0.3); togli(fiocchi, i); continue; }
      if (terreno.tipo === "neve" && f.x > terreno.x0 && f.x < terreno.x1 && f.y >= suolo(f.x)) {
        if (!(spazzaneve.attivo && f.x > spazzaneve.x && f.x < spazzaneve.x + 52 * SC)) terreno.deposita(f.x, f.r * 0.11);
        togli(fiocchi, i); continue;
      }
      if (f.y > A + 10 || f.x < -80 || f.x > L + 80) togli(fiocchi, i);
    }
    // pioggia
    const pendenza = vento * 2.2;
    for (let i = gocce.length - 1; i >= 0; i--) {
      const g = gocce[i], y0 = g.y;
      g.x += pendenza * dt; g.y += g.vy * dt;
      if (g.fine) { if (g.y > g.fine || g.x > L + 60) togli(gocce, i); continue; } // lontane: cadono dietro
      const s = g.lenta ? null : cerca(g.x, y0, g.y, null);
      const terra = A - 1 - (terreno.tipo === "sabbia" ? duna(g.x) : terreno.tipo === "neve" ? terreno.alto(g.x) : 0);
      if (s) {
        const y = sopra(s, g.x);
        for (let k = 0; k < 2; k++) schizzi.push({ x: g.x, y, vx: caso(-50, 50), vy: caso(-110, -40), vita: 0.32, s });
        perla(s, g.x);
        togli(gocce, i);
      } else if (g.y >= terra) {
        if (g.x > terreno.x0 && g.x < terreno.x1 && schizzi.length < 160) for (let k = 0; k < 2; k++) schizzi.push({ x: g.x, y: terra, vx: caso(-50, 50), vy: caso(-110, -40), vita: 0.32, s: null });
        if (E.pozzanghere && cerchi.length < 36 && dentroPozzanghera(g.x)) cerchi.push({ x: g.x, y: A - 4 * SC, r: 1, vita: 0.7 });
        togli(gocce, i);
      } else if (g.y > A + 20 || g.x > L + 60) togli(gocce, i);
    }
    for (let i = schizzi.length - 1; i >= 0; i--) { const p = schizzi[i]; p.vita -= dt; p.vy += 520 * dt; p.x += p.vx * dt; p.y += p.vy * dt; if (p.vita <= 0) togli(schizzi, i); }
    for (let i = cerchi.length - 1; i >= 0; i--) { const c = cerchi[i]; c.vita -= dt; c.r += 20 * dt; if (c.vita <= 0) togli(cerchi, i); }
    // gocce posate sui messaggi: crescono, poi rotolano giù dal bordo
    for (const s of attive) {
      for (let k = s.perle.length - 1; k >= 0; k--) {
        const p = s.perle[k];
        if (!E.pioggia) p.r -= 0.12 * dt; // asciuga
        if (p.v) {
          p.x += (p.v * dt) / s.r.width;
          if (p.x <= 0.01 || p.x >= 0.99) {
            const x = s.r.left + p.x * s.r.width;
            gocce.push({ x, y: bordo(s, x) + 2, vy: 160, l: 5, lenta: true });
            s.perle.splice(k, 1); continue;
          }
        }
        if (p.r <= 0.3) s.perle.splice(k, 1);
      }
    }
    // foglie, petali, coriandoli
    for (let i = cadenti.length - 1; i >= 0; i--) {
      const c = cadenti[i], y0 = c.y;
      c.t += dt;
      const ondeggia = c.tipo === "coriandolo" ? 18 : c.tipo === "petalo" ? 34 : 46;
      c.x += (Math.sin(c.t * 1.3 + c.f) * ondeggia + vento * (c.via ? 7 : 0.9)) * dt;
      c.y += c.vy * dt; c.rot += c.vr * dt;
      if (c.via) c.vy += 26 * dt;
      if (!c.via) {
        const s = cerca(c.x, y0, c.y, null);
        if (s && s.posate < (c.tipo === "coriandolo" ? 10 : 4) && posate.length < 60 && Math.abs(c.x - s.r.left) > s.rad && Math.abs(s.r.right - c.x) > s.rad) {
          posate.push({ s, dx: c.x - s.r.left, rot: c.rot, c, vita: c.tipo === "petalo" ? 10 : c.tipo === "coriandolo" ? 25 : 60 }); s.posate++; togli(cadenti, i); continue;
        }
        const terra = suolo(c.x);
        if (c.y >= terra - 2 && c.x > terreno.x0 && c.x < terreno.x1) {
          if (posate.length < (TELEFONO ? 40 : 90)) posate.push({ s: null, x: c.x, rot: c.rot, c, vita: c.tipo === "foglia" ? 90 : 14 });
          togli(cadenti, i); continue;
        }
      }
      if (c.y > A + 20 || c.x > L + 80 || c.x < -100) togli(cadenti, i);
    }
    for (let i = posate.length - 1; i >= 0; i--) {
      const p = posate[i];
      p.vita -= dt;
      if (p.s && !p.s.el.isConnected) p.vita = 0;
      if (p.vita <= 0) { if (p.s) p.s.posate--; togli(posate, i); }
    }
    if (E.foglie && t > tempi.raffica) { // una raffica d'autunno porta via le foglie posate
      tempi.raffica = t + caso(24000, 42000);
      for (let i = posate.length - 1; i >= 0; i--) {
        const p = posate[i];
        if (p.c.tipo !== "foglia" || Math.random() < 0.35) continue;
        if (p.s) p.s.posate--;
        const x = p.s ? p.s.r.left + p.dx : p.x, y = p.s ? p.s.r.top - 3 : suolo(p.x) - 3;
        cadenti.push({ ...p.c, x, y, vy: caso(-50, -15), vr: caso(3, 7), via: true });
        togli(posate, i);
      }
    }
    // sabbia, lucciole, cuori
    for (let i = granelli.length - 1; i >= 0; i--) { const g = granelli[i]; g.vita -= dt; g.vy += 60 * dt; g.x += g.vx * dt; g.y = Math.min(g.y + g.vy * dt, A - duna(g.x)); if (g.vita <= 0) togli(granelli, i); }
    for (const l of lucciole) { l.dir += caso(-1.6, 1.6) * dt; l.x += Math.cos(l.dir) * 15 * dt; l.y += Math.sin(l.dir) * 10 * dt; if (l.x < 0 || l.x > L || l.y < A * 0.3 || l.y > A - 8) l.dir += Math.PI; }
    for (let i = cuori.length - 1; i >= 0; i--) { const c = cuori[i]; c.y -= c.vy * dt; c.x += Math.sin(t / 900 + c.f) * 12 * dt; if (c.y < -20) togli(cuori, i); }
    // neve a terra: si scioglie se smette e non è sotto zero
    if (E.neve === 0) {
      const sciolgo = S.temperatura != null && S.temperatura <= 0 ? 0.02 : 0.22;
      for (const s of attive) for (let j = 0; j < s.n; j++) s.h[j] = Math.max(0, s.h[j] - sciolgo * dt);
      if (S.neveAlSuolo < 0.5) for (let j = 0; j < terreno.n; j++) terreno.h[j] = Math.max(0, terreno.h[j] - sciolgo * 0.8 * dt);
    }
    for (const s of attive) assesta(s, dt);
    cestino.pieno = Math.max(0, cestino.pieno - dt * (S.temperatura != null && S.temperatura <= 0 ? 0.001 : 0.004));
    pupazzo.fatto = E.pupazzo && libere.sx ? Math.min(1, pupazzo.fatto + dt / 14) : Math.max(0, pupazzo.fatto - dt / 30);
    muoviSpazzaneve(dt, t);
    muoviGranchio(dt, t);
    muoviConiglio(dt, t);
    // temporale
    if (E.lampi && t > lampo.prossimo) {
      lampo.prossimo = t + caso(5000, 15000);
      lampo.luce = caso(0.22, 0.36);
      lampo.saetta = saetta(caso(L * 0.12, L * 0.88));
      lampo.fino = t + 240;
    }
    lampo.luce = Math.max(0, lampo.luce - dt * 1.5);
    if (lampo.saetta && t > lampo.fino) lampo.saetta = null;
    // stelle cadenti (di più nelle notti degli sciami)
    const voltePiu = S.sciame ? S.sciame.volte : 1;
    if (E.stelle > 0.45 && t > tempi.cometa) {
      tempi.cometa = t + caso(11000, 26000) / voltePiu;
      if (cadenti_stelle.length < 3) {
        const ang = caso(0.35, 0.75), v = caso(520, 760);
        cadenti_stelle.push({ x: caso(L * 0.2, L * 1.05), y: caso(0, A * 0.32), vx: -Math.cos(ang) * v, vy: Math.sin(ang) * v, vita: caso(0.55, 0.95), dura: 0.9 });
      }
    }
    for (let i = cadenti_stelle.length - 1; i >= 0; i--) { const c = cadenti_stelle[i]; c.vita -= dt; c.x += c.vx * dt; c.y += c.vy * dt; if (c.vita <= 0) togli(cadenti_stelle, i); }
    if (NUBI.pronte) { // le nuvole vanno col vento vero (in pixel della trama al secondo)
      const v = (1 + Math.abs(E.vento) * 0.07) * (E.vento < 0 ? -1 : 1);
      for (const [st, k] of [[NUBI.cumuli, 1], [NUBI.cirri, 0.45], [NUBI.nebbia, 0.7]]) st.x = (((st.x - v * k * dt) % st.w) + st.w) % st.w;
    }
    muoviFeste(dt, t);
  }

  function perla(s, x) {
    if (!s.r) return;
    const rel = (x - s.r.left) / s.r.width;
    if (Math.min(x - s.r.left, s.r.right - x) < s.rad * 0.6) return;
    let vicina = null;
    for (const p of s.perle) if (Math.abs(p.x - rel) * s.r.width < 5) { vicina = p; break; }
    if (vicina) {
      vicina.r += 0.35;
      if (vicina.r > 3 && !vicina.v) vicina.v = (vicina.x < 0.5 ? -1 : 1) * caso(30, 55);
    } else if (s.perle.length < Math.min(8, s.n / 9)) s.perle.push({ x: rel, r: 1.1, v: 0 });
  }
  const pozzanghere = [];
  function dentroPozzanghera(x) { for (const p of pozzanghere) if (Math.abs(x - p.x) < p.w) return true; return false; }

  function saetta(x) {
    const p = [[x, 0]];
    let y = 0;
    while (y < A * caso(0.45, 0.7)) { y += caso(16, 38); x += caso(-28, 28); p.push([x, y]); }
    return p;
  }

  // Lo spazzaneve: quando a terra c'è troppa neve arriva da sinistra, la spinge con la lama e la
  // butta nel cestino (o se la porta via, se il cestino non c'è). Poi torna indietro.
  function muoviSpazzaneve(dt, t) {
    const sp = spazzaneve;
    if (terreno.tipo !== "neve" || !terreno.n) { sp.attivo = false; return; }
    const lama = 52 * SC;
    if (!sp.attivo) {
      let somma = 0, picco = 0;
      for (let j = 0; j < terreno.n; j++) { somma += terreno.h[j]; if (terreno.h[j] > picco) picco = terreno.h[j]; }
      const media = somma / terreno.n;
      if ((media > terreno.max() * 0.42 || picco > terreno.max() * 0.95) && t - sp.ultima > 16000) Object.assign(sp, { attivo: true, x: terreno.x0 - 80 * SC, fase: "va", carico: 0 });
      return;
    }
    const xc = xCestino(), fine = xc != null ? xc - 17 * SC : terreno.x1 + 120;
    if (sp.fase === "va") {
      const prima = sp.x + lama;
      sp.x += 70 * SC * dt;
      const ora = Math.min(sp.x + lama, terreno.x1);
      for (let j = terreno.col(Math.max(prima, terreno.x0)); j <= terreno.col(ora); j++) {
        if (terreno.x0 + j * terreno.w > ora) break;
        const via = Math.max(0, terreno.h[j] - 0.6);
        sp.carico += via; terreno.h[j] -= via;
      }
      if (sp.x + lama >= fine) {
        if (xc != null) { // la neve vola nel cestino
          const cx = xc;
          for (let k = 0; k < 14; k++) fiocchi.push({ x: fine + caso(-4, 4), y: A - caso(10, 22) * SC, r: caso(1.2, 2.4), vy: caso(-170, -110), vx: (cx - fine) * caso(1.4, 2.2), ox: 0, amp: 0, f: 0, t: 0, a: 0.95, cade: true, salta: null, nelCestino: true });
          cestino.pieno = Math.min(1, cestino.pieno + Math.sqrt(sp.carico) / 60);
          sp.fase = "ferma"; sp.attesa = 1.4; sp.carico = 0;
        } else if (sp.x > terreno.x1 + 10) { sp.attivo = false; sp.ultima = t; sp.carico = 0; }
      }
    } else if (sp.fase === "ferma") {
      sp.attesa -= dt;
      if (sp.attesa <= 0) sp.fase = "torna";
    } else {
      sp.x -= 110 * SC * dt;
      if (sp.x < terreno.x0 - 100 * SC) { sp.attivo = false; sp.ultima = t; }
    }
  }
  function muoviGranchio(dt, t) {
    const g = granchio;
    if (terreno.tipo !== "sabbia" || E.pioggia || FASI_BUIE.has(S.fase)) { g.attivo = false; return; }
    if (!g.attivo) {
      if (t > g.prossimo) { g.attivo = true; g.dir = Math.random() < 0.5 ? 1 : -1; g.x = g.dir > 0 ? terreno.x0 - 20 : terreno.x1 + 20; g.sosta = caso(2, 5); g.dove = caso(terreno.x0 + 60, terreno.x1 - 60); }
      return;
    }
    if (g.sosta > 0 && Math.abs(g.x - g.dove) < 3) { g.sosta -= dt; return; } // si ferma un attimo a guardarsi intorno
    g.x += g.dir * 34 * SC * dt;
    if (g.x < terreno.x0 - 30 || g.x > terreno.x1 + 30) { g.attivo = false; g.prossimo = t + caso(25000, 55000); }
  }
  function muoviConiglio(dt, t) {
    const c = coniglio;
    if (!E.f.has("pasqua") || FASI_BUIE.has(S.fase)) { c.attivo = false; return; }
    if (!c.attivo) {
      if (t > tempi.coniglio) { c.attivo = true; c.dir = Math.random() < 0.5 ? 1 : -1; c.x = c.dir > 0 ? terreno.x0 - 20 : terreno.x1 + 20; c.t = 0; }
      return;
    }
    c.t += dt; c.x += c.dir * 55 * SC * dt;
    if (c.x < terreno.x0 - 30 || c.x > terreno.x1 + 30) { c.attivo = false; tempi.coniglio = t + caso(20000, 40000); }
  }

  function muoviFeste(dt, t) {
    const f = E.f, buio = FASI_BUIE.has(S.fase);
    // fuochi d'artificio (Capodanno, Ferragosto)
    if (f.has("fuochi") && buio && t > tempi.razzo) {
      const ora = new Date(), mezzanotte = ora.getHours() === 0 && ora.getMinutes() < 20;
      tempi.razzo = t + (mezzanotte || S.prova ? caso(450, 1300) : caso(2500, 7000));
      if (razzi.length < 5) razzi.push({ x: caso(L * 0.12, L * 0.88), y: A + 5, vy: -caso(380, 520), alto: caso(A * 0.12, A * 0.42), col: scegli(LUCI_COLORI) });
    }
    for (let i = razzi.length - 1; i >= 0; i--) {
      const r = razzi[i];
      r.y += r.vy * dt; r.vy += 90 * dt;
      if (r.y <= r.alto || r.vy >= -40) {
        const n = TELEFONO ? 44 : 80, forza = caso(170, 270) * SC, doppio = Math.random() < 0.3 ? scegli(LUCI_COLORI) : null;
        for (let k = 0; k < n; k++) {
          const a = (k / n) * DUE_PI + caso(-0.05, 0.05), v = forza * caso(0.75, 1);
          scintille.push({ x: r.x, y: r.y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, vita: caso(1.1, 1.7), col: doppio && k % 2 ? doppio : r.col });
        }
        lampiFuochi.push({ x: r.x, y: r.y, vita: 0.35, col: r.col });
        togli(razzi, i);
      }
    }
    for (let i = lampiFuochi.length - 1; i >= 0; i--) { lampiFuochi[i].vita -= dt; if (lampiFuochi[i].vita <= 0) togli(lampiFuochi, i); }
    for (let i = scintille.length - 1; i >= 0; i--) {
      const p = scintille[i];
      p.vita -= dt; p.vx *= 1 - 1.4 * dt; p.vy = p.vy * (1 - 1.4 * dt) + 70 * dt; p.x += p.vx * dt; p.y += p.vy * dt;
      if (p.vita <= 0) togli(scintille, i);
    }
    // pipistrelli (Halloween)
    if (f.has("halloween") && (buio || S.fase === "tramonto") && t > tempi.pipistrello && pipistrelli.length < (TELEFONO ? 3 : 6)) {
      tempi.pipistrello = t + caso(1500, 5000);
      const dir = Math.random() < 0.5 ? 1 : -1;
      pipistrelli.push({ x: dir > 0 ? -20 : L + 20, y: caso(A * 0.08, A * 0.45), dir, v: caso(70, 130), f: caso(0, 7), s: caso(0.7, 1.2) * SC });
    }
    for (let i = pipistrelli.length - 1; i >= 0; i--) {
      const b = pipistrelli[i];
      b.x += b.dir * b.v * dt; b.y += Math.sin(t / 300 + b.f) * 30 * dt;
      if (b.x < -40 || b.x > L + 40) togli(pipistrelli, i);
    }
    // slitta di Babbo Natale, la Befana, le Frecce tricolori
    if (!viaggio) {
      let tipo = null;
      if (f.has("slitta") && buio && t > tempi.slitta) tipo = "slitta";
      else if (f.has("befana") && (buio || S.fase === "tramonto") && t > tempi.slitta) tipo = "befana";
      else if (f.has("frecce") && S.fase === "giorno" && t > tempi.frecce) tipo = "frecce";
      if (tipo) {
        const luna = S.luna && S.luna.pos, y = luna ? luna.y * A + caso(-10, 10) : caso(A * 0.12, A * 0.3);
        viaggio = { tipo, x: tipo === "frecce" ? -60 : L + 80, y, x0: tipo === "frecce" ? -60 : L + 80, v: tipo === "frecce" ? 260 : 120, t: 0, scie: [] };
        if (tipo === "frecce") tempi.frecce = t + 150000; else tempi.slitta = t + caso(45000, 80000);
      }
    } else {
      viaggio.t += dt;
      viaggio.x += (viaggio.tipo === "frecce" ? 1 : -1) * viaggio.v * SC * dt;
      viaggio.y += Math.sin(viaggio.t * 1.4) * 8 * dt - (viaggio.tipo === "frecce" ? 0 : 6 * dt);
      if (viaggio.tipo !== "frecce" && Math.random() < 0.6) viaggio.scie.push({ x: viaggio.x + 30 * SC, y: viaggio.y + caso(-2, 6), vita: 1.2 });
      for (let i = viaggio.scie.length - 1; i >= 0; i--) { viaggio.scie[i].vita -= dt; viaggio.scie[i].y += 10 * dt; if (viaggio.scie[i].vita <= 0) togli(viaggio.scie, i); }
      if (viaggio.x < -200 || viaggio.x > L + 1400) viaggio = null;
    }
  }
  const LUCI_COLORI = ["255,90,90", "255,210,90", "120,240,140", "120,180,255", "255,140,230", "255,255,255"];

  // ================================================================ disegno: il cielo (dietro a tutto)
  const buio = () => FASI_BUIE.has(S.fase);

  function disegnaLuna(g, x, y, R, l) {
    const k = limita(l.fraz, 0, 1), ang = Math.atan2(l.verso.y, l.verso.x), giorno = S.fase === "giorno";
    const ombra = l.ombra, rosso = ombra ? limita(ombra.umbra, 0, 1) : 0;
    // alone, più forte con la Luna piena
    g.globalAlpha = (giorno ? 0.12 : 0.18 + 0.4 * k) * (1 - rosso * 0.7);
    g.drawImage(BAGLIORE_CALDO, x - R * 5, y - R * 5, R * 10, R * 10);
    g.globalAlpha = 1;
    g.save(); g.translate(x, y);
    // parte in ombra: appena visibile (luce cinerea), si intravedono i mari
    const giro = l.giro || 0;
    g.save(); g.rotate(giro); g.globalAlpha = giorno ? 0.05 : 0.11; g.drawImage(LUNA_TEX, -R, -R, R * 2, R * 2); g.restore();
    g.globalAlpha = giorno ? 0.7 : 1;
    // parte illuminata, girata verso il Sole
    g.rotate(ang);
    g.beginPath();
    for (let i = 0; i <= 24; i++) { const a = -Math.PI / 2 + (i / 24) * Math.PI; g.lineTo(R * Math.cos(a), R * Math.sin(a)); }
    for (let i = 24; i >= 0; i--) { const a = -Math.PI / 2 + (i / 24) * Math.PI; g.lineTo((1 - 2 * k) * R * Math.cos(a), R * Math.sin(a)); }
    g.closePath();
    g.clip();
    g.rotate(giro - ang);
    g.drawImage(LUNA_TEX, -R, -R, R * 2, R * 2);
    if (giorno) { g.fillStyle = "rgba(170,195,240,.28)"; g.fillRect(-R, -R, R * 2, R * 2); } // di giorno è velata d'azzurro
    g.restore();
    g.globalAlpha = 1;
    // eclissi: l'ombra della Terra, rossa dentro (la «Luna di sangue»)
    if (ombra) {
      g.save(); g.translate(x, y);
      g.beginPath(); g.arc(0, 0, R + 0.5, 0, DUE_PI); g.clip();
      const ox = ombra.x * R, oy = ombra.y * R;
      g.fillStyle = "rgba(8,6,16,.28)"; g.beginPath(); g.arc(ox, oy, ombra.rp * R, 0, DUE_PI); g.fill();
      const u = g.createRadialGradient(ox, oy, 0, ox, oy, ombra.ru * R);
      u.addColorStop(0, "rgba(70,14,8,.84)"); u.addColorStop(0.82, "rgba(160,46,20,.74)"); u.addColorStop(0.97, "rgba(200,80,40,.6)"); u.addColorStop(1, "rgba(200,80,40,0)");
      g.fillStyle = u; g.beginPath(); g.arc(ox, oy, ombra.ru * R, 0, DUE_PI); g.fill();
      g.restore();
      if (rosso > 0.98) { g.globalAlpha = 0.35; g.drawImage(ALONE_ROSSO, x - R * 3, y - R * 3, R * 6, R * 6); g.globalAlpha = 1; }
    }
  }
  const ALONE_SOLE = alone("255,236,180"), ALONE_TRAMONTO = alone("255,124,64"), ALONE_ROSSO = alone("200,60,30"), ALONE_CORONA = alone("235,240,255");
  function disegnaSole(g, x, y, R, s) {
    const h = s.alt * DEG, basso = limita(1 - h / 12, 0, 1), ecl = s.eclissi, coperto = ecl ? ecl.coperto : 0;
    const vela = 1 - limita(E.nuvole, 0, 1) * 0.85, spento = 1 - coperto * 0.96;
    const schiaccia = 1 - 0.16 * limita(1 - h / 1.5, 0, 1); // la rifrazione lo appiattisce sull'orizzonte
    if (E.nuvole > 0.85 && !ecl) return; // col cielo coperto il disco non si vede: resta solo il chiarore
    g.save(); g.translate(x, y); g.scale(1, schiaccia);
    const d = g.createRadialGradient(0, 0, 0, 0, 0, R);
    d.addColorStop(0, basso > 0.88 ? "#ffc48c" : basso > 0.7 ? "#ffe2b0" : "#ffffff");
    d.addColorStop(0.75, basso > 0.85 ? "#ff8c3c" : basso > 0.55 ? "#ffc27a" : "#fffaf0");
    d.addColorStop(1, basso > 0.55 ? "rgba(255,110,50,.7)" : "rgba(255,246,225,.75)");
    g.fillStyle = d; g.beginPath(); g.arc(0, 0, R, 0, DUE_PI); g.fill();
    g.restore();
    if (ecl) { // la Luna davanti al Sole
      if (coperto > 0.97) { // la corona, visibile solo con la totalità
        g.globalAlpha = 0.9;
        g.drawImage(ALONE_CORONA, x - R * 4, y - R * 4, R * 8, R * 8);
        g.strokeStyle = "rgba(240,244,255,.45)"; g.lineWidth = 1;
        for (let i = 0; i < 18; i++) { const a = (i / 18) * DUE_PI; g.beginPath(); g.moveTo(x + Math.cos(a) * R, y + Math.sin(a) * R); g.lineTo(x + Math.cos(a) * R * (1.6 + (i % 3) * 0.4), y + Math.sin(a) * R * (1.6 + (i % 3) * 0.4)); g.stroke(); }
      }
      g.globalAlpha = 1;
      g.fillStyle = "#0a0d1c"; g.beginPath(); g.arc(x + ecl.x * R, y + ecl.y * R, ecl.r * R, 0, DUE_PI); g.fill();
    }
    g.globalAlpha = 1;
  }

  // Il bagliore del Sole va sopra le nuvole: quelle davanti al Sole si accendono (come nelle foto).
  function bagliore(g, x, y, R, s) {
    const h = s.alt * DEG, basso = limita(1 - h / 12, 0, 1), coperto = s.eclissi ? s.eclissi.coperto : 0;
    const vela = 1 - limita(E.nuvole, 0, 1) * 0.6, spento = 1 - coperto * 0.96;
    const al = basso > 0.55 ? ALONE_TRAMONTO : ALONE_SOLE;
    g.globalCompositeOperation = "lighter";
    if (E.nuvole > 0.85 || E.nebbia) { // dietro le nuvole spesse o nella nebbia: un chiarore largo e diffuso
      g.globalAlpha = 0.16 * spento; g.drawImage(al, x - R * 20, y - R * 20, R * 40, R * 40);
      g.globalCompositeOperation = "source-over"; g.globalAlpha = 1; return;
    }
    g.globalAlpha = 0.4 * vela * spento; g.drawImage(al, x - R * 16, y - R * 16, R * 32, R * 32);
    g.globalAlpha = 0.6 * vela * spento; g.drawImage(al, x - R * 4.5, y - R * 4.5, R * 9, R * 9);
    g.globalAlpha = 0.5 * vela * spento; g.drawImage(basso > 0.55 ? ALONE_TRAMONTO : STELLA, x - R * 1.6, y - R * 1.6, R * 3.2, R * 3.2);
    g.globalCompositeOperation = "source-over"; g.globalAlpha = 1;
  }
  function disegnaCielo(t) {
    const g = cd, pieno = cieloPieno() && T;
    if (pieno) {
      g.drawImage(CIELO, 0, 0, L, A);
      if (!motivoGrana) motivoGrana = g.createPattern(GRANA, "repeat");
      g.globalAlpha = 0.022; g.fillStyle = motivoGrana; g.fillRect(0, 0, L, A); g.globalAlpha = 1;
    }
    const ecl = S.sole && S.sole.eclissi ? S.sole.eclissi.coperto : 0;
    if (ecl > 0.2) { g.fillStyle = `rgba(4,6,18,${Math.pow(ecl, 2.2) * 0.8})`; g.fillRect(0, 0, L, A); }
    const vedoStelle = Math.max(E.stelle, ecl > 0.96 ? 0.7 : 0);
    if (vedoStelle > 0) {
      for (const s of stelle) {
        // vicino all'orizzonte l'aria le fa tremolare di più e le spegne un po'
        const basso = s.y / (A * ORIZZONTE), trem = 0.25 + 0.45 * basso;
        const a = vedoStelle * (1 - trem + trem * (0.5 + 0.5 * Math.sin((t / 1000) * s.v * (1 + basso) + s.f))) * (1 - basso * 0.45);
        if (a < 0.04) continue;
        if (s.r > 1) { g.globalAlpha = a; g.drawImage(STELLA, s.x - s.r * 2.6, s.y - s.r * 2.6, s.r * 5.2, s.r * 5.2); g.globalAlpha = 1; }
        else { g.fillStyle = `rgba(${s.col},${a * 0.9})`; g.fillRect(s.x, s.y, s.r * 1.3, s.r * 1.3); }
      }
    }
    for (const c of cadenti_stelle) {
      const lx = c.x - c.vx * 0.16, ly = c.y - c.vy * 0.16;
      const gr = g.createLinearGradient(c.x, c.y, lx, ly);
      gr.addColorStop(0, `rgba(255,255,255,${Math.min(1, c.vita * 2) * vedoStelle})`); gr.addColorStop(1, "rgba(255,255,255,0)");
      g.strokeStyle = gr; g.lineWidth = 1.3; g.beginPath(); g.moveTo(c.x, c.y); g.lineTo(lx, ly); g.stroke();
    }
    const R = (TELEFONO ? 15 : 21) * (S.luna && S.luna.alt < 0.2 ? 1.12 : 1);
    if (S.luna && E.nuvole < 0.97) {
      g.globalAlpha = 1 - E.nuvole * 0.5;
      disegnaLuna(g, S.luna.pos.x * L, S.luna.pos.y * A, R, S.luna);
      g.globalAlpha = 1;
    }
    if (S.sole) disegnaSole(g, S.sole.pos.x * L, S.sole.pos.y * A, TELEFONO ? 13 : 17, S.sole, t);
    if (pieno && NUBI.pronte) {
      const cima = -A * 0.04, orizz = E.nuvole > 0.85 ? A + 24 : A * (ORIZZONTE + 0.1); // coperto: le nuvole arrivano fino in fondo
      if (NUBI.vediCirri) disegnaStrato(g, NUBI.cirri, cima, A * 0.62, L * 1.5);
      if (NUBI.vediCumuli) disegnaStrato(g, NUBI.cumuli, cima, orizz, L * 1.3);
      // foschia verso l'orizzonte: le cose lontane sbiadiscono nell'aria
      const f = T.foschia, fo = g.createLinearGradient(0, A * 0.55, 0, A);
      fo.addColorStop(0, `rgba(${f[0] | 0},${f[1] | 0},${f[2] | 0},0)`); fo.addColorStop(0.55, `rgba(${f[0] | 0},${f[1] | 0},${f[2] | 0},${0.16 + T.nub * 0.12})`); fo.addColorStop(1, `rgba(${f[0] | 0},${f[1] | 0},${f[2] | 0},${0.1 + T.nub * 0.1})`);
      g.fillStyle = fo; g.fillRect(0, A * 0.55, L, A * 0.45);
    }
    if (S.sole) bagliore(g, S.sole.pos.x * L, S.sole.pos.y * A, TELEFONO ? 13 : 17, S.sole);
    if (lampo.saetta) {
      g.strokeStyle = "rgba(240,244,255,.95)"; g.lineWidth = 2; g.shadowColor = "#b8c8ff"; g.shadowBlur = 16;
      g.beginPath(); lampo.saetta.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.stroke();
      g.shadowBlur = 0;
    }
    if (E.nebbia && pieno && NUBI.pronte) {
      const st = NUBI.nebbia, x0 = st.x;
      disegnaStrato(g, st, A * 0.3, A + 10, L * 1.6);
      st.x = (x0 + st.w * 0.43) % st.w; g.globalAlpha = 0.6; disegnaStrato(g, st, A * 0.5, A + 10, L * 1.1); g.globalAlpha = 1;
      st.x = x0;
    }
  }

  function disegnaFeste(t) {
    const g = cd, f = E.f;
    if (f.has("natale")) disegnaLuci(t);
    if (scintille.length || razzi.length) {
      g.globalCompositeOperation = "lighter";
      for (const r of razzi) { g.fillStyle = `rgba(${r.col},.9)`; g.fillRect(r.x - 1, r.y, 2, 7); g.globalAlpha = 0.5; g.drawImage(LUCI[1], r.x - 6, r.y - 2, 12, 12); g.globalAlpha = 1; }
      for (const l of lampiFuochi) { g.globalAlpha = l.vita / 0.35 * 0.6; g.drawImage(LUCI[5], l.x - 60, l.y - 60, 120, 120); }
      g.globalAlpha = 1; g.lineWidth = 1.6; g.lineCap = "round";
      for (const p of scintille) {
        const a = Math.min(1, p.vita / 0.8);
        g.strokeStyle = `rgba(${p.col},${a})`; g.beginPath(); g.moveTo(p.x, p.y); g.lineTo(p.x - p.vx * 0.045, p.y - p.vy * 0.045); g.stroke();
        if (p.vita < 0.5 && Math.random() < 0.3) { g.fillStyle = `rgba(255,255,255,${a})`; g.fillRect(p.x, p.y, 1.4, 1.4); } // scintillio
      }
      g.globalCompositeOperation = "source-over";
    }
    for (const b of pipistrelli) {
      const ala = Math.sin(t / 70 + b.f) * 0.9;
      g.save(); g.translate(b.x, b.y); g.scale(b.s * b.dir, b.s);
      g.fillStyle = "#14101c";
      g.beginPath(); g.ellipse(0, 0, 3.4, 4.4, 0, 0, DUE_PI); g.fill();
      for (const l of [-1, 1]) {
        g.beginPath(); g.moveTo(0, -1); g.quadraticCurveTo(l * 8, -8 * ala - 2, l * 16, -4 * ala); g.quadraticCurveTo(l * 12, 1, l * 9, 3 - ala); g.quadraticCurveTo(l * 6, 1, l * 4, 3); g.closePath(); g.fill();
      }
      g.beginPath(); g.moveTo(-2, -3.5); g.lineTo(-1.2, -6.5); g.lineTo(-0.4, -3.6); g.moveTo(2, -3.5); g.lineTo(1.2, -6.5); g.lineTo(0.4, -3.6); g.fill();
      g.restore();
    }
    for (const c of cuori) { g.globalAlpha = limita((c.y / A) * 1.4, 0, 0.8); cuore(g, c.x, c.y, c.s, "#ff5f8f"); }
    g.globalAlpha = 1;
    if (viaggio) disegnaViaggio(t);
  }
  function cuore(g, x, y, s, col) {
    g.fillStyle = col; g.beginPath(); g.moveTo(x, y + s * 0.9);
    g.bezierCurveTo(x - s * 1.6, y - s * 0.1, x - s * 0.7, y - s * 1.3, x, y - s * 0.45);
    g.bezierCurveTo(x + s * 0.7, y - s * 1.3, x + s * 1.6, y - s * 0.1, x, y + s * 0.9); g.fill();
  }
  const COLORI_LAMPADINE = ["255,58,52", "255,176,40", "60,210,100", "70,140,255", "255,96,200"];
  const LAMPADINE = COLORI_LAMPADINE.map((c) => sprite(36, 64, (g) => { // disegnate al doppio: nitide anche sugli schermi densi
    const [r, v, b] = c.split(",").map(Number);
    g.fillStyle = "#1d2a1f"; g.beginPath(); g.roundRect(11, 0, 14, 15, 3); g.fill();          // portalampada
    g.fillStyle = "rgba(255,255,255,.18)"; g.fillRect(13, 2, 3, 11);
    g.beginPath(); g.moveTo(9, 14); g.bezierCurveTo(4, 26, 5, 46, 18, 62); g.bezierCurveTo(31, 46, 32, 26, 27, 14); g.closePath();
    const vetro = g.createRadialGradient(18, 34, 1, 18, 34, 22);
    vetro.addColorStop(0, `rgb(${Math.min(255, r + 120)},${Math.min(255, v + 120)},${Math.min(255, b + 120)})`);
    vetro.addColorStop(0.45, `rgb(${r},${v},${b})`); vetro.addColorStop(1, `rgb(${r * 0.45 | 0},${v * 0.45 | 0},${b * 0.45 | 0})`);
    g.fillStyle = vetro; g.fill();
    g.fillStyle = "rgba(255,255,255,.55)"; g.beginPath(); g.ellipse(13, 28, 2.2, 7, -0.15, 0, DUE_PI); g.fill(); // riflesso sul vetro
  }));
  const ALONI_LAMPADINE = COLORI_LAMPADINE.map((c) => alone(c));
  const fila = { a: 0, b: 0 };
  function misuraFila() { // il festone sta tra i pulsanti in alto, mai sopra il nome o le icone
    let a = terreno.x0 + 10, b = terreno.x1 - 10;
    const testa = document.querySelector(".area-principale > header") || document.querySelector("header:not(.imp-pagina-testa)");
    if (testa && testa.offsetParent) {
      for (const el of testa.querySelectorAll("button, .marchio, a")) {
        if (!el.offsetParent) continue;
        const r = el.getBoundingClientRect();
        if (r.width < 2 || r.top > 46) continue;
        if (r.left + r.width / 2 < (a + b) / 2) a = Math.max(a, r.right + 16); else b = Math.min(b, r.left - 16);
      }
    }
    fila.a = a; fila.b = b;
  }
  function disegnaLuci(t) {
    const g = cd, a = fila.a, b = fila.b;
    if (b - a < 160) return;
    const campate = Math.max(1, Math.round((b - a) / (TELEFONO ? 170 : 240))), largo = (b - a) / campate, cala = TELEFONO ? 9 : 13;
    const filo = (x) => { const c = Math.min(campate - 1, Math.floor((x - a) / largo)), u = (x - a - c * largo) / largo; return 2 + cala * 4 * u * (1 - u); };
    const pendenza = (x) => { const c = Math.min(campate - 1, Math.floor((x - a) / largo)), u = (x - a - c * largo) / largo; return (cala * 4 * (1 - 2 * u)) / largo; };
    g.lineCap = "round";
    for (const [w, col] of [[1.8, "rgba(14,22,16,.95)"], [0.6, "rgba(120,140,120,.35)"]]) {
      g.strokeStyle = col; g.lineWidth = w; g.beginPath();
      for (let x = a; x <= b; x += 4) (x === a ? g.moveTo(x, filo(x)) : g.lineTo(x, filo(x)));
      g.stroke();
    }
    const passo = TELEFONO ? 26 : 30, lw = TELEFONO ? 7 : 9, lh = lw * (64 / 36), giorno = S.fase === "giorno" ? 0.55 : 1;
    const luci = [];
    for (let x = a + passo / 2, k = 0; x < b - 4; x += passo, k++) {
      const y = filo(x), ang = Math.atan(pendenza(x)) * 0.6 + Math.sin(t / 1500 + k * 0.7) * 0.05;
      const acceso = 0.78 + 0.22 * Math.sin(t / 1100 + k * 2.3) * Math.sin(t / 2700 + k); // respira piano, come le lampadine vere
      g.save(); g.translate(x, y); g.rotate(ang);
      g.drawImage(LAMPADINE[k % 5], -lw / 2, -1, lw, lh);
      g.restore();
      luci.push([x - Math.sin(ang) * lh * 0.6, y + Math.cos(ang) * lh * 0.6, k % 5, acceso]);
    }
    g.globalCompositeOperation = "lighter";
    for (const [x, y, c, acceso] of luci) {
      g.globalAlpha = 0.55 * acceso * giorno; g.drawImage(ALONI_LAMPADINE[c], x - lw * 2.4, y - lw * 2.4, lw * 4.8, lw * 4.8);
      g.globalAlpha = 0.5 * acceso; g.drawImage(STELLA, x - lw * 0.45, y - lw * 0.45, lw * 0.9, lw * 0.9);
    }
    g.globalAlpha = 1; g.globalCompositeOperation = "source-over";
  }
  function disegnaViaggio(t) {
    const g = cd, v = viaggio, s = SC;
    for (const p of v.scie) { g.globalAlpha = p.vita / 1.2 * 0.8; g.drawImage(LUCI[1], p.x - 4, p.y - 4, 8, 8); }
    g.globalAlpha = 1;
    g.save(); g.translate(v.x, v.y); g.scale(s, s);
    const col = buio() ? "#141322" : "#2a2a3a";
    if (v.tipo === "slitta") {
      g.fillStyle = col; g.strokeStyle = col; g.lineWidth = 1.2;
      for (let r = 0; r < 3; r++) { // le renne
        const rx = -26 - r * 24, salto = Math.sin(t / 160 + r) * 2;
        g.beginPath(); g.ellipse(rx, salto, 8, 3.6, 0, 0, DUE_PI); g.fill();
        g.beginPath(); g.moveTo(rx - 6, salto - 1); g.lineTo(rx - 10, salto - 7); g.lineTo(rx - 13, salto - 7); g.stroke();
        g.beginPath(); g.moveTo(rx - 11, salto - 8); g.lineTo(rx - 9, salto - 12); g.moveTo(rx - 12, salto - 8); g.lineTo(rx - 15, salto - 12); g.stroke();
        for (const z of [-5, 5]) { g.beginPath(); g.moveTo(rx + z, salto + 2); g.lineTo(rx + z + Math.sin(t / 90 + r) * 2.5, salto + 7); g.stroke(); }
        if (r === 2) { g.fillStyle = "#ff3b3b"; g.beginPath(); g.arc(rx - 13.5, salto - 6.5, 1.5, 0, DUE_PI); g.fill(); g.fillStyle = col; }
      }
      g.beginPath(); g.moveTo(-18, 0); g.lineTo(-8, 1); g.stroke();
      g.beginPath(); g.moveTo(-8, -4); g.lineTo(14, -4); g.lineTo(16, 4); g.lineTo(-6, 4); g.closePath(); g.fill(); // slitta
      g.beginPath(); g.moveTo(-10, 7); g.quadraticCurveTo(4, 9, 19, 6); g.stroke();
      g.beginPath(); g.arc(4, -8, 4.5, 0, DUE_PI); g.fill(); g.beginPath(); g.arc(9, -9, 4, 0, DUE_PI); g.fill(); // Babbo e il sacco
    } else if (v.tipo === "befana") {
      g.strokeStyle = col; g.lineWidth = 1.6;
      g.beginPath(); g.moveTo(-22, 3); g.lineTo(18, -1); g.stroke();
      g.fillStyle = col; g.beginPath(); g.moveTo(18, -1); g.lineTo(30, -5); g.lineTo(30, 4); g.closePath(); g.fill(); // saggina
      g.beginPath(); g.moveTo(-6, 1); g.quadraticCurveTo(-2, -12, 6, 1); g.fill(); // gonna
      g.beginPath(); g.arc(-1, -10, 3.4, 0, DUE_PI); g.fill();
      g.beginPath(); g.moveTo(-6, -11); g.lineTo(4, -13); g.lineTo(-3, -21); g.closePath(); g.fill(); // cappello
      g.beginPath(); g.moveTo(-3, -5); g.lineTo(-10, -2); g.stroke();
    } else {
      const colori = ["rgba(40,170,80,", "rgba(245,245,245,", "rgba(230,50,60,"];
      for (let k = 0; k < 3; k++) {
        const y = (k - 1) * 9, gr = g.createLinearGradient(-(v.x - v.x0) / s, y, 0, y);
        gr.addColorStop(0, colori[k] + "0)"); gr.addColorStop(1, colori[k] + ".75)");
        g.strokeStyle = gr; g.lineWidth = 6; g.lineCap = "round"; g.beginPath(); g.moveTo(-(v.x - v.x0) / s, y); g.lineTo(-6, y); g.stroke();
        g.fillStyle = "#3a4a6a"; g.beginPath(); g.moveTo(4, y); g.lineTo(-8, y - 4); g.lineTo(-6, y); g.lineTo(-8, y + 4); g.closePath(); g.fill();
      }
    }
    g.restore();
  }

  // ================================================================ disegno: il terreno (dietro alla casella)
  function disegnaSuolo(t) {
    const g = cd, x0 = terreno.x0, x1 = terreno.x1, notte = buio();
    pozzanghere.length = 0;
    if (E.pozzanghere) {
      for (let x = x0 + 70; x < x1 - 40; x += 260) pozzanghere.push({ x: x + Math.sin(x) * 40, w: 34 + (x % 37) });
      for (const p of pozzanghere) {
        const gr = g.createLinearGradient(0, A - 8 * SC, 0, A);
        gr.addColorStop(0, notte ? "rgba(120,140,190,.28)" : "rgba(160,185,230,.32)"); gr.addColorStop(1, "rgba(80,100,150,.12)");
        g.fillStyle = gr; g.beginPath(); g.ellipse(p.x, A - 3 * SC, p.w, 5 * SC, 0, 0, DUE_PI); g.fill();
        g.fillStyle = "rgba(255,255,255,.14)"; g.fillRect(p.x - p.w * 0.45, A - 5 * SC, p.w * 0.5, 1);
      }
      g.strokeStyle = "rgba(200,215,255,.45)"; g.lineWidth = 0.8;
      for (const c of cerchi) { g.globalAlpha = c.vita / 0.7; g.beginPath(); g.ellipse(c.x, c.y, c.r * 1.8, c.r * 0.45, 0, 0, DUE_PI); g.stroke(); }
      g.globalAlpha = 1;
    }
    if (terreno.tipo === "sabbia") disegnaSabbia(t);
    if (terreno.tipo === "erba") disegnaPrato(t);
    if (terreno.tipo === "neve") {
      if (spazzaneve.attivo) disegnaSpazzaneve(t);
      let pieno = false;
      for (let j = 0; j < terreno.n; j++) if (terreno.h[j] > 0.3) { pieno = true; break; }
      if (pieno) {
        const gr = g.createLinearGradient(0, A - terreno.max(), 0, A);
        gr.addColorStop(0, notte ? "#dfe6f6" : "#f7f9ff"); gr.addColorStop(1, notte ? "#aeb9d4" : "#d9e1f2");
        g.fillStyle = gr; g.beginPath(); g.moveTo(x0, A);
        for (let j = 0; j < terreno.n; j++) g.lineTo(x0 + (j + 0.5) * terreno.w, A - terreno.h[j]);
        g.lineTo(x1, A); g.closePath(); g.fill();
      }
      if (pupazzo.fatto > 0 && libere.sx) disegnaPupazzo(libere.sx.a + Math.min(64, (libere.sx.b - libere.sx.a) / 2) * SC, t);
      if (xCestino() != null && (pieno || spazzaneve.attivo || cestino.pieno > 0.02)) disegnaCestino(xCestino());
    }
    if (E.f.has("halloween") && libere.sx) disegnaZucca(libere.sx.a + 30 * SC, t, 1);
    if (E.f.has("halloween") && libere.dx) disegnaZucca(libere.dx.b - 34 * SC, t, 0.8);
    // foglie e petali posati a terra
    for (const p of posate) if (!p.s) { g.globalAlpha = Math.min(1, p.vita / 2); cosa(g, p.x, suolo(p.x) - 1.5, p.c, p.rot, 0.45); }
    g.globalAlpha = 1;
    if (schizzi.length) { g.fillStyle = "rgba(190,210,255,.7)"; for (const p of schizzi) if (!p.s) g.fillRect(p.x, p.y, 1.5, 1.5); }
    if (lucciole.length) {
      for (const l of lucciole) { g.globalAlpha = 0.15 + 0.85 * Math.max(0, Math.sin(t / 650 + l.f)); g.drawImage(BAGLIORE, l.x - 14, l.y - 14, 28, 28); }
      g.globalAlpha = 1;
    }
  }

  function disegnaSpazzaneve(t) {
    const sp = spazzaneve, g = cd;
    g.save(); g.translate(sp.x, A); g.scale(SC, SC);
    if (buio()) { // fari
      const f = g.createLinearGradient(50, -10, 190, -10);
      f.addColorStop(0, "rgba(255,240,180,.4)"); f.addColorStop(1, "rgba(255,240,180,0)");
      g.fillStyle = f; g.beginPath(); g.moveTo(44, -15); g.lineTo(190, -36); g.lineTo(190, 2); g.closePath(); g.fill();
    }
    if (sp.fase === "va" && sp.carico > 1) { // la neve spinta davanti alla lama
      const h = Math.min(22, 3 + Math.sqrt(sp.carico) * 0.9);
      g.fillStyle = "#f2f6ff"; g.beginPath(); g.moveTo(49, 0); g.quadraticCurveTo(52, -h * 1.25, 64 + h * 0.5, 0); g.closePath(); g.fill();
    }
    g.fillStyle = "#e39a2f"; g.beginPath(); g.roundRect(2, -22, 38, 15, 3); g.fill();          // carrozzeria
    g.fillStyle = "#c27c1e"; g.fillRect(2, -11, 38, 4);
    g.fillStyle = "#2b2f3a"; g.fillRect(4, -16, 4, 2); g.fillRect(34, -16, 4, 2);              // griglie
    g.fillStyle = "#e9a23b"; g.beginPath(); g.roundRect(7, -35, 20, 14, [4, 4, 0, 0]); g.fill(); // cabina
    g.fillStyle = buio() ? "#ffe9a8" : "#a9d8ff"; g.beginPath(); g.roundRect(10, -32, 14, 8, 2); g.fill();
    if (E.neve > 0) { g.fillStyle = "#f5f8ff"; g.beginPath(); g.roundRect(7, -37, 20, 3, 2); g.fill(); } // neve sul tetto
    const lampeggia = Math.sin(t / 120) > 0;                                                       // lampeggiante
    g.fillStyle = lampeggia ? "#ff9d2e" : "#8a4b10"; g.beginPath(); g.roundRect(14, -41, 6, 4, 1.5); g.fill();
    if (lampeggia) { g.globalAlpha = 0.45; g.drawImage(BAGLIORE_CALDO, -3, -57, 40, 40); g.globalAlpha = 1; }
    g.fillStyle = "#aeb6c4"; g.beginPath(); g.moveTo(40, -20); g.lineTo(50, -24); g.lineTo(52, -1); g.lineTo(40, -3); g.closePath(); g.fill(); // lama
    g.strokeStyle = "#7c8595"; g.lineWidth = 1; g.stroke();
    const giro = (sp.x / 5) % DUE_PI;
    for (const cx of [11, 31]) {                                                                   // ruote
      g.fillStyle = "#1f2128"; g.beginPath(); g.arc(cx, -5, 5.6, 0, DUE_PI); g.fill();
      g.fillStyle = "#8e96a6"; g.beginPath(); g.arc(cx, -5, 2, 0, DUE_PI); g.fill();
      g.strokeStyle = "#8e96a6"; g.lineWidth = 1.2; g.beginPath(); g.moveTo(cx + Math.cos(giro) * 4, -5 + Math.sin(giro) * 4); g.lineTo(cx - Math.cos(giro) * 4, -5 - Math.sin(giro) * 4); g.stroke();
    }
    g.restore();
  }
  function disegnaCestino(x) {
    const g = cd, s = SC, w = 26 * s, h = 30 * s, y = A - h;
    g.save();
    const corpo = g.createLinearGradient(x - w / 2, 0, x + w / 2, 0);
    corpo.addColorStop(0, "#5d6676"); corpo.addColorStop(0.45, "#a6afbe"); corpo.addColorStop(1, "#4d5563");
    g.fillStyle = corpo; g.beginPath(); g.moveTo(x - w / 2, y); g.lineTo(x + w / 2, y); g.lineTo(x + w * 0.42, A); g.lineTo(x - w * 0.42, A); g.closePath(); g.fill();
    g.strokeStyle = "rgba(30,35,45,.45)"; g.lineWidth = 1;
    for (let k = 1; k < 4; k++) { const xx = x - w / 2 + (w * k) / 4; g.beginPath(); g.moveTo(xx, y + 3); g.lineTo(xx + (x - xx) * 0.16, A - 2); g.stroke(); }
    g.fillStyle = "#8a93a3"; g.beginPath(); g.roundRect(x - w / 2 - 2, y - 3 * s, w + 4, 4 * s, 2); g.fill();  // bordo
    if (cestino.pieno > 0.02) { // la neve dentro, che spunta sopra
      const cima = Math.min(1, cestino.pieno) * 12 * s;
      g.fillStyle = buio() ? "#e2e8f6" : "#f7f9ff";
      g.beginPath(); g.moveTo(x - w / 2, y - 2 * s); g.quadraticCurveTo(x - w * 0.2, y - 2 * s - cima * 1.2, x, y - 2 * s - cima); g.quadraticCurveTo(x + w * 0.3, y - 2 * s - cima * 0.9, x + w / 2, y - 2 * s); g.closePath(); g.fill();
    }
    g.restore();
  }
  function disegnaPupazzo(x, t) {
    const g = cd, s = SC, f = pupazzo.fatto, base = A - Math.min(terreno.max() * 0.6, terreno.alto(x));
    const palla = (cx, cy, r) => {
      const gr = g.createRadialGradient(cx - r * 0.35, cy - r * 0.4, r * 0.1, cx, cy, r);
      gr.addColorStop(0, "#ffffff"); gr.addColorStop(1, buio() ? "#a9b5d2" : "#cdd7ec");
      g.fillStyle = gr; g.beginPath(); g.arc(cx, cy, r, 0, DUE_PI); g.fill();
    };
    const fase = (a, b) => limita((f - a) / (b - a), 0, 1);
    const r1 = 15 * s * fase(0, 0.35), r2 = 11 * s * fase(0.35, 0.6), r3 = 8 * s * fase(0.6, 0.8), extra = fase(0.8, 1);
    if (r1 > 0.5) palla(x, base - r1 * 0.9, r1);
    const y2 = base - 15 * s * 1.7 - 11 * s * 0.6;
    if (r2 > 0.5) palla(x, y2, r2);
    const y3 = y2 - 11 * s - 6 * s;
    if (r3 > 0.5) palla(x, y3, r3);
    if (extra <= 0) return;
    g.globalAlpha = extra;
    g.strokeStyle = "#5a3b22"; g.lineWidth = 1.6 * s; g.lineCap = "round";
    const braccio = Math.sin(t / 900) * 2 * s;
    g.beginPath(); g.moveTo(x - 9 * s, y2 - 2 * s); g.lineTo(x - 24 * s, y2 - 12 * s + braccio); g.moveTo(x - 20 * s, y2 - 10 * s + braccio); g.lineTo(x - 23 * s, y2 - 16 * s + braccio); g.stroke();
    g.beginPath(); g.moveTo(x + 9 * s, y2 - 2 * s); g.lineTo(x + 23 * s, y2 - 8 * s); g.moveTo(x + 19 * s, y2 - 6.5 * s); g.lineTo(x + 24 * s, y2 - 2 * s); g.stroke();
    g.fillStyle = "#1c1d24";
    for (const dx of [-2.8, 2.8]) { g.beginPath(); g.arc(x + dx * s, y3 - 2 * s, 1.2 * s, 0, DUE_PI); g.fill(); }
    for (let k = -2; k <= 2; k++) { g.beginPath(); g.arc(x + k * 2 * s, y3 + 3.2 * s + Math.abs(k) * -0.6 * s, 0.7 * s, 0, DUE_PI); g.fill(); }
    for (const dy of [-4, 1, 6]) { g.beginPath(); g.arc(x, y2 + dy * s, 1.1 * s, 0, DUE_PI); g.fill(); }
    g.fillStyle = "#f08a24"; g.beginPath(); g.moveTo(x, y3); g.lineTo(x + 9 * s, y3 + 1.5 * s); g.lineTo(x, y3 + 2 * s); g.closePath(); g.fill(); // carota
    g.fillStyle = "#d8343f"; g.beginPath(); g.roundRect(x - 9 * s, y2 - 10.5 * s, 18 * s, 3.4 * s, 1.5 * s); g.fill(); // sciarpa
    g.beginPath(); g.roundRect(x + 3 * s, y2 - 9 * s, 3.4 * s, 10 * s + Math.sin(t / 700) * s, 1.4 * s); g.fill();
    g.fillStyle = "#1f2029"; g.fillRect(x - 8 * s, y3 - 8 * s, 16 * s, 2 * s); g.fillRect(x - 5.5 * s, y3 - 17 * s, 11 * s, 9.5 * s); // cappello
    g.fillStyle = "#c22d3a"; g.fillRect(x - 5.5 * s, y3 - 10.5 * s, 11 * s, 1.8 * s);
    g.globalAlpha = 1;
  }
  function disegnaZucca(x, t, scala) {
    const g = cd, s = SC * scala, y = A - 1;
    g.save(); g.translate(x, y); g.scale(s, s);
    for (const [dx, rx] of [[-7, 8], [7, 8], [0, 9]]) { const gr = g.createRadialGradient(dx - 2, -12, 1, dx, -9, rx + 3); gr.addColorStop(0, "#ffad42"); gr.addColorStop(1, "#c4580f"); g.fillStyle = gr; g.beginPath(); g.ellipse(dx, -9, rx, 9, 0, 0, DUE_PI); g.fill(); }
    g.fillStyle = "#4d6b2a"; g.beginPath(); g.roundRect(-1.5, -22, 3, 5, 1); g.fill();
    const luce = buio() ? 0.75 + 0.25 * Math.sin(t / 90) * Math.sin(t / 37) : 0;
    g.fillStyle = buio() ? `rgba(255,${180 + luce * 50},70,${0.6 + luce * 0.4})` : "#3a1a06";
    g.beginPath(); g.moveTo(-7, -12); g.lineTo(-3, -12); g.lineTo(-5, -15.5); g.closePath(); g.fill();
    g.beginPath(); g.moveTo(3, -12); g.lineTo(7, -12); g.lineTo(5, -15.5); g.closePath(); g.fill();
    g.beginPath(); g.moveTo(-8, -7); g.lineTo(-4, -5); g.lineTo(-2, -7); g.lineTo(0, -5); g.lineTo(2, -7); g.lineTo(4, -5); g.lineTo(8, -7); g.lineTo(6, -3); g.lineTo(-6, -3); g.closePath(); g.fill();
    if (buio()) { g.globalAlpha = 0.35 * luce; g.drawImage(BAGLIORE_CALDO, -24, -34, 48, 48); g.globalAlpha = 1; }
    g.restore();
  }
  function disegnaGranchio(t) {
    const gr = granchio, g = cd, s = SC;
    const y = A - duna(gr.x) + 1, p = gr.sosta > 0 && Math.abs(gr.x - gr.dove) < 3 ? 0 : Math.sin(t / 45);
    g.save(); g.translate(gr.x, y); g.scale(s, s);
    g.strokeStyle = "#b63a28"; g.lineWidth = 1.3;
    for (const i of [-1, 1]) for (let k = 0; k < 3; k++) { g.beginPath(); g.moveTo(i * 4, -4); g.lineTo(i * (8 + k * 1.6), -6 + k * 1.6 + p * i); g.lineTo(i * (10 + k * 1.6), 0); g.stroke(); }
    g.fillStyle = "#e4573f"; g.beginPath(); g.ellipse(0, -6, 7.5, 4.6, 0, 0, DUE_PI); g.fill();
    for (const i of [-1, 1]) { g.beginPath(); g.arc(i * 9.5, -10 + p * i * 0.8, 2.7, 0, DUE_PI); g.fill(); }
    g.beginPath(); g.moveTo(-2, -9); g.lineTo(-2.6, -13); g.moveTo(2, -9); g.lineTo(2.6, -13); g.stroke();
    g.fillStyle = "#fff"; for (const i of [-1, 1]) { g.beginPath(); g.arc(i * 2.7, -13.5, 1.5, 0, DUE_PI); g.fill(); }
    g.fillStyle = "#222"; for (const i of [-1, 1]) { g.beginPath(); g.arc(i * 2.7 + gr.dir * 0.5, -13.5, 0.7, 0, DUE_PI); g.fill(); }
    g.restore();
  }
  function disegnaSabbia(t) {
    const g = cd, x0 = terreno.x0, x1 = terreno.x1, notte = buio();
    const grad = g.createLinearGradient(0, A - 26, 0, A);
    if (notte) { grad.addColorStop(0, "#8f7c62"); grad.addColorStop(1, "#5f513f"); } else { grad.addColorStop(0, "#efd5a0"); grad.addColorStop(1, "#c99a5e"); }
    g.fillStyle = grad; g.beginPath(); g.moveTo(x0, A);
    for (let x = x0; x <= x1 + 6; x += 6) g.lineTo(x, A - duna(x));
    g.lineTo(x1, A); g.closePath(); g.fill();
    for (const c of conchiglie) {
      const y = A - duna(c.x) + 3;
      g.save(); g.translate(c.x, y); g.rotate(c.r); g.scale(SC, SC);
      if (c.tipo === "c") {
        g.fillStyle = notte ? "#bfae9a" : "#fbe3d0"; g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, 5, Math.PI, 0); g.closePath(); g.fill();
        g.strokeStyle = "rgba(170,110,80,.6)"; g.lineWidth = 0.7;
        for (let k = 1; k < 5; k++) { const a = Math.PI + (k * Math.PI) / 5; g.beginPath(); g.moveTo(0, 0); g.lineTo(Math.cos(a) * 5, Math.sin(a) * 5); g.stroke(); }
      } else {
        g.fillStyle = notte ? "#a8705c" : "#f08a5d"; g.beginPath();
        for (let k = 0; k < 10; k++) { const a = -Math.PI / 2 + (k * Math.PI) / 5, r = k % 2 ? 2.2 : 5.5; g.lineTo(Math.cos(a) * r, Math.sin(a) * r); }
        g.closePath(); g.fill();
      }
      g.restore();
    }
    g.fillStyle = notte ? "rgba(200,180,150,.6)" : "rgba(240,215,165,.9)";
    for (const gr of granelli) g.fillRect(gr.x, gr.y, 1.4, 1.4);
    if (granchio.attivo) disegnaGranchio(t);
  }
  function disegnaPrato(t) {
    const g = cd, notte = buio(), vento = E.vento / 30;
    const base = A - (TELEFONO ? 3 : 4);
    g.fillStyle = notte ? "#1d3a26" : "#3d7a45"; g.fillRect(terreno.x0, base, terreno.x1 - terreno.x0, A - base);
    g.lineWidth = 1.4; g.lineCap = "round";
    for (const b of erba) {
      const piega = Math.sin(t / 1100 + b.f) * 2.2 + vento * 3;
      g.strokeStyle = notte ? "#24452e" : b.col;
      g.beginPath(); g.moveTo(b.x, A); g.quadraticCurveTo(b.x + piega * 0.3, A - b.h * 0.6, b.x + piega, A - b.h); g.stroke();
    }
    if (E.f.has("pasqua")) for (const u of uova) {
      g.save(); g.translate(u.x, A - 6 * SC); g.rotate(u.r); g.scale(SC, SC);
      g.fillStyle = u.c1; g.beginPath(); g.ellipse(0, 0, 5, 6.6, 0, 0, DUE_PI); g.fill();
      g.strokeStyle = u.c2; g.lineWidth = 1.4; g.beginPath(); g.moveTo(-4.6, -1); g.lineTo(-2, 1); g.lineTo(0, -1); g.lineTo(2, 1); g.lineTo(4.6, -1); g.stroke();
      g.fillStyle = u.c2; g.beginPath(); g.arc(0, -4, 1, 0, DUE_PI); g.arc(-2, 3.5, 0.9, 0, DUE_PI); g.arc(2, 3.5, 0.9, 0, DUE_PI); g.fill();
      g.restore();
    }
    for (const fi of fiori) {
      const piega = Math.sin(t / 1300 + fi.f) * 2 + vento * 3, x = fi.x + piega, y = A - fi.h;
      g.strokeStyle = notte ? "#24452e" : "#3f8a4a"; g.lineWidth = 1.3; g.beginPath(); g.moveTo(fi.x, A); g.quadraticCurveTo(fi.x, A - fi.h * 0.5, x, y); g.stroke();
      g.save(); g.translate(x, y); g.scale(SC, SC);
      if (notte) g.globalAlpha = 0.55;
      if (fi.tipo === "margherita") {
        g.fillStyle = "#fbfbff"; for (let k = 0; k < 8; k++) { const a = (k / 8) * DUE_PI; g.beginPath(); g.ellipse(Math.cos(a) * 3, Math.sin(a) * 3, 2.4, 1.1, a, 0, DUE_PI); g.fill(); }
        g.fillStyle = "#ffcf3a"; g.beginPath(); g.arc(0, 0, 1.8, 0, DUE_PI); g.fill();
      } else if (fi.tipo === "tulipano") {
        g.fillStyle = fi.col; g.beginPath(); g.moveTo(-3.6, -1); g.lineTo(-3.6, -6); g.lineTo(-1.6, -4); g.lineTo(0, -7); g.lineTo(1.6, -4); g.lineTo(3.6, -6); g.lineTo(3.6, -1); g.quadraticCurveTo(0, 3, -3.6, -1); g.fill();
      } else {
        g.fillStyle = "#8fa8ff"; g.beginPath(); g.moveTo(-3, -4); g.quadraticCurveTo(0, -8, 3, -4); g.lineTo(2.4, 0); g.lineTo(0, -1); g.lineTo(-2.4, 0); g.closePath(); g.fill();
      }
      g.restore(); g.globalAlpha = 1;
    }
    if (coniglio.attivo) {
      const c = coniglio, salto = Math.abs(Math.sin(c.t * 7)) * 12 * SC;
      g.save(); g.translate(c.x, A - 3 - salto); g.scale(SC * c.dir, SC);
      g.fillStyle = "#f4efe9";
      g.beginPath(); g.ellipse(0, -7, 8, 6, 0, 0, DUE_PI); g.fill();
      g.beginPath(); g.arc(7, -12, 4.4, 0, DUE_PI); g.fill();
      g.beginPath(); g.ellipse(6, -20, 1.6, 5, -0.2, 0, DUE_PI); g.fill(); g.beginPath(); g.ellipse(9, -19, 1.6, 5, 0.25, 0, DUE_PI); g.fill();
      g.beginPath(); g.arc(-8, -8, 2.6, 0, DUE_PI); g.fill();
      g.fillStyle = "#2a2020"; g.beginPath(); g.arc(9, -13, 0.9, 0, DUE_PI); g.fill();
      g.fillStyle = "#ffb3c1"; g.beginPath(); g.arc(11.2, -11.5, 0.8, 0, DUE_PI); g.fill();
      g.restore();
    }
  }

  // ================================================================ disegno: davanti (sui messaggi)
  function conClip(s, fn) {
    if (!s.clip) return fn();
    cv.save(); cv.beginPath(); cv.rect(s.clip.left - 30, s.clip.top - 2, s.clip.width + 60, s.clip.height + 2); cv.clip(); fn(); cv.restore();
  }
  function disegnaCappello(s) {
    let a = -1, b = -1;
    let alto = 0;
    for (let j = 0; j < s.n; j++) if (s.h[j] > 0.7) { if (a < 0) a = j; b = j; if (s.h[j] > alto) alto = s.h[j]; }
    if (a < 0 || b - a < 5 || alto < 1.2) return; // un velo sottilissimo sembrerebbe un difetto: non si disegna
    const w = s.r.width / s.n, notte = buio();
    conClip(s, () => {
      const top = s.r.top - alto, sfuma = cv.createLinearGradient(0, top, 0, s.r.top + 1);
      sfuma.addColorStop(0, notte ? "#eef2fb" : "#ffffff"); sfuma.addColorStop(0.6, notte ? "#d6deef" : "#eef3fc"); sfuma.addColorStop(1, notte ? "#aab6d2" : "#c9d5ec");
      for (const [dy, colore] of [[1.4, "rgba(20,28,60,.3)"], [0, sfuma]]) {
        cv.fillStyle = colore; cv.beginPath();
        const xa = s.r.left + a * w, xb = s.r.left + (b + 1) * w;
        cv.moveTo(xa, bordo(s, xa) + 0.6 + dy);
        for (let j = a; j <= b; j++) { const x = xColonna(s, j); cv.lineTo(x, bordo(s, x) - s.h[j] + dy); }
        cv.lineTo(xb, bordo(s, xb) + 0.6 + dy);
        for (let j = b; j >= a; j--) { const x = xColonna(s, j); cv.lineTo(x, bordo(s, x) + 0.6 + dy); }
        cv.closePath(); cv.fill();
      }
      { // riflesso in cima
        cv.strokeStyle = "rgba(255,255,255,.7)"; cv.lineWidth = 0.8; cv.beginPath();
        let su = false;
        for (let j = a; j <= b; j++) { const x = xColonna(s, j); if (s.h[j] > 1.2) { su ? cv.lineTo(x, bordo(s, x) - s.h[j] + 0.5) : cv.moveTo(x, bordo(s, x) - s.h[j] + 0.5); su = true; } else su = false; }
        cv.stroke();
      }
    });
  }
  function disegnaPerle(s) {
    if (!s.perle.length) return;
    conClip(s, () => {
      for (const p of s.perle) { // una goccia vera: cupola trasparente, bordo più scuro, riflesso
        const x = s.r.left + p.x * s.r.width, base = bordo(s, x) + 0.4, r = p.r;
        if (r < 0.8) continue;
        const gr = cv.createRadialGradient(x - r * 0.3, base - r * 0.55, 0, x, base - r * 0.35, r * 1.35);
        gr.addColorStop(0, "rgba(255,255,255,.5)"); gr.addColorStop(0.35, "rgba(210,222,245,.1)"); gr.addColorStop(0.8, "rgba(160,180,220,.22)"); gr.addColorStop(1, "rgba(90,108,150,.5)");
        cv.fillStyle = gr; cv.beginPath(); cv.ellipse(x, base, r * 1.25, r * 0.95, 0, Math.PI, 0); cv.closePath(); cv.fill();
        cv.fillStyle = "rgba(255,255,255,.9)"; cv.beginPath(); cv.arc(x - r * 0.42, base - r * 0.55, Math.max(0.45, r * 0.2), 0, DUE_PI); cv.fill();
        cv.strokeStyle = "rgba(255,255,255,.3)"; cv.lineWidth = 0.6; cv.beginPath(); cv.arc(x, base - r * 0.1, r * 0.85, 0.15, 0.9); cv.stroke();
      }
    });
  }
  function cosa(g, x, y, c, rot, piega) { // foglia, petalo o coriandolo
    g.save(); g.translate(x, y); g.rotate(rot); g.scale(1, piega);
    g.fillStyle = c.col;
    if (c.tipo === "petalo") { g.beginPath(); g.moveTo(-c.s, 0); g.quadraticCurveTo(0, -c.s * 0.9, c.s, 0); g.quadraticCurveTo(c.s * 0.3, c.s * 0.5, 0, c.s * 0.2); g.quadraticCurveTo(-c.s * 0.3, c.s * 0.5, -c.s, 0); g.fill(); }
    else if (c.tipo === "coriandolo") { g.fillRect(-c.s, -c.s * 0.6, c.s * 2, c.s * 1.2); }
    else {
      g.beginPath(); g.moveTo(-c.s, 0); g.quadraticCurveTo(0, -c.s * 0.8, c.s, 0); g.quadraticCurveTo(0, c.s * 0.8, -c.s, 0); g.fill();
      g.strokeStyle = "rgba(70,35,10,.45)"; g.lineWidth = 0.8; g.beginPath(); g.moveTo(-c.s * 1.3, 0); g.lineTo(c.s, 0); g.stroke();
    }
    g.restore();
  }

  function disegnaDavanti() {
    cv.clearRect(0, 0, L, A);
    for (const s of attive) { disegnaCappello(s); disegnaPerle(s); }
    for (const p of posate) {
      if (!p.s || !attive.includes(p.s)) continue;
      cv.globalAlpha = Math.min(1, p.vita / 1.5);
      const x = p.s.r.left + p.dx;
      if (x > p.s.r.right - 2) continue;
      conClip(p.s, () => cosa(cv, x, bordo(p.s, x) - p.s.h[colonna(p.s, x)] - 1.2, p.c, p.rot, 0.5));
    }
    cv.globalAlpha = 1;
    if (schizzi.length) { cv.fillStyle = "rgba(190,210,255,.75)"; for (const p of schizzi) if (p.s) cv.fillRect(p.x, p.y, 1.5, 1.5); }
    if (fiocchi.length) {
      const scuro = buio() ? 0.86 : 1;
      for (const f of fiocchi) {
        let a = f.a * scuro;
        if (f.fine) a *= limita((f.fine - f.y) / 60, 0, 1); // i lontani si perdono nell'aria prima di terra
        if (a < 0.02) continue;
        const d = f.r * 3.4;
        cv.globalAlpha = a; cv.drawImage(FIOCCO, f.x - d / 2, f.y - d / 2, d, d);
      }
      cv.globalAlpha = 1;
    }
    if (gocce.length) {
      const inclina = (E.vento * 2.2) / 950, col = buio() ? "175,190,225" : "215,225,240";
      cv.lineCap = "round";
      for (const [z0, z1, alfa, w] of [[0, 0.35, 0.16, 0.6], [0.35, 0.75, 0.26, 0.9], [0.75, 1.01, 0.4, 1.25]]) {
        cv.strokeStyle = `rgba(${col},${alfa + E.pioggia * 0.08})`; cv.lineWidth = w * (TELEFONO ? 0.85 : 1); cv.beginPath();
        for (const g of gocce) { const z = g.z === undefined ? 0.8 : g.z; if (z < z0 || z >= z1) continue; cv.moveTo(g.x, g.y); cv.lineTo(g.x - inclina * g.l * 10, g.y - g.l); }
        cv.stroke();
      }
    }
    for (const c of cadenti) cosa(cv, c.x, c.y, c, c.rot, Math.cos(c.t * 2.2 + c.f));
    if (E.gelo && BRINA) { // brina negli angoli quando si gela
      const w = BRINA.width;
      const forte = S.temperatura != null && S.temperatura < -3 ? 1 : 0.7;
      cv.globalAlpha = forte * 0.45;
      cv.drawImage(BRINA, 0, 0, w * 0.6, w * 0.6);
      cv.save(); cv.translate(L, 0); cv.scale(-1, 1); cv.drawImage(BRINA, 0, 0, w * 0.6, w * 0.6); cv.restore();
      cv.globalAlpha = forte * 0.6;
      cv.save(); cv.translate(0, A); cv.scale(1, -1); cv.drawImage(BRINA, 0, 0, w * 0.55, w * 0.55); cv.restore();
      cv.save(); cv.translate(L, A); cv.scale(-1, -1); cv.drawImage(BRINA, 0, 0, w * 0.55, w * 0.55); cv.restore();
      cv.globalAlpha = 1;
    }
    if (lampo.luce > 0) { cv.fillStyle = `rgba(225,232,255,${lampo.luce * 0.5})`; cv.fillRect(0, 0, L, A); }
  }
  function disegnaDietro(t) {
    cd.clearRect(0, 0, L, A);
    disegnaCielo(t);
    disegnaFeste(t);
    disegnaSuolo(t);
  }

  // ================================================================ ciclo
  let rafId = 0, ultimo = 0, ultimoPasso = 0, lento = 0;
  function passo(t) {
    rafId = requestAnimationFrame(passo);
    const minimo = TELEFONO ? 31 : 0;
    if (t - ultimoPasso < minimo) return;
    const dt = Math.min(0.05, (t - (ultimo || t)) / 1000);
    ultimo = t; ultimoPasso = t;
    const inizio = performance.now();
    aggiornaSuperfici(t);
    genera(dt);
    muovi(dt, t);
    disegnaDavanti();
    disegnaDietro(t);
    // se il dispositivo fa fatica, meno particelle: la chat deve restare fluida
    const costo = performance.now() - inizio;
    lento = lento * 0.95 + costo * 0.05;
    if (lento > 7 && MAX_FIOCCHI > 90) { MAX_FIOCCHI -= 2; }
    else if (lento > 9 && qualita > 0.6) { qualita -= 0.2; lento = 5; dimensiona(); } // ultimo rimedio: un po' meno pixel
    else if (lento < 3 && MAX_FIOCCHI < (TELEFONO ? 160 : 360)) MAX_FIOCCHI += 1;
  }
  const puoMuoversi = () => scelte.viva && !pocoMoto.matches && radice.dataset.animazioni !== "off" && !document.hidden;
  function monta() {
    if (dietro.isConnected) return;
    document.body.prepend(dietro); document.body.append(davanti); dimensiona();
  }
  function avvia() {
    if (rafId || !puoMuoversi()) return;
    monta();
    ultimo = 0;
    rafId = requestAnimationFrame(passo);
  }
  function ferma() { cancelAnimationFrame(rafId); rafId = 0; }
  function svuota() {
    ferma();
    cd.clearRect(0, 0, L, A); cv.clearRect(0, 0, L, A); dietro.remove(); davanti.remove();
    fiocchi = []; gocce = []; cadenti = []; posate = []; schizzi = []; razzi = []; scintille = []; cuori = []; pipistrelli = []; viaggio = null;
  }

  let tipoPrima = null, provaPrima = null;
  function applica() {
    if (!scelte.viva) {
      delete radice.dataset.cielo; delete radice.dataset.stagione; delete radice.dataset.meteo;
      svuota();
      return;
    }
    TELEFONO = innerWidth <= 760 || (toccoSolo && Math.min(innerWidth, innerHeight) < 560);
    MAX_FIOCCHI = Math.min(MAX_FIOCCHI, TELEFONO ? 160 : 360);
    S = scena();
    E = effetti(S);
    radice.dataset.cielo = S.fase; radice.dataset.stagione = S.stagione; radice.dataset.meteo = S.meteo;
    ricolora();
    if (E.suolo !== tipoPrima || scelte.prova !== provaPrima) {
      terreno.tipo = E.suolo; terreno.h.fill(0); cestino.pieno = 0; pupazzo.fatto = 0;
      const resta = (c) => (c.tipo === "foglia" && E.foglie) || (c.tipo === "petalo" && E.petali) || (c.tipo === "coriandolo" && E.f.has("carnevale"));
      cadenti = cadenti.filter(resta);
      posate = posate.filter((p) => { const ok = p.s ? resta(p.c) : false; if (!ok && p.s) p.s.posate--; return ok; });
      if (!E.lucciole) lucciole.length = 0;
      if (E.suolo === "neve" && S.neveAlSuolo > 0) terreno.h.fill(Math.min(terreno.max() * 0.8, 3 + S.neveAlSuolo * 0.5));
      tipoPrima = E.suolo; provaPrima = scelte.prova;
    }
    if (puoMuoversi()) avvia();
    else if (!document.hidden) { // movimento ridotto: il cielo c'è, ma fermo
      ferma(); monta();
      const t = performance.now();
      aggiornaSuperfici(t); cv.clearRect(0, 0, L, A); disegnaDietro(t);
    } else ferma();
  }

  async function aggiornaMeteo(forza) {
    if (!scelte.viva) return;
    const [lat, lon] = posizione();
    if (!forza && meteo && Date.now() - meteo.ora < 20 * 60000 && Math.abs(meteo.lat - lat) < 0.2 && Math.abs(meteo.lon - lon) < 0.2) return;
    try {
      const r = await fetch("/api/atmosfera", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ lat, lon }) });
      if (!r.ok) return;
      meteo = { ...(await r.json()), ora: Date.now(), lat, lon };
      scrivi(CHIAVE_METEO, meteo);
      applica();
    } catch { /* senza meteo resta il cielo vero di ora e stagione */ }
  }

  function chiediPosizione() {
    return new Promise((ok) => {
      if (!navigator.geolocation) return ok(false);
      navigator.geolocation.getCurrentPosition(
        (p) => { scrivi(CHIAVE_POS, [+p.coords.latitude.toFixed(2), +p.coords.longitude.toFixed(2)]); ok(true); },
        () => ok(false), { maximumAge: 3600000, timeout: 15000 });
    });
  }

  // Toccando un messaggio innevato la neve cade giù; inviando, la casella se la scrolla di dosso.
  function sbriciola(s) {
    if (!s.r) return;
    const w = s.r.width / s.n;
    for (let j = 0; j < s.n; j += 2) {
      if (s.h[j] < 1) continue;
      const x = s.r.left + (j + 0.5) * w;
      for (let k = 0; k < Math.min(3, s.h[j] / 2); k++) fiocchi.push({ x, y: bordo(s, x) - Math.random() * s.h[j], r: caso(0.9, 1.9), vy: caso(10, 50), vx: caso(-15, 15), ox: 0, amp: 0, f: 0, t: 0, a: 0.92, cade: true, salta: s });
    }
    s.h.fill(0); s.trabocco = 0;
    for (const p of s.perle) gocce.push({ x: s.r.left + p.x * s.r.width, y: s.r.top + 2, vy: 160, l: 5, lenta: true });
    s.perle.length = 0;
  }
  document.addEventListener("pointerdown", (e) => {
    for (const s of attive) if (e.clientX > s.r.left && e.clientX < s.r.right && e.clientY > s.r.top - s.max - 4 && e.clientY < s.r.bottom) sbriciola(s);
  }, { capture: true, passive: true });
  document.addEventListener("submit", () => { for (const s of attive) if (s.el.id === "form-invio") sbriciola(s); }, true);

  let attesaRidimensiona = 0;
  window.addEventListener("resize", () => {
    clearTimeout(attesaRidimensiona);
    attesaRidimensiona = setTimeout(() => { if (dietro.isConnected) { dimensiona(); applica(); } }, 120);
  });
  document.addEventListener("visibilitychange", () => (document.hidden ? ferma() : applica()));
  pocoMoto.addEventListener?.("change", applica);
  new MutationObserver(applica).observe(radice, { attributes: true, attributeFilter: ["data-animazioni", "data-tema"] });
  setInterval(() => { if (!document.hidden) applica(); }, 60000);
  setInterval(() => { if (!document.hidden) aggiornaMeteo(false); }, 10 * 60000);

  // ================================================================ in parole (per le impostazioni)
  function nomeFase(l) {
    const k = l.fraz;
    if (k < 0.03) return "Luna nuova";
    if (k > 0.97) return "Luna piena";
    if (k > 0.45 && k < 0.55) return l.crescente ? "Primo quarto" : "Ultimo quarto";
    return k < 0.5 ? (l.crescente ? "Falce di Luna crescente" : "Falce di Luna calante") : l.crescente ? "Luna gibbosa crescente" : "Luna gibbosa calante";
  }
  function descrivi() {
    if (!scelte.viva) return "Spenta.";
    const pezzi = [], s = S;
    const fasi = { alba: "Alba", giorno: "Giorno", tramonto: "Tramonto", sera: "Sera", notte: "Notte" };
    const cieli = { sereno: "sereno", nuvole: "poco nuvoloso", coperto: "nuvoloso", pioggia: s.intensita >= 0.95 ? "diluvia" : s.intensita < 0.3 ? "pioviggina" : "piove", temporale: "temporale", neve: s.intensita >= 0.9 ? "nevica forte" : "nevica", nebbia: "nebbia" };
    pezzi.push(`${fasi[s.fase] || s.fase}, ${s.stagione}, ${cieli[s.meteo] || s.meteo}${s.temperatura != null ? `, ${String(Math.round(s.temperatura * 10) / 10).replace(".", ",")} °C` : ""}`);
    const luna = s.prova ? s.luna : s.astro && s.astro.luna;
    if (luna) pezzi.push(`${nomeFase(luna)} (${Math.round(luna.fraz * 100)}%)${!s.prova && !s.luna ? ", ora sotto l'orizzonte" : ""}`);
    if (s.luna && s.luna.ombra && s.luna.ombra.umbra > 0) pezzi.push(s.luna.ombra.umbra >= 1 ? "eclissi totale di Luna in corso" : "eclissi parziale di Luna in corso");
    else if (s.luna && s.luna.ombra && s.luna.ombra.penombra > 0.3) pezzi.push("eclissi di Luna di penombra");
    if (s.sole && s.sole.eclissi) pezzi.push(`eclissi di Sole: coperto il ${Math.round(s.sole.eclissi.coperto * 100)}%`);
    if (s.sciame && s.stelle > 0.3) pezzi.push(`stanotte ci sono ${s.sciame.nome}`);
    const nomiFeste = { natale: "aria di Natale", slitta: "Vigilia di Natale", fuochi: "fuochi d'artificio", befana: "arriva la Befana", cuori: "San Valentino", carnevale: "Carnevale", pasqua: "Pasqua", frecce: "Festa della Repubblica", halloween: "Halloween" };
    for (const f of s.feste || []) if (nomiFeste[f]) pezzi.push(nomiFeste[f]);
    if (scelte.prova !== "auto") pezzi.push("(prova)");
    return pezzi.join(" · ");
  }

  window.JackAtmosfera = {
    PROVE,
    scelte: () => ({ ...scelte }),
    async imposta(nuove) {
      if (nuove.posizione && !(await chiediPosizione())) return false;
      scelte = { ...scelte, ...nuove };
      scrivi(CHIAVE, scelte);
      applica();
      aggiornaMeteo(Boolean(nuove.posizione));
      return true;
    },
    descrivi,
    scena: () => ({ ...S, feste: [...(S.feste || [])], effetti: { ...E, f: [...E.f] } }),
    cielo, // per controllare i calcoli: JackAtmosfera.cielo(Date.UTC(...), lat, lon)
    // Per le prove: fa avanzare la scena di qualche secondo anche se la pagina non disegna.
    avanza(secondi) {
      monta();
      let t = performance.now();
      for (let i = 0; i < secondi * 30; i++) { t += 1000 / 30; aggiornaSuperfici(t); genera(1 / 30); muovi(1 / 30, t); }
      disegnaDavanti(); disegnaDietro(t);
      return { fiocchi: fiocchi.length, gocce: gocce.length, cose: cadenti.length + posate.length, spazzaneve: spazzaneve.attivo, cestino: +cestino.pieno.toFixed(2), pupazzo: +pupazzo.fatto.toFixed(2), terreno: terreno.tipo, superfici: attive.length };
    },
  };

  applica();
  if (scelte.posizione) chiediPosizione().then((ok) => ok && aggiornaMeteo(true));
  else aggiornaMeteo(false);
})();
