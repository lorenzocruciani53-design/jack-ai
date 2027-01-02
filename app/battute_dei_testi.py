"""Quante battute, quante parole e quante cartelle ha ognuno dei testi letti (2/1/2027).

Una traduttrice si fa pagare a cartelle: «una cartella e' di 1.800 battute, spazi compresi, e ogni testo si arrotonda alla mezza in su». Un'AI vera le battute non le sa contare: ha guardato lo schermo per cercare un contatore, e si e' fermata.
Lo stesso vale per «quante parole ha il mio tema?». Qui le conta il programma:
- regola(testi, chiesto):       di quante battute e' una cartella, e come si arrotonda, se c'e' scritto nella richiesta o in un documento letto;
- nota(stato, chiesto, testi):  il conto per ogni testo, sotto alla lettura. Una volta sola.
Solo regole, sta sul server."""
from __future__ import annotations

import math
import re

from .quale_riga import liscio

_CHIEDE = re.compile(r"\b(?:quant[eio]|cont(?:a|ami|are|ale|eggio|o)|numero (?:di|delle|dei)|lunghezz\w|quanto (?:e|sono) lung\w+|how many|word count)\b[^.!?\n]{0,60}\b(?:battute|parole|caratteri|words|characters)\b|\bquante cartelle (?:fa|fanno|viene|vengono|e lung\w|sono lungh\w)\b|\bquante cartelle\b[^.!?\n]{0,50}\b(?:test[oi]|articol[oi]|raccont[oi]|traduzion[ei]|tesi|capitol[oi]|romanzo|manoscritto)\b|\b(?:massimo|al massimo|non piu di|meno di|almeno|entro(?: le| i)?|limite di) \d[\d.]{0,7} (?:parole|battute|caratteri|cartelle|words|characters)\b|"
                     r"\b(?:parole|battute|caratteri) (?:e|ha|hanno|sono|ci sono)\b[^.!?\n]{0,30}\?")
_A_CARTELLE = re.compile(r"\b(?:pag\w+|cont\w+|tariff\w+|prezzo|fattur\w+|euro|lavoro)\b[^.!?\n]{0,60}\b(?:a|per) cartell[ae]\b|\bcartelle (?:editoriali|da \d)|\b(?:traduttric\w|traduttor\w|traduzion\w|redattor\w|redattric\w|revision\w|correzione di bozze|sbobinatur\w)\b")
_LA_REGOLA = re.compile(r"\bcartell[ae](?: editoriale| editoriali| standard)?(?:,? (?:e|sono|di|da|vale|corrisponde a|conta|=|:|ha|equivale a|si intende|intesa come)){1,3} (?:circa )?(\d{1,2}[.' ]?\d{3}) (?:battute|caratteri)\b([^.\n]{0,60})")
_SU_MEZZA = re.compile(r"\barrotond\w+[^.\n]{0,40}\b(?:mezza|mezzo|0,5)\b[^.\n]{0,40}\b(?:in su|per eccesso|superiore|successiva)\b|\b(?:mezza cartella|mezza) (?:in su|superiore|successiva)\b")
_SU_INTERA = re.compile(r"\barrotond\w+[^.\n]{0,40}\b(?:cartella )?(?:intera|intero|unita)?\b[^.\n]{0,40}\b(?:in su|per eccesso|superiore|successiva)\b")
_MINIMO = re.compile(r"\b(?:piu cort\w|meno di|inferior\w|sotto|minimo|al di sotto)\b[^.\n]{0,40}\b(?:una cartella|1 cartella)\b[^.\n]{0,60}\b(?:intera|intero|una cartella|minimo)\b|\bminimo (?:fatturabile |di )?(?:una|1) cartella\b")
_SENZA_SPAZI = re.compile(r"\b(?:spazi esclusi|senza (?:gli )?spazi|spazi non compresi)\b")
_DI_JACK = re.compile(r"^\((?:Testo scritto da altri|In cima a ogni pagina|In fondo a ogni pagina|Foto|Nota)\b.*$", re.M)
_TESTI = (".docx", ".doc", ".txt", ".pdf", ".odt", ".rtf", ".md")
CORTO = 250   # sotto e' un biglietto, non un testo da contare


