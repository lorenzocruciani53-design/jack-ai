"""«I corsi già scaduti e quelli che scadono entro il 31 marzo»: quali sono lo conta il codice (26/12/2026).

Con un'AI vera, otto attestati letti bene: nella lettera ne ha chiesti due invece di tre, e uno scadeva a giugno. Qui, appena i documenti sono letti, si dice di ognuno se e' gia' scaduto, se scade entro
il giorno detto dall'utente o dopo; e se poi nella lettera c'e' una scadenza che non c'entra, o ne manca una, lo si dice prima di crearla.
La condizione vale per il documento della sua frase (di_quale_documento.py): «quelli scaduti spostali… poi scrivimi la lettera per la ditta che costa meno» non vuole gli scaduti nella lettera. Lo stesso
giorno, con un'altra AI vera, una lettera giusta era stata fermata cosi'. Solo codice, sul server."""
from __future__ import annotations

import calendar
import datetime
import itertools
import json
import re

from . import date_campo, di_quale_documento, numeri_in_ordine
from .quale_riga import liscio

_I = re.IGNORECASE
_SCADE = re.compile(r"\bscad(?:e|ono|uto|uta|uti|ute|ere|enza|enze|ranno|r[àa])\b|\bin scadenza\b|\bexpir(?:e|es|ed|ing|y)\b|\bdue (?:by|on|before|within|date|in the|this|next)\b|\b(?:is|are|be|falls?|was|were) due\b|\babgelaufen\w{0,2}\b|\bablaufen\w{0,2}\b|\bexpir[ée]\w{0,3}\b|\bvenc(?:e|en|id[oa]s?|em)\b", _I)
_GIA = re.compile(r"\bscadut[ie]\b|\bscadut[oa]\s(?:o|oppure|e|or)\s|\b(?:già|gia['’]?)\sscadut[oa]\b|\bchi\sha\b[^.;:!?\n]{0,40}\bscadut[oa]\b|\bexpired\b|\babgelaufen\w{0,2}\b|\bexpiré(?:e?s?)\b|\bvencid[oa]s?\b", _I)
# «Quelli ancora validi», «i non scaduti»: il contrario di scaduti
_VALIDI = re.compile(r"\b(?:ancora|tuttora)\s(?:valid[ie]|buon[ie]|in corso|in vigore|attiv[ie])\b|\bvalid[ie]\b(?!\s(?:motiv|ragion|argoment))|\bnon\s(?:(?:sono|siano|sia|è|e['’]|ancora|già|gia['’]?|risultano)\s){0,3}scadut[oaie]\b|\bin corso di validità\b|\b(?:contratt|polizz|abbonament|offert|preventiv)\w{1,2}\sin corso\b|\bin vigore\b|"
                     r"\bstill\s(?:valid|good|current|active)\b|\bvalid\s(?:ones|quotes|offers|certificates|contracts|policies)\b|\bnot\s(?:yet\s)?expired\b|\bunexpired\b|\bnoch\sgültig\w{0,2}\b|\b(?:nicht|kein\w{0,2})\sabgelaufen\w{0,2}\b|\bencore\sval(?:able|ide)s?\b|\bnon\sexpirée?s?\b|\b(?:todavía|aún|ainda)\s(?:válid[oa]s?|vigentes?)\b|"
                     r"\bvigentes\b|\b(?:no|não)\s(?:está[n]?\s|estão\s)?vencid[oa]s?\b", _I)
