"""«Ogni diapositiva non piu' di 30 parole, almeno tre foto, al massimo otto»: contate dal programma prima di creare la presentazione (2/1/2027, con un'AI vera: 49, 56 e 46 parole, e nella risposta «tutte sotto le 30»).

Le regole stanno nella richiesta, o nel foglio della prof che Jack ha letto. fermo(): "" = va bene, o di regole non ce ne sono. Due volte al massimo; la stessa chiamata ripetuta passa. Solo regole, sul server."""
from __future__ import annotations

import json
import re

from . import dentro_i_documenti
from .quale_riga import liscio

_NUMERI = {n: i for i, n in enumerate("uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove venti".split(), 1)} | {
    "venticinque": 25, "trenta": 30, "trentacinque": 35, "quaranta": 40, "quarantacinque": 45, "cinquanta": 50, "sessanta": 60, "settanta": 70, "ottanta": 80, "cento": 100}
_N = r"(?P<n>\d{1,3}|" + "|".join(sorted(_NUMERI, key=len, reverse=True)) + r")"
_AL_PIU = r"(?:non (?:ci devono essere |deve avere |devono avere |deve superare (?:le |i )?|superare (?:le |i )?)?piu' di|non piu' di|al massimo|massimo|max\.?|fino a|meno di|sotto le|entro le|non oltre(?: le)?)"
_DIAPO = r"(?:diapositiv[ae]|slides?|pagin[ae] della presentazione)"
_PAROLE = (re.compile(rf"\b(?:ogni|ognuna|ciascuna|ciascuna|in ogni|per ogni|una) {_DIAPO}\b[^.;\n]{{0,80}}?\b{_AL_PIU} {_N} parole\b"), re.compile(rf"\b{_DIAPO}\b[^.;\n]{{0,60}}?\b{_AL_PIU} {_N} parole\b"),
           re.compile(rf"\b{_AL_PIU} {_N} parole\b[^.;\n]{{0,30}}?\b(?:per|a|in|su|ogni|ciascuna|nella)\b[^.;\n]{{0,16}}?\b{_DIAPO}\b"))
_QUANTE = re.compile(rf"\b{_AL_PIU} {_N} {_DIAPO}\b|\b{_DIAPO}[^.;\n]{{0,30}}?\b{_AL_PIU} (?P<m>\d{{1,3}}|{'|'.join(sorted(_NUMERI, key=len, reverse=True))})(?=\s?(?:[.,;:)\n]|\Z|in tutto|comprese))")
_FOTO = re.compile(rf"\b(?:almeno|minimo|come minimo|non meno di) {_N} (?:foto\w*|immagini|figure)\b")
_SEGNO = re.compile(r"!\[[^\]\n]{0,200}\]\([^)\n]{1,300}\)|[\[(<]\s?(?:foto|immagine|image|photo|img|figura|fotografia)\s?(?:\d{1,3}\s?)?[:=][^\])>\n]{1,300}[\])>]", re.I)
_PARLA_DI_DIAPOSITIVE = re.compile(rf"\b{_DIAPO}\b")


def _piano(t) -> str:
    return re.sub(r"[ \t\xa0]+", " ", liscio(str(t or "")).replace("’", "'").replace("più", "piu'").replace("piu ", "piu' "))


def regole(chiesto, testi: dict) -> dict:
    """{"parole", "diapositive", "foto"}: i limiti detti dall'utente, o scritti in un documento che parla di diapositive. Quello che dice lui vale di piu'."""
    fuori: dict[str, int] = {}
    for t in (str(chiesto or "")[:6000], *(str(x)[:20_000] for x in list((testi or {}).values())[:20])):
        t = _piano(t)
        if not _PARLA_DI_DIAPOSITIVE.search(t):
            continue
        numero = lambda m: (lambda x: int(x) if x.isdigit() else _NUMERI[x])(m.groupdict().get("m") or m["n"])  # noqa: E731
        for chiave, come in (("parole", _PAROLE), ("diapositive", (_QUANTE,)), ("foto", (_FOTO,))):
            if chiave not in fuori and (m := next((m for c in come if (m := c.search(t))), None)):
                fuori[chiave] = numero(m)
    return {k: v for k, v in fuori.items() if v}


def fermo(stato: dict, a: dict, chiesto) -> str:
    dd = [d for d in a.get("diapositive") or [] if isinstance(d, dict)] if isinstance(a, dict) and isinstance(a.get("diapositive"), list) else []
    firma = json.dumps(a, ensure_ascii=False, sort_keys=True, default=str)[:60_000] if dd else ""
    if not dd or len(stato.get("diapositive_contate") or ()) >= 2 or firma in (stato.get("diapositive_contate") or ()) or not (r := regole(chiesto, dentro_i_documenti.interi(stato))):
        return ""
    guai, foto = [], 0
    lunghe = []
    for i, d in enumerate(dd, 2):   # la prima e' la copertina
        punti = d.get("punti") or []
        testo = "\n".join(str(p) for p in ([punti] if isinstance(punti, str) else punti if isinstance(punti, list) else []))
        foto += len(_SEGNO.findall(testo)) + (len(d["foto"]) if isinstance(d.get("foto"), list) else 1 if isinstance(d.get("foto"), str) and d["foto"].strip() else 0)
        quante = len(re.findall(r"\w+(?:['’.,]\w+)*", _SEGNO.sub(" ", testo)))
        if r.get("parole") and quante > r["parole"]:
            lunghe.append(f"«{str(d.get('titolo') or i)[:50]}» {quante}")
    if lunghe:
        guai.append(f"il massimo e' {r['parole']} parole per diapositiva (il titolo non si conta), e hanno piu' parole: {', '.join(lunghe[:30])}. Accorcia quelle: poche parole per punto, non le frasi del testo; i nomi, le date e i numeri importanti restano")
    if r.get("diapositive") and len(dd) + 1 > r["diapositive"]:
        guai.append(f"con la copertina sono {len(dd) + 1}, e il massimo e' {r['diapositive']}: metti insieme quelle che dicono cose vicine, senza perdere nessuna parte")
    if r.get("foto") and foto < r["foto"] and stato.get("cartelle_di_foto"):
        guai.append(f"ci vogliono almeno {r['foto']} foto e ce ne sono {foto}: fra i «punti» delle diapositive giuste metti [foto: cartella/nome.jpg], ognuna dove si parla di quella cosa")
    if not guai:
        return ""
    stato.setdefault("diapositive_contate", []).append(firma)
    return "NON CREATO ANCORA: " + "; ".join(guai) + ". Poi ripeti la chiamata intera. Se l'utente ha chiesto proprio cosi', ripetila com'era."
