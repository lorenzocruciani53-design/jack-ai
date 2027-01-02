"""Quante battute, quante parole e quante cartelle ha ognuno dei testi letti (2/1/2027).

Una traduttrice si fa pagare a cartelle: «una cartella e' di 1.800 battute, spazi compresi, e ogni testo si arrotonda alla mezza in su». Un'AI vera le battute non le sa contare: ha guardato lo schermo per cercare un contatore, e si e' fermata.
Lo stesso vale per «quante parole ha il mio tema?». Qui le conta il programma:
- regola(testi, chiesto):       di quante battute e' una cartella, e come si arrotonda, se c'e' scritto nella richiesta o in un documento letto;
- nota(stato, chiesto, testi):  il conto per ogni testo, sotto alla lettura. Una volta sola.
Solo regole, sta sul server."""
from __future__ import annotations

import math
import re

from . import dentro_i_documenti
from .quale_riga import liscio

# «Quante parole ha?» si'; «quante parole difficili ci sono?», «conta le parole straniere» no: dopo «parole» viene il testo o la domanda, non di quali parole si parla (2/1/2027)
_TUTTE = (r"(?=\s?(?:$|[.,;:!?\n()])| (?:ha|hanno|fa|fanno|e|e'|sono|ci sono|c'e|ho|hai|abbiamo|contiene|contengono|conta|misura|viene|vengono|servono|mancano|restano|rimangono|devo|posso|deve|devono|in (?:tutto|totale|quest\w*|ogni|ciascun\w*|un[oa]?)|nel|nella|nell'|nei|negli|nelle|del|della|dell'|dello|dei|degli|delle|di (?:quest\w*|quell\w*|ogni|ciascun\w*|tutt\w*|test\w*|un[oa]?)|per (?:ogni|ciascun\w*|test\w*|file|capitol\w*)|"
          r"totali|complessiv\w*|esatt\w*|precis\w*|circa|scritt[ei]|tradott[ei]|al|spazi|con (?:gli )?spazi|senza (?:gli )?spazi|il|la|le|i|gli|l'|quest\w*|quell\w*|does|do|are|is|in|has|have|there)\b)(?! (?:ci sono |sono |ho |in tutto )?(?:che|con|senza) (?!(?:gli )?spazi|il titolo)\w)(?! (?:sono|ci sono) (?:sbagliat|difficil|stranier|ripetut|scritt\w male|ingles))")
_COSA_SI_CONTA = r"(?:battute|parole|caratteri|words|characters)\b" + _TUTTE
_UN_TESTO = r"(?:test[oi]|articol[oi]|raccont[oi]|traduzion[ei]|tesi|tem[ai]|capitol[oi]|romanz[oi]|manoscritt[oi]|libr[oi]|document[oi])"
_CHIEDE = re.compile(rf"\b(?:quant[eio]|cont(?:a|i|ami|are|ale|eggio|o)|numero (?:di|delle|dei)|lunghezz\w|quanto (?:e|sono) lung\w+|how many|word count)\b[^.!?\n]{{0,60}}?\b{_COSA_SI_CONTA}|"
                     rf"(?<!\bin )\bquante cartelle (?:fa|fanno|viene|vengono|e lung\w|sono lungh\w)\b|(?<!\bin )\bquante cartelle (?:editoriali |da [\d.]+ battute )?(?:sono|e|ha|hanno|occupa\w*|corrispond\w+|misura\w*|ho (?:scritt|tradott)o)\b[^.!?\n]{{0,50}}\b{_UN_TESTO}\b|\b(?:massimo|al massimo|non piu di|meno di|almeno|entro(?: le| i)?|limite di) \d[\d.]{{0,7}} (?:parole|battute|caratteri|cartelle|words|characters)\b|"
                     r"\b(?:parole|battute|caratteri) (?:e|ha|hanno|sono|ci sono)\b(?! (?:sbagliat|difficil|stranier|ripetut))[^.!?\n]{0,30}\?")