_GLI_ALTRI = re.compile(r"\b(?:gli|le|agli|alle|degli|delle|dagli|dalle)\saltr[ie]\b|\b(?:quell[ie]|i|le)\s(?:che\s(?:rest|riman|avanz)\w{2,5}|rimanenti|restanti)\b|\bil resto\b|\bthe (?:others|other ones|rest|remaining)\b|\bdie (?:anderen|restlichen)\b|\bles autres\b|\bl[oa]s (?:demás|otr[oa]s)\b|\b[oa]s outr[oa]s\b", _I)
_DA_QUANTO = re.compile(r"\bscadut[oaie]\sda\b|\b(?:expired|overdue)\s(?:for|by|since)\b|\bseit\b[^.;\n]{0,30}\babgelaufen", _I)   # «scaduti da più di 30 giorni»: e' un altro conto
_ENTRO = re.compile(r"\b(?:entro(?:\se\snon\soltre)?|prima della fine|by|before|within|bis|avant|antes)\s(?:(?:il|lo|la|i|le|gli|the|zum|le|el|del|di|prossim[ioae]|next)\s|l['’]\s?|fine\s){0,3}(?P<q>[^.;:!?\n]{2,60})", _I)
_QUANTI = {"un": 1, "una": 1, "uno": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "dieci": 10, "quindici": 15, "trenta": 30, "sessanta": 60, "novanta": 90, "one": 1, "two": 2, "three": 3, "six": 6}
_TEMPO = re.compile(r"(?:prossim[ie]\s|next\s)?(?P<n>\d{1,3}|[a-z]{2,9})\s(?:prossim[ie]\s)?(?P<che>giorn[oi]|settiman[ae]|mes[ei]|ann[oi]|days?|weeks?|months?|years?)\b", _I)
_SCRITTA = re.compile(r"\b(?:valid[oaie]?(?:tà)?\s(?:fino\s)?(?:al\b|a\b)|valid[oaie]\s\w{0,12}\s?fino|fino al\b|scad(?:e|enza|rà|ono)\b|da (?:rinnovare|rifare|pagare|saldare) entro|entro il\b|valid (?:until|to)|expir(?:es|y|ation)|due (?:date|by|on)|g[üu]ltig bis|"
                      r"ablauf\w{0,6}|valable jusqu|expire le|v[áa]lid[oa] hasta|vencimiento|v[áa]lid[oa] at[ée]|vencimento)", _I)
_TESTO = frozenset(("word", "docx", "doc", "pdf", "testo", "txt", "text", "md", "markdown", "odt", "rtf", ""))


def _piu_mesi(g: datetime.date, n: int) -> datetime.date:
    anno, mese = g.year + (g.month - 1 + n) // 12, (g.month - 1 + n) % 12 + 1
    return datetime.date(anno, mese, min(g.day, calendar.monthrange(anno, mese)[1]))


def _fine_mese(anno: int, mese: int) -> datetime.date:
    return datetime.date(anno, mese, calendar.monthrange(anno, mese)[1])


def limite(chiesto, oggi: datetime.date | None = None) -> dict | None:
    """{"scaduti": vuole anche quelli gia' scaduti, "entro": il giorno, o None, "validi": quelli che non lo sono ancora}. None = di scadenze entro un giorno non parla."""
    oggi, fuori, validi, chiesto = oggi or datetime.date.today(), None, False, str(chiesto or "")[:6000]
    if _VALIDI.search(chiesto):
        validi, chiesto = True, _VALIDI.sub(" ", chiesto)   # «non scaduti» non e' «scaduti»
    for frase in re.split(r"(?<=[.!?;])\s+|\n+", chiesto)[:80]:
        frase = frase[:700]
        if not _SCADE.search(frase):
            continue
        fuori = fuori or {"scaduti": False, "entro": None}
        fuori["scaduti"] = fuori["scaduti"] or bool(_GIA.search(frase))
        for m in _ENTRO.finditer(frase):
            q, giorno = liscio(m["q"]), None
            if _date := numeri_in_ordine._date(m["q"][:40], oggi):
                giorno = _date[0][1] if _date[0][0] < 14 else None
            elif t := _TEMPO.match(q):
                n = int(t["n"]) if t["n"].isdigit() else _QUANTI.get(t["n"], 0)
                giorno = None if not n else oggi + datetime.timedelta(days=n * (7 if t["che"][0] in "sw" else 1)) if t["che"][0] in "gdsw" else _piu_mesi(oggi, n * (12 if t["che"][0] in "ay" else 1))
            elif mese := next((n for p in re.findall(r"[^\W\d_]+", re.sub(r"\A(?:il\s|the\s)?(?:mese|month)\s(?:di|of)\s", "", q))[:1] if (n := date_campo._che_mese(p))), 0):
                anno = re.search(r"\b20\d\d\b", q[:30])
                giorno = _fine_mese(int(anno[0]) if anno else oggi.year + (mese < oggi.month), mese)
            elif re.match(r"(?:quest[oa]\s|del\s|this\s)?(?:mese|month)\b", q):
                giorno = _fine_mese(oggi.year, oggi.month)
            elif re.match(r"(?:quest['o]\s?|dell['’]\s?|this\s)?(?:anno|year)\b", q):
                giorno = datetime.date(oggi.year, 12, 31)
            if giorno:
                fuori["entro"] = giorno
                break
    solo_scaduti = re.search(r"\bscadut[ie]\b|\b(?:have|has|are|is) expired\b|\bexpired (?:ones|quotes|offers|certificates|contracts|policies|courses)\b", chiesto, _I)   # «la fattura scaduta» e' una, e la sa lui
    if fuori and (fuori["entro"] or fuori["scaduti"] and solo_scaduti) and not _DA_QUANTO.search(chiesto):
        return {**fuori, "validi": validi}
    return {"scaduti": False, "entro": None, "validi": True} if validi else None


