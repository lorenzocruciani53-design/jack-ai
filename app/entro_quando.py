"""«I corsi già scaduti e quelli che scadono entro il 31 marzo»: quali sono lo conta il codice (26/12/2026).

Con un'AI vera, otto attestati letti bene: nella lettera ne ha chiesti due invece di tre, e uno scadeva a giugno. Qui, appena i documenti sono letti, si dice di ognuno se e' gia' scaduto, se scade entro
il giorno detto dall'utente o dopo; e se poi nella lettera c'e' una scadenza che non c'entra, o ne manca una, lo si dice una volta prima di crearla. Solo codice, sul server."""
from __future__ import annotations

import calendar
import datetime
import json
import re

from . import date_campo, numeri_in_ordine
from .quale_riga import liscio

_I = re.IGNORECASE
_SCADE = re.compile(r"\bscad(?:e|ono|uto|uta|uti|ute|ere|enza|enze|ranno|r[àa])\b|\bin scadenza\b|\bexpir(?:e|es|ed|ing|y)\b|\bdue (?:by|on|before|within|date|in the|this|next)\b|\b(?:is|are|be|falls?|was|were) due\b|\babgelaufen\w{0,2}\b|\bablaufen\w{0,2}\b|\bexpir[ée]\w{0,3}\b|\bvenc(?:e|en|id[oa]s?|em)\b", _I)
_GIA = re.compile(r"\bscadut[ie]\b|\bexpired\b|\babgelaufen\w{0,2}\b|\bexpiré(?:e?s?)\b|\bvencid[oa]s?\b", _I)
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
    """{"scaduti": vuole anche quelli gia' scaduti, "entro": il giorno, o None}. None = di scadenze entro un giorno non parla."""
    oggi, fuori = oggi or datetime.date.today(), None
    for frase in re.split(r"(?<=[.!?;])\s+|\n+", str(chiesto or "")[:6000])[:80]:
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
    solo_scaduti = re.search(r"\bscadut[ie]\b", str(chiesto or "")[:6000], _I)   # «la fattura scaduta» e' una, e la sa lui
    return fuori if fuori and (fuori["entro"] or fuori["scaduti"] and solo_scaduti) and not _DA_QUANTO.search(str(chiesto)[:6000]) else None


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
    if not (v := limite(chiesto, oggi)):
        return ""
    sue = stato.setdefault("scadenze_lette", {})
    nuove = {dove: g for dove, testo in documenti if (g := di(testo, oggi))}
    sue.update(nuove)
    if not nuove or len(sue) < 2:
        return ""
    return _detto(sue, v, oggi)


def _divise(sue: dict, v: dict, oggi: datetime.date) -> tuple[list, list, list]:
    fila = sorted(sue.items(), key=lambda x: x[1])
    entro = v["entro"] or oggi
    return [x for x in fila if x[1] < oggi], [x for x in fila if oggi <= x[1] <= entro and v["entro"]], [x for x in fila if x[1] > entro or not v["entro"] and x[1] >= oggi]


def _detto(sue: dict, v: dict, oggi: datetime.date) -> str:
    gia, si, no = _divise(sue, v, oggi)
    nomi = lambda f: ", ".join(f"«{_corto(d)}» {_bella(g)}" for d, g in f[:20]) or "nessuno"  # noqa: E731
    return (f"\n\nSCADENZE, contate dal computer (oggi e' il {_bella(oggi)}). Gia' scaduti: {nomi(gia)}." + (f" Scadono entro il {_bella(v['entro'])}: {nomi(si)}." if v["entro"] else "")
            + f" Scadono dopo, quindi fuori da quelli che ha detto l'utente: {nomi(no)}.")


def nella_lettera(stato: dict, chiesto, argomenti: dict, oggi: datetime.date | None = None) -> str:
    """Prima di creare una lettera o una mail che elenca le scadenze: "" = va bene, o non si sa. Una volta sola: se l'AI la rimanda uguale, passa."""
    oggi, sue = oggi or datetime.date.today(), stato.get("scadenze_lette") or {}
    if len(sue) < 2 or stato.get("scadenze_dette") or str(argomenti.get("formato") or "").strip().lower().lstrip(".") not in _TESTO or not (v := limite(chiesto, oggi)):
        return ""
    testo = json.dumps([argomenti.get(k) for k in ("sezioni", "testo", "tabella")], ensure_ascii=False).replace("\\n", "\n").replace('"', "\n")[:20000]
    scritte = {g for riga in testo.splitlines()[:600] for _da, g, _f in numeri_in_ordine._date(riga, oggi)}
    gia, si, no = _divise(sue, v, oggi)
    dentro = [*(gia if v["scaduti"] else []), *si]
    buone = {g for _d, g in dentro}
    troppe, manca = [(d, g) for d, g in no if g in scritte and g not in buone], [(d, g) for d, g in dentro if g not in scritte]
    if not (scritte & {*sue.values()}) or not troppe and not manca or not dentro:
        return ""
    stato["scadenze_dette"] = True
    nomi = lambda f: ", ".join(f"quello di «{_corto(d)}», {_bella(g)}" for d, g in f[:12])  # noqa: E731
    return ("NON CREATO ANCORA: le scadenze non sono quelle che ha chiesto l'utente"
            + (f" (gia' scaduti o entro il {_bella(v['entro'])})" if v["entro"] and v["scaduti"] else f" (entro il {_bella(v['entro'])})" if v["entro"] else " (quelli gia' scaduti)") + "."
            + (f" Manca {nomi(manca)}." if manca else "") + (f" Non ci va {nomi(troppe)}: scade dopo." if troppe else "")
            + f" In tutto sono {len(dentro)}: {', '.join(f'«{_corto(d)}» {_bella(g)}' for d, g in dentro[:20])}. Rifai la chiamata con quelli, e solo quelli.")