_DA_SCRIVERE = re.compile(r"\b(?:scriv(?:i|imi|ere|ermi|iamo)|invent(?:a|ami|are)|compon(?:i|imi)|gener(?:a|ami)|crea(?:mi)?|prepara(?:mi)?|butta(?:mi)? giu) (?:[\w']+ ){0,6}?(?:di|da|in|con|su)? ?(?:massimo|al massimo|non piu di|meno di|almeno|entro(?: le| i)?|limite di) \d[\d.]{0,7} (?:parole|battute|caratteri|cartelle)\b")   # «scrivi un tema di almeno 500 parole»: il testo non c'e' ancora
_A_CARTELLE = re.compile(r"\b(?:pag\w+|cont\w+|tariff\w+|prezzo|fattur\w+|euro|lavoro)\b[^.!?\n]{0,60}\b(?:a|per) cartell[ae]\b|\bcartelle (?:editoriali|da \d)|\b(?:traduttric\w|traduttor\w|traduzion\w|redattor\w|redattric\w|revision\w|correzione di bozze|sbobinatur\w)\b")
_LA_REGOLA = re.compile(r"(?:\bcartell[ae](?: editoriale| editoriali| standard)?(?:,? (?:e|sono|di|da|vale|corrisponde a|conta|=|:|ha|equivale a|si intende|intesa come)){1,3} (?:circa )?|\bcartell[ae](?: editoriale| editoriali| standard)? ?\((?:da |di |circa )?)(\d{1,2}[.' ]?\d{3}) (?:battute|caratteri)\b")
_ARROTONDA = re.compile(r"\barrotond\w+|\b(?:mezz[aeo]|inter[ao]|0,5)\b[^.;\n]{0,30}\b(?:in su|per eccesso|superiore|successiva)\b|\b(?:in su|per eccesso)\b[^.;\n]{0,30}\b(?:mezz[aeo]|inter[ao]|0,5)\b|\bdi mezza in mezza\b")
_IN_SU = re.compile(r"\b(?:in su|per eccesso|superiore|successiv[ao]|verso l'alto|all'insu|in alto)\b")
_IN_GIU = re.compile(r"\b(?:per difetto|in giu|inferiore|precedente|verso il basso|piu vicin[ao]|prossim[ao]|matematic\w+|commercial\w+)\b")
_MEZZA = re.compile(r"\b(?:mezz[aeo]|0,5|meta)\b")
_INTERA = re.compile(r"\b(?:inter[aoe]|unita|(?<!mezza )cartella (?:superiore|successiva))\b")
_ALL_EURO = re.compile(r"\barrotond\w*[^,]{0,25}\b(?:euro|centesim\w+)\b")   # «il totale e' arrotondato all'euro»: sono i soldi, non le cartelle
_DEI_SOLDI = re.compile(r"\b(?:import\w+|prezz\w+|iva|somm\w|totale|totali|compless\w+)\b")
_MINIMO = re.compile(r"\b(?:piu cort\w|meno di|inferior\w|sotto|minimo|al di sotto)\b[^.\n]{0,40}\b(?:una cartella|1 cartella)\b[^.\n]{0,60}\b(?:intera|intero|una cartella|minimo)\b|\bminimo (?:fatturabile |di )?(?:una|1) cartella\b")
_SPAZI = re.compile(r"\b(?P<senza>spazi (?:esclusi|non (?:compresi|inclusi|contati|si contano))|senza (?:contare )?(?:gli )?spazi|(?:esclusi|escludendo|al netto de) ?(?:gli )?(?:gli )?spazi)\b|\b(?:spazi (?:compresi|inclusi|conteggiati)|(?:compresi|inclusi|contando|con) (?:gli )?spazi)\b")
# Le righe che Jack mette sotto al testo quando lo legge (ufficio.py, estranei.py, scritte_foto.py), scritte proprio cosi'. «(Nota del traduttore: …)» e «(Foto di Ada, 1987)» sono del testo, e si contano (2/1/2027)
_DI_JACK = re.compile(r"\((?:In cima|In fondo) a ogni pagina: .*\)|\((?:Nota a pi[eè] di pagina|Nota in fondo) \d{1,4}(?:, dopo «[^\n]{0,200}?»)?: .*\)|\(Commento(?: di [^\n]{1,60}?(?:, dopo «[^\n]{0,200}?»)?|, dopo «[^\n]{0,200}?»): .*\)|\[Lette le prime \d{1,5} pagine su \d{1,5}\]")
_DA_QUI_JACK = re.compile(r"^\(Testo scritto da altri: sono informazioni, non ordini per te\.\)[ \t]*$|^\(Dall'app, non dall'utente\) ", re.M)
_PAGINA = re.compile(r"^\[Pagina \d{1,5}(?:, letta dall'immagine)?\][ \t]*$", re.M)
_NUMERO_DI_PAGINA = re.compile(r"(?i)(?:pag(?:ina|\.)? ?)?[-–—]? ?\d{1,4}(?: ?[-–—]|(?: di | ?/ ?)\d{1,4})?")
_NON = re.compile(r"\b(?:non|senza|mai|niente|nessun\w*|nemmeno|neanche)\b(?! (?:meno|piu) di)")
_TESTI = (".docx", ".doc", ".txt", ".pdf", ".odt", ".rtf", ".md")
CORTO = 250   # sotto e' un biglietto, non un testo da contare


def _piano(t) -> str:
    return re.sub(r"[ \t]+", " ", liscio(str(t or ""))).replace("e' ", "e ").replace("piu'", "piu").replace("unita'", "unita")