def in_tutto(chiesto, oggi: datetime.date | None = None) -> dict | None:
    """Come limite(), pezzo per pezzo: in «butta le offerte scadute e scrivi al tecnico che la caldaia la voglio entro marzo» marzo non e' una scadenza dei documenti."""
    tutte = [v for _g, t in di_quale_documento.pezzi(chiesto) if (v := limite(t, oggi))]
    return {"scaduti": any(v["scaduti"] for v in tutte), "entro": next((v["entro"] for v in tutte if v["entro"]), None), "validi": any(v["validi"] for v in tutte)} if tutte else None


def del_documento(chiesto, che: str, oggi: datetime.date | None = None) -> tuple[dict | None, bool]:
    """(quali ci vanno in quel documento, l'ha detto proprio li'). che: «foglio» o «lettera». None = non mette condizioni, o non si capisce."""
    sue, prima = di_quale_documento.di(chiesto, che)
    if v := limite(sue, oggi):
        return v, True
    if sue and _GLI_ALTRI.search(sue):   # «Quelli scaduti spostali. Con gli altri fammi un foglio»
        detta = next((v for _g, t in reversed(di_quale_documento.pezzi(chiesto)) if t not in sue and (v := limite(t, oggi))), None)
        return ({"scaduti": detta["validi"], "entro": None, "validi": not detta["validi"]}, True) if detta and not detta["entro"] and detta["scaduti"] != detta["validi"] else (None, False)
    for g, t in prima:
        if v := limite(t, oggi):
            return (v, di_quale_documento.rimanda(sue)) if g not in ("foglio", "lettera") or di_quale_documento.rimanda(sue) else (None, False)
    return None, False


def di(testo, oggi: datetime.date | None = None) -> datetime.date | None:
    """Quando scade quel documento: la data accanto a «valido fino al», «scadenza». None = non c'e', o sono due diverse."""
    oggi, trovate = oggi or datetime.date.today(), set()
    righe = str(testo or "").splitlines()[:400]
    for i, riga in enumerate(righe):
        if m := _SCRITTA.search(riga[:300]):
            date = [g for da, g, _f in numeri_in_ordine._date(riga[:300], oggi) if da >= m.start()]
            if not date and i + 1 < len(righe):   # «Scadenza» e sotto la data
                date = [g for _da, g, _f in numeri_in_ordine._date(righe[i + 1][:60], oggi)]
            trovate.update(date[:1])
    return trovate.pop() if len(trovate) == 1 else None


def _bella(g: datetime.date) -> str:
    return g.strftime("%d/%m/%Y")


def _corto(dove: str) -> str:
    return re.split(r"[\\/]", dove)[-1]


def segna(stato: dict, chiesto, documenti: list[tuple[str, str]], oggi: datetime.date | None = None) -> str:
    """documenti: (dove sta, che cosa c'e' scritto), appena letti. La nota per l'AI; "" = l'utente non parla di scadenze, o qui non ce ne sono."""
    oggi = oggi or datetime.date.today()
    if not (v := in_tutto(chiesto, oggi)):
        return ""
    sue = stato.setdefault("scadenze_lette", {})
    nuove = {dove: g for dove, testo in documenti if (g := di(testo, oggi))}
    sue.update(nuove)
    if not nuove or len(sue) < 2:
        return ""
    return _detto(sue, chiesto, v, oggi)


