"""I colori di una foto, misurati sui pixel e detti in italiano.

Chi descrive una foto a occhio sbaglia: il 23/12/2026 una macchina arancione e' diventata «rossa» nella risposta, e un
arancione dipinto con pochi colori diventava rosso anche nel disegno. Qui si conta: per ogni colore quanta parte della foto
occupa e quanta della zona centrale, dove di solito sta il soggetto. Gira sul server e sul PC (solo Pillow)."""
from __future__ import annotations

import colorsys

ACCESI = {"rosso", "arancione", "giallo", "verde", "turchese", "azzurro", "blu", "viola", "fucsia", "rosa"}


def nome(rgb) -> str:
    """Come lo chiamerebbe una persona: «arancione», «rosso scuro», «beige»..."""
    r, g, b = (int(v) for v in rgb[:3])
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    h *= 360
    tinta = (max(r, g, b) - min(r, g, b)) / 255   # quanto colore c'e' davvero (nei neri la saturazione inganna)
    if v < 0.13 or (v < 0.22 and tinta < 0.09):
        return "nero"
    if tinta < 0.055 or s < 0.09:
        return ("bianco" if v > 0.92 else "grigio chiaro" if v > 0.72 else "grigio" if v > 0.36 else "grigio scuro")
    if h >= 345 or h < 11:
        return "rosa" if v > 0.62 and s < 0.5 else "rosso" if v > 0.5 else "rosso scuro"
    if h < 42:
        if v <= 0.52:
            return "marrone"
        return "arancione" if s > 0.55 else "beige" if s < 0.42 else "marrone chiaro"
    if h < 68:
        if v < 0.5:
            return "verde oliva"
        return "giallo" if s > 0.42 else "crema"
    if h < 160:
        return "verde" if v > 0.42 else "verde scuro"
    if h < 192:
        return "turchese" if v > 0.42 else "verde scuro"
    if h < 252:
        if v > 0.55 and (h < 212 or s < 0.55):
            return "azzurro"
        return "blu" if v > 0.36 else "blu scuro"
    if h < 292:
        return "viola"
    if h < 328:
        return "fucsia" if v > 0.5 and s > 0.4 else "viola"
    return "rosa" if v > 0.62 else "rosso scuro"


def principali(im, quanti: int = 6) -> list[dict]:
    """I colori piu' presenti: [{"nome", "quota" (di tutta la foto), "centro" (della parte centrale), "hex"}], dal piu'
    esteso. Uno acceso entra anche se e' piccolo: e' quello che si nota."""
    from PIL import Image
    im = im.convert("RGB")
    im = im.resize((160, max(1, round(160 * im.height / im.width))), Image.BOX) if im.width > 160 else im
    w, h = im.size
    voci: dict[str, list] = {}
    nomi: dict[tuple, str] = {}
    centrali = 0
    dati = im.tobytes()
    for i in range(w * h):
        rgb = (dati[3 * i], dati[3 * i + 1], dati[3 * i + 2])
        chiave = (rgb[0] >> 2, rgb[1] >> 2, rgb[2] >> 2)
        chi = nomi.get(chiave)
        if chi is None:
            chi = nomi[chiave] = nome(rgb)
        dentro = abs(2 * (i % w) + 1 - w) < 0.6 * w and abs(2 * (i // w) + 1 - h) < 0.6 * h
        centrali += dentro
        c = voci.setdefault(chi, [0, 0, 0, 0, 0])
        c[0] += 1
        c[1] += dentro
        c[2] += rgb[0]
        c[3] += rgb[1]
        c[4] += rgb[2]
    esito = [{"nome": chi, "quota": n / (w * h), "centro": d / max(1, centrali),
              "hex": "#%02X%02X%02X" % (r // n, g // n, b // n)} for chi, (n, d, r, g, b) in voci.items()]
    esito = [c for c in esito if c["quota"] >= 0.03 or c["centro"] >= 0.05
             or (c["nome"] in ACCESI and c["quota"] >= 0.008)]
    return sorted(esito, key=lambda c: -max(c["quota"], c["centro"]))[:quanti]


def a_parole(colori: list[dict]) -> str:
    """«arancione 24% (al centro 41%), grigio 30%, nero 12%»."""
    pezzi = []
    for c in colori:
        quota, centro = round(100 * c["quota"]), round(100 * c["centro"])
        pezzi.append(f"{c['nome']} {max(1, quota)}%" + (f" (al centro {centro}%)" if centro >= quota + 6 else ""))
    return ", ".join(pezzi)


def del_soggetto(colori: list[dict]) -> str:
    """Il colore acceso che riempie di piu' il centro della foto («» se non ce n'e' uno chiaro)."""
    vivi = sorted((c for c in colori if c["nome"] in ACCESI and c["centro"] >= 0.08), key=lambda c: -c["centro"])
    return vivi[0]["nome"] if vivi and (len(vivi) == 1 or vivi[0]["centro"] > 1.3 * vivi[1]["centro"]) else ""