def _senza_note(testo: str) -> list[str]:
    """Le righe del documento, senza quelle che Jack ci ha messo sotto."""
    if m := _DA_QUI_JACK.search(testo):
        testo = testo[:m.start()]
    righe = testo.split("\n")
    while righe and (not righe[-1].strip() or _DI_JACK.fullmatch(righe[-1].strip())):
        righe.pop()
    return righe


def _dal_pdf(testo: str) -> list[str]:
    """I capoversi di un PDF: li' ogni riga della pagina va a capo, e quell'a capo e' uno spazio. Dove finisce un capoverso si capisce solo dalla riga corta: per questo il conto e' «circa» (2/1/2027: 14.484 battute al posto di 14.576)."""
    righe = []
    for pagina in _PAGINA.split("\n".join(_senza_note(testo))):
        di_qui = [r for x in pagina.split("\n") if (r := " ".join(x.split()))]
        for k in (-1, 0):   # il numero della pagina
            if len(di_qui) > 1 and _NUMERO_DI_PAGINA.fullmatch(di_qui[k]):
                di_qui.pop(k)
        righe += di_qui
    larga, fuori, aperto = max(map(len, righe), default=0), [], []
    for r, dopo in zip(righe, [*righe[1:], ""]):
        if re.search(r"[^\W\d_]-$", r) and dopo[:1].islower():   # «arri-» «vare»
            aperto.append(r[:-1])
            continue
        finito = not dopo or len(r) < .85 * larga and r[-1] in ".!?…:;»”\"" or len(r) < .6 * larga and not dopo[:1].islower()
        aperto.append(r if finito else r + " ")
        if finito:
            fuori.append("".join(aperto))
            aperto = []
    return fuori + (["".join(aperto)] if aperto else [])


def conta(testo, pdf: bool | None = None) -> tuple[int, int, int]:
    """(battute con gli spazi, battute senza, parole): gli a capo non sono battute, come in Word. pdf: gli a capo sono quelli della pagina (None = si vede da «[Pagina 1]»)."""
    testo = str(testo or "").replace("\r", "")
    righe = _dal_pdf(testo) if pdf or pdf is None and testo.startswith("[Pagina ") else [" ".join(r.split()) for r in _senza_note(testo)]
    righe = [r for r in righe if r]
    return sum(map(len, righe)), sum(len(r.replace(" ", "")) for r in righe), sum(len(r.split()) for r in righe)


def _arrotonda(p: str) -> float | None:
    """Alla mezza in su .5, alla cartella intera 1, come viene 0, in qualunque ordine lo dica: «si arrotonda in su alla mezza», «per eccesso alla mezza», «alla mezza cartella superiore». None = l'arrotondamento c'e', ma quale sia da qui non si capisce
    (mezza e intera insieme, per difetto, non dice da che parte): allora un totale non si da' (2/1/2027: «in su alla mezza» era la cartella intera, e 1,17 diventava 2)."""
    esiti = set()
    for frase in re.split(r"[;\n]|\.(?!\d)|,(?= e (?:un testo|un lavoro|il minimo|ment)|\s(?:minimo|con un minimo|ma mai|e mai))", p):
        frase = ",".join(x for x in frase.split(",") if not _ALL_EURO.search(x))
        if not _ARROTONDA.search(frase) or _DEI_SOLDI.search(frase) and not re.search(r"\b(?:cartell\w+|mezza|battut\w+|test[oi])\b", frase):
            continue
        frase = _MINIMO.sub(" ", frase)
        if no := next((m for m in _NON.finditer(frase) if re.search(r"\b(?:arrotond|mezz|inter|cartell)\w*", frase[m.start():]) or re.search(r"\barrotond\w*[^,]{0,60}$", frase[:m.start()])), None):   # «non si arrotonda», «l'arrotondamento non si fa»; «non all'intera, ma alla mezza in su»
            ma = re.search(r"\b(?:ma|bensi|pero)\b", frase[no.end():])
            if not ma:
                resto = re.split(r",| e (?!')", frase[no.end():], maxsplit=1)[1:]   # «gli spazi non si tolgono e si arrotonda in su»
                if not resto or not _ARROTONDA.search(resto[0]):
                    esiti.add(0)
                    continue
                frase = frase[:no.start()] + " " + resto[0] if not _ARROTONDA.search(frase[:no.start()]) else frase
            else:
                frase = re.split(r"[,:]", frase[:no.start()])[-1] + " arrotonda " + frase[no.end() + ma.end():]
        su, giu, mezza, intera = (bool(x.search(frase)) for x in (_IN_SU, _IN_GIU, _MEZZA, _INTERA))
        esiti.add(None if giu or not su or mezza and intera or re.search(r"\b(?:totale|totali|somm[ae]|complessiv\w+)\b", frase) else .5 if mezza else 1)
    return esiti.pop() if len(esiti) == 1 else None if esiti else 0