def _divise(sue: dict, v: dict, oggi: datetime.date) -> tuple[list, list, list]:
    fila = sorted(sue.items(), key=lambda x: x[1])
    entro = v["entro"] or oggi
    return [x for x in fila if x[1] < oggi], [x for x in fila if oggi <= x[1] <= entro and v["entro"]], [x for x in fila if x[1] > entro or not v["entro"] and x[1] >= oggi]


def voluti(sue: dict, v: dict | None, oggi: datetime.date) -> list[tuple[str, datetime.date]]:
    """I documenti che rispettano quella condizione, dalla scadenza piu' vecchia. sue: {dove sta: quando scade}."""
    if not v:
        return sorted(sue.items(), key=lambda x: x[1])
    gia, si, no = _divise(sue, v, oggi)
    return [*(gia if v["scaduti"] else []), *si, *(no if v["validi"] else [])]


_COME_SI_CHIAMA = {"foglio": "nel foglio", "lettera": "nella lettera"}


def _detto(sue: dict, chiesto, v: dict, oggi: datetime.date) -> str:
    gia, si, no = _divise(sue, v, oggi)
    nomi = lambda f: ", ".join(f"«{_corto(d)}» {_bella(g)}" for d, g in f[:20]) or "nessuno"  # noqa: E731
    nota = f"\n\nSCADENZE, contate dal computer (oggi e' il {_bella(oggi)}). Gia' scaduti: {nomi(gia)}." + (f" Scadono entro il {_bella(v['entro'])}: {nomi(si)}. Scadono dopo: {nomi(no)}." if v["entro"] else f" Ancora validi: {nomi(no)}.")
    for che, dove in _COME_SI_CHIAMA.items():   # ognuno ha i suoi: nella lettera i tre da rifare, nel foglio tutti e sette (26/12/2026)
        suo, li = del_documento(chiesto, che, oggi)
        if suo and li and not (che == "lettera" and suo["validi"]):   # «la lettera per la ditta che costa meno, fra quelle valide»: e' una sola
            nota += f" Fra questi, {dove} vanno solo: {', '.join(f'«{_corto(d)}»' for d, _g in voluti(sue, suo, oggi)[:20]) or 'nessuno'}."
    return nota


_APERTURA = re.compile(r"(?m)^[ \t\\]{0,6}(?:(?:Spett(?:abile|\.(?:le)?)|Gentil[ei]|Egregi[oa]?|Car[oaie]|Stimat[oa]|All[ao] (?:cortese attenzione d\w{1,4}|ditta|dott\w{0,6}|sig\w{0,4})|All['’]attenzione d\w{1,4}|Ciao|Buongiorno|Salve|Dear|Hello|Hi|Sehr geehrte\w?|Liebe\w?|Ch[eè]re?|Madame|Monsieur|Estimad[oa]|Querid[oa]|Prezad[oa])\.?[ \t]{1,3})(?P<chi>[^\n,;:\\]{3,80})")
_NON_LO_DICE = frozenset("ditta signor signora signori signore studio societa azienda spett spettabile gentile gentili clienti cliente team responsabile direzione ufficio della delle degli madam customer company".split())


def _a_uno_solo(stato: dict, sue: dict, testo: str) -> bool:
    """La lettera e' per uno di loro («Spett.le Serramenti Pontelungo», «Gentile Rosa Valli»), non per chi li tiene tutti: ci sta solo il suo, e non ne manca nessuno."""
    carte = [liscio(t[:6000]) for d, t in (stato.get("documenti_letti") or {}).items() if d in sue]
    for m in itertools.islice(_APERTURA.finditer(testo), 5):
        parole = [p for p in re.findall(r"[^\W\d_]{3,}", liscio(m["chi"])) if p not in _NON_LO_DICE]
        quanti = sum(all(re.search(rf"(?<!\w){re.escape(p)}(?!\w)", c) for p in parole) for c in carte) if parole else 0
        if 0 < quanti < len(carte) and quanti * 2 <= len(carte):
            return True
    return False