def _piano(t) -> str:
    return re.sub(r"[ \t]+", " ", liscio(str(t or ""))).replace("e' ", "e ").replace("piu'", "piu").replace("unita'", "unita")


def conta(testo) -> tuple[int, int, int]:
    """(battute con gli spazi, battute senza, parole): gli a capo non sono battute, come in Word."""
    righe = [" ".join(r.split()) for r in _DI_JACK.sub("", str(testo or "").replace("\r", "")).split("\n")]
    righe = [r for r in righe if r]
    return sum(map(len, righe)), sum(len(r.replace(" ", "")) for r in righe), sum(len(r.split()) for r in righe)


def regola(testi: dict[str, str], chiesto) -> dict | None:
    """{"battute": 1800, "spazi": True, "a": 0.5, "minimo": True, "dove": il documento}"""
    for dove, t in [("", chiesto), *testi.items()]:
        p = _piano(str(t or "")[:30_000])
        if m := _LA_REGOLA.search(p):
            n = int(re.sub(r"\D", "", m[1]))
            if 500 <= n <= 5000:
                return {"battute": n, "spazi": not _SENZA_SPAZI.search(m[2] + p[m.end():m.end() + 60]), "a": .5 if _SU_MEZZA.search(p) else 1 if _SU_INTERA.search(p) else 0, "minimo": bool(_MINIMO.search(p)), "dove": dove}
    return None


def _bello(n: float) -> str:
    return f"{n:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".").rstrip("0").rstrip(",")


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    letti = {**(stato.get("documenti_letti") or {}), **testi}
    piano = _piano(str(chiesto or "")[:6000])
    r = regola(letti, chiesto)
    if stato.get("battute_contate") or not (_CHIEDE.search(piano) or r and _A_CARTELLE.search(piano + " " + _piano(letti.get(r["dove"], "")[:5000]))):
        return ""
    quali = {}
    for dove, t in list(letti.items())[:60]:
        t = str(t or "")
        if not dove.lower().endswith(_TESTI) or dove == (r or {}).get("dove") or len(t) > 3_000_000 or t.count(" | ") > 3 or "[Foglio: " in t[:200] or "MAIL SALVATA" in t[:200]:   # le tabelle, le fatture e le mail non sono testi da contare
            continue
        n = conta(t)
        if n[0] >= CORTO:
            quali[dove] = n
    if not quali:
        return ""
    stato["battute_contate"] = True
    righe = []
    for dove, (con, senza, parole) in quali.items():
        nome, quanto = re.split(r"[\\/]", dove)[-1], ""
        if r:
            giuste = (con if r["spazi"] else senza) / r["battute"]
            if r["a"]:
                arrotondate = math.ceil(round(giuste / r["a"], 6)) * r["a"]
                arrotondate = max(arrotondate, 1) if r["minimo"] else arrotondate
                quanto = f" = {_bello(giuste)} cartelle, che arrotondate fanno {_bello(arrotondate)}"
            else:
                quanto = f" = {_bello(giuste)} cartelle"
        righe.append(f"- «{nome}»: {_bello(con)} battute con gli spazi, {_bello(senza)} senza, {_bello(parole)} parole{quanto}")
    come = (f" Una cartella e' di {_bello(r['battute'])} battute, spazi {'compresi' if r['spazi'] else 'esclusi'}" + (f" (c'e' scritto in «{re.split(r'[/]', r['dove'])[-1]}»)" if r["dove"] else "")
            + (f", ogni testo arrotondato {'alla mezza' if r['a'] == .5 else 'alla cartella intera'} in su" if r["a"] else "") + (", e mai meno di una" if r["minimo"] else "") + "." if r else "")
    return "\n\nBATTUTE E PAROLE, gia' contate da un programma (il titolo compreso): usa questi numeri, non rifarli e non stimarli." + come + "\n" + "\n".join(righe) + ("\nQuelli che l'utente non vuole contare lasciali fuori." if len(righe) > 1 else "")