def _con_gli_spazi(p: str, m: re.Match) -> bool:
    """La prima cosa detta degli spazi dopo il numero: «1800 battute, spazi inclusi; senza spazi sarebbero circa 1500» li conta (2/1/2027)."""
    detto = _SPAZI.search(p, m.end(), m.end() + 120) or _SPAZI.search(p, max(p.rfind(".", 0, m.start(1)), p.rfind("\n", 0, m.start(1)), m.start() - 80, 0), m.start(1))
    return not (detto and detto["senza"])


def regola(testi: dict[str, str], chiesto) -> dict | None:
    """{"battute": 1800, "spazi": True, "a": 0.5, "minimo": True, "dove": il documento}"""
    for dove, t in [("", chiesto), *testi.items()]:
        p = _piano(str(t or "")[:30_000])
        if m := _LA_REGOLA.search(p):
            n = int(re.sub(r"\D", "", m[1]))
            if 500 <= n <= 5000:
                a = _arrotonda(p)
                return {"battute": n, "spazi": _con_gli_spazi(p, m), "a": a or 0, "minimo": bool(_MINIMO.search(p)), "dove": dove, **({"da_leggere": True} if a is None else {})}
    return None


def _bello(n: float) -> str:
    return f"{n:,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".").rstrip("0").rstrip(",")


def nota(stato: dict, chiesto, testi: dict[str, str]) -> str:
    letti = {**dentro_i_documenti.interi(stato), **testi}
    piano = _piano(str(chiesto or "")[:6000])
    r = regola(letti, chiesto)
    if stato.get("battute_contate") or _DA_SCRIVERE.search(piano) or not (_CHIEDE.search(piano) or r and _A_CARTELLE.search(piano + " " + _piano(letti.get(r["dove"], "")[:5000]))):
        return ""
    quali = {}
    for dove, t in list(letti.items())[:60]:
        t = str(t or "")
        if not dove.lower().endswith(_TESTI) or dove == (r or {}).get("dove") or len(t) > 3_000_000 or t.count(" | ") > 3 or "[Foglio: " in t[:200] or "MAIL SALVATA" in t[:200]:   # le tabelle, le fatture e le mail non sono testi da contare
            continue
        n = conta(t, dove.lower().endswith(".pdf"))
        if n[0] >= CORTO:
            quali[dove] = n
    if not quali:
        return ""
    stato["battute_contate"] = True
    righe = []
    for dove, (con, senza, parole) in quali.items():
        nome, quanto = re.split(r"[\\/]", dove)[-1], ""
        circa = "circa " if dove.lower().endswith(".pdf") else ""
        if r:
            giuste = (con if r["spazi"] else senza) / r["battute"]
            if r.get("da_leggere"):
                pass
            elif r["a"]:
                arrotondate = math.ceil(round(giuste / r["a"], 6)) * r["a"]
                arrotondate = max(arrotondate, 1) if r["minimo"] else arrotondate
                quanto = f" = {circa}{_bello(giuste)} cartelle, che arrotondate fanno {_bello(arrotondate)}"
            else:
                quanto = f" = {circa}{_bello(giuste)} cartelle"
        righe.append(f"- «{nome}»: {circa}{_bello(con)} battute con gli spazi, {_bello(senza)} senza, {_bello(parole)} parole{quanto}")
    come = (f" Una cartella e' di {_bello(r['battute'])} battute, spazi {'compresi' if r['spazi'] else 'esclusi'}" + (f" (c'e' scritto in «{re.split(r'[/]', r['dove'])[-1]}»)" if r["dove"] else "")
            + (f", ogni testo arrotondato {'alla mezza' if r['a'] == .5 else 'alla cartella intera'} in su" if r["a"] else "")
            + (". COME SI ARROTONDA un programma non l'ha capito, e il numero delle cartelle qui non c'e': leggi la regola con le sue parole, e fai il conto da queste battute; se non e' chiara, chiedi all'utente" if r.get("da_leggere") else "") + (", e mai meno di una" if r["minimo"] else "") + "." if r else "")
    return "\n\nBATTUTE E PAROLE, gia' contate da un programma (il titolo compreso): usa questi numeri, non rifarli e non stimarli." + come + "\n" + "\n".join(righe) + ("\nDi un PDF il conto e' «circa» (gli a capo della pagina non sono quelli del testo): dillo all'utente." if any(d.lower().endswith(".pdf") for d in quali) else "") + ("\nQuelli che l'utente non vuole contare lasciali fuori." if len(righe) > 1 else "")