_VALORI = re.compile(r"(?<![\w.,])\d{1,3}(?:[.' ]\d{3})+(?:,\d{1,2})?(?![\w]|[.,]\d)|(?<![\w.,/])\d{2,9}(?:,\d{1,2})?(?![\w/]|[.,]\d)")


def _suoi_valori(testo: str, oggi: datetime.date) -> set:
    """I numeri e i giorni scritti in un testo: «1.490,00» e «1490» sono lo stesso; un anno da solo non dice niente."""
    righe = str(testo or "")[:20_000].splitlines()[:600]
    numeri = {n for r in righe for m in _VALORI.finditer(r[:400]) if len(n := re.sub(r",\d{1,2}\Z", "", m[0]).translate({46: None, 39: None, 32: None}).lstrip("0")) >= 2 and not re.fullmatch(r"(?:19|20)\d\d", n)}
    return numeri | {g for r in righe for _da, g, _f in numeri_in_ordine._date(r, oggi)}


def per_uno_scaduto(stato: dict, chiesto, argomenti: dict, oggi: datetime.date | None = None) -> str:
    """«Con quelli ancora validi… poi la lettera per la ditta che fra queste costa meno»: e la lettera accettava il preventivo piu' basso di tutti, scaduto da un mese e appena spostato fra gli scaduti
    (26/12/2026, con un'AI vera). Di chi parla una lettera lo dicono i suoi numeri: il numero del preventivo, il prezzo, il telefono, che stanno in un documento solo. Se parla di uno solo, e quello e'
    scaduto, non si crea: una volta. "" = va bene, o non si sa."""
    oggi, sue = oggi or datetime.date.today(), stato.get("scadenze_lette") or {}
    if stato.get("scaduto_detto") or len(sue) < 2 or str(argomenti.get("formato") or "").strip().lower().lstrip(".") not in _TESTO:
        return ""
    v, _li = del_documento(chiesto, "lettera", oggi)
    if not v or not v["validi"] or v["scaduti"] or v["entro"]:
        return ""
    letti = {d: _suoi_valori(t, oggi) for d, t in (stato.get("documenti_letti") or {}).items() if d in sue}
    if len(letti) < 2:
        return ""
    testo = json.dumps([argomenti.get(k) for k in ("sezioni", "testo", "tabella")], ensure_ascii=False).replace("\\n", "\n").replace('"', "\n")
    scritti = _suoi_valori(testo, oggi)
    solo_suoi = {d: {x for x in suoi if not any(x in altri for e, altri in letti.items() if e != d)} & scritti for d, suoi in letti.items()}
    di_chi = [d for d, trovati in solo_suoi.items() if trovati]
    if len(di_chi) != 1 or len(solo_suoi[di_chi[0]]) < 2 or sue[di_chi[0]] >= oggi or not (buoni := [d for d, g in sue.items() if g >= oggi and d in letti]):
        return ""
    stato["scaduto_detto"] = True
    return (f"NON CREATA: questa lettera parla di «{_corto(di_chi[0])}», che e' scaduto il {_bella(sue[di_chi[0]])}, e l'utente la vuole per uno di quelli ancora validi: {', '.join(f'«{_corto(d)}»' for d in buoni[:20])}. "
            "Scegli fra questi quello che ha chiesto lui, e rifai la lettera coi dati di quel documento.")


def nella_lettera(stato: dict, chiesto, argomenti: dict, oggi: datetime.date | None = None) -> str:
    """Prima di creare una lettera o una mail che elenca le scadenze: "" = va bene, o non si sa. La prima volta si ferma, con l'elenco giusto gia' scritto. La seconda lo mette a posto l'app, qui negli
    argomenti; se non si puo' la lettera nasce com'e', e in fondo alla risposta si dice chi manca (elenco_nella_lettera.py). Prima passava in silenzio (26/12/2026)."""
    oggi, sue = oggi or datetime.date.today(), stato.get("scadenze_lette") or {}
    if len(sue) < 2 or str(argomenti.get("formato") or "").strip().lower().lstrip(".") not in _TESTO:
        return ""
    v, li = del_documento(chiesto, "lettera", oggi)
    if not v or v["validi"] or not (v["scaduti"] or v["entro"]):
        return ""
    testo = json.dumps([argomenti.get(k) for k in ("sezioni", "testo", "tabella")], ensure_ascii=False).replace("\\n", "\n").replace('"', "\n")[:20000]
    scritte = {g for riga in testo.splitlines()[:600] for _da, g, _f in numeri_in_ordine._date(riga, oggi)}
    gia, si, no = _divise(sue, v, oggi)
    dentro = [*(gia if v["scaduti"] else []), *si]
    buone = {g for _d, g in dentro}
    troppe, manca = [(d, g) for d, g in no if g in scritte and g not in buone], [(d, g) for d, g in dentro if g not in scritte]
    dette = scritte & {*sue.values()}
    if not dette or not dentro or not li and len(dette) < 2 or _a_uno_solo(stato, sue, testo):
        return ""
    from . import elenco_nella_lettera, una_riga_ognuno
    file = argomenti.get("file")   # con «scrivi» conta il nome del file: li' il titolo e' quello della chat
    titolo = str(_corto(str(next(iter(file or []), "") if isinstance(file, list) else file or "")) or argomenti.get("titolo") or "la lettera")[:80]
    si_puo = una_riga_ognuno._tutti_o_quali(str(chiesto or ""), oggi, "lettera")[0] and not elenco_nella_lettera.a_ognuno(str(chiesto or ""))   # «solo quelli di Marco»: quali vuole qui non si sa contare, e l'app non ci mette mano
    giusto = elenco_nella_lettera.guarda(stato, str(chiesto or ""), argomenti, dentro, v, oggi) if si_puo else None
    storte = giusto["storte"] if giusto else []
    manca += giusto["mancano"] if giusto else []
    if not troppe and not manca and not storte:
        if titolo in stato.get("lettere_sbagliate", ()):   # rifatta giusta
            for note in ("righe_senza_posto", "righe_di_troppo"):
                (stato.get(note) or {}).pop(titolo, None)
        return ""
    if stato.get("scadenze_dette"):
        if si_puo:
            elenco_nella_lettera.sistema(stato, titolo, giusto, manca, troppe)
        return ""
    stato["scadenze_dette"] = True
    chi = lambda d: f" ({x})" if (x := (giusto or {}).get("chi", {}).get(d) or elenco_nella_lettera.chi_e(stato, d)) else ""  # noqa: E731
    nomi = lambda f: ", ".join(f"quello di «{_corto(d)}», {_bella(g)}{chi(d)}" for d, g in f[:12])  # noqa: E731
    if giusto:
        return ("NON CREATO ANCORA: l'elenco non e' quello che ha chiesto l'utente." + (f" Manca {nomi(manca)}." if manca else "") + (f" Non ci va {nomi(troppe)}: scade dopo." if troppe else "")
                + "".join(f" In «{_corto(d)}» non c'e' scritto «{prima[:80]}» ma «{giusto['chi'].get(d, '')[:80]}»." for d, prima in storte[:6])
                + f" In tutto sono {len(dentro)}, scritti cosi':\n" + "\n".join(r.strip() for r in giusto["righe"][:40]) + "\nRifai la chiamata: lo stesso testo, con queste righe al posto di quelle di prima, copiate come sono.")
    return ("NON CREATO ANCORA: le scadenze non sono quelle che ha chiesto l'utente"
            + (f" (gia' scaduti o entro il {_bella(v['entro'])})" if v["entro"] and v["scaduti"] else f" (entro il {_bella(v['entro'])})" if v["entro"] else " (quelli gia' scaduti)") + "."
            + (f" Manca {nomi(manca)}." if manca else "") + (f" Non ci va {nomi(troppe)}: scade dopo." if troppe else "")
            + f" In tutto sono {len(dentro)}: {', '.join(f'«{_corto(d)}» {_bella(g)}{chi(d)}' for d, g in dentro[:20])}. Rifai la chiamata con quelli, e solo quelli.")
