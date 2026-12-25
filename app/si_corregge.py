"""«Dal quattro al dieci gennaio, anzi no, all'undici»: chi detta si corregge, e vale l'ultima cosa che ha detto (25/12/2026).

Provando Jack con un'AI vera, un cartello dettato a voce: «dal quattro al dieci gennaio anzi no all'undici perché lunedì mi arriva il corriere». Sul cartello c'era scritto «dal 4 al 10 gennaio», e sotto
«Motivo: arrivo corriere».
- nota(): che cosa vale adesso, scritto in fondo alla richiesta;
- nel_testo(): in un documento il valore di prima diventa quello giusto, con l'articolo giusto («al 10» → «all'11»), e il perche' che ha raccontato a Jack non ci finisce;
- fermo(): in un campo o in un programma il valore di prima non si scrive.
Giorni, orari, giorni della settimana, mesi, quantita' e prezzi; dei nomi si dice solo qual e' quello buono. Solo regole, niente AI. Sta sul server: vale per ogni computer."""
from __future__ import annotations

import datetime
import re
from dataclasses import dataclass

from . import conti_detti, date_campo, del_gruppo, quando_detto
from .quale_riga import liscio

_I = re.IGNORECASE
_MARCA = (r"(?:anzi(?:,? no| meglio| facciamo)?|no,? scusa(?:mi)?|scusa(?:mi)?,? no|scusa(?:mi)?|no,? aspetta|aspetta(?:,? no)?|no no|volevo dire|cioe no|no cioe|mi correggo|mi sono sbagliat[oa]|ho sbagliato|errata corrige|no,? meglio|no,? facciamo|or rather|(?:no,? )?wait(?:,? no)?|sorry|i mean(?:t)?"
          r"|actually|scratch that|no,? make (?:it|that)|nein|besser gesagt|quatsch|ich mein(?:t)?e|(?:non,? )?pardon|enfin non|je v(?:eux|oulais) dire|perdon|digo|mejor dicho|quer(?:ia|o) decir|no,? mejor|alias|quer(?:ia)? dizer|desculpa|ou melhor)")
_M = "|".join(sorted((m for m in del_gruppo._MESE if len(m) > 2), key=len, reverse=True))
_SETT = (r"lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|monday|tuesday|wednesday|thursday|friday|saturday|sunday|montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonntag"
         r"|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|lunes|martes|miercoles|jueves|viernes|sabado|domingo")
_GIORNI_IT = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
_U = r"(?:€|euro|eur|\$|dollari|£|sterline|kg|chil[io]|etti|grammi|g|litri|litro|l|km|chilometri|metri|m|cm|persone|posti|coperti|ospiti|copie|pezzi|fogli|pagine|giorni|settimane|mesi|ore|minuti|bottiglie|scatole|camere|notti|people|copies|pages|days|weeks|hours|minutes|nights|rooms|personen|personnes|personas|pessoas)"
_ORARIO = ("alle", "dalle", "ore", "le", "at", "um", "las", "a las", "às", "as", "fino alle", "sino alle", "per le")
_DEL_MESE = ("al", "all'", "dal", "dall'", "il", "l'", "del", "dell'", "nel", "nell'", "fino al", "fino all'", "sino al", "on the", "the", "am", "den", "zum", "vom", "au", "du", "el", "entro il", "entro l'")
_COSA = re.compile(rf"(?<![\w.,/:])(?P<p>(?:(?:fino|sino|entro|per|on|a|until) )?(?:alle|dalle|all'|dall'|dell'|nell'|al|dal|del|nel|ore|le|la|il|l'|a|di|da|per|in|the|at|to|on|for|um|am|zum|vom|bis|den|au|du|el|las|as) ?)?(?:"
                   rf"(?P<sett>{_SETT})(?: (?P<sg>\d{{1,2}})(?: (?P<sm>{_M}))?)?|(?P<g>\d{{1,2}})(?:°|º|\.)? (?:di |de |of )?(?P<m>{_M})|(?P<g2>\d{{1,2}})/(?P<m2>\d{{1,2}})(?:/\d{{2,4}})?|(?P<h>\d{{1,2}})(?:[:.](?P<mm>\d\d)(?!\d)| e (?P<mezza>mezza|mezzo|un quarto|tre quarti))"
                   rf"|(?P<n>\d{{1,7}}(?:[.,]\d{{1,3}})?) ?(?P<u>{_U})(?!\w)|(?P<nudo>\d{{1,7}}(?:[.,]\d{{1,3}})?)|(?P<solo>{_M}))(?![\w/])")
_CORREGGE = re.compile(rf"[ ,;:.…–-]{{0,6}}(?<![\w']){_MARCA}(?![\w'])[ ,;:.…–-]{{0,6}}")
_PERCHE = re.compile(r"[ ,]{0,3}(?:perche|siccome|visto che|dato che|che tanto|tanto|because|since|weil|da ja|parce que|car|porque|ya que|ja que) ([^.?!;\n]{4,160})")
_FINE_DEL_PERCHE = re.compile(r"\b(?:ecco|e che|e poi|e niente|quindi|e (?:ri)?apr\w+|e sotto|e in fondo|e scriv\w+|e mett\w+|so|and then|und dann|et puis|y luego|e depois)\b")
_IN_PRIMA = re.compile(r"\b(?:mi|io|ho|devo|sono|mio|mia|miei|mie|me|i|i'm|my|ich|mein\w*|mir|mich|je|j'ai|mon|ma|mes|moi|yo|tengo|eu|meu|minha|tenho)\b")
_VERBATIM = re.compile(r"\b(?:traduc\w*|trascriv\w*|parola per parola|testual\w+|translate|transcribe|word for word|ubersetz\w*|tradu(?:is|ire|zca|cir|zir)\w*)\b")


@dataclass
class Cambio:
    """Una correzione: quello che valeva prima e quello che vale adesso."""
    tipo: str                 # giorno, ora, settimana, mese, misura, numero, nome
    vecchio: str
    nuovo: str
    da: tuple = ()
    a: tuple = ()
    certo: bool = True        # il valore di prima non serve a nient'altro
    motivo: str = ""          # il perche', detto a Jack


def _leggi(m: re.Match) -> tuple[str, dict]:
    p = (m["p"] or "").strip()
    if m["sett"]:
        return "settimana", {"sett": m["sett"], "n": int(m["sg"]) if m["sg"] else None, "mese": del_gruppo._MESE.get(m["sm"] or "")}
    if m["g"]:
        return "giorno", {"n": int(m["g"]), "mese": del_gruppo._MESE[m["m"]], "scritto": m["m"]}
    if m["g2"]:
        return "giorno", {"n": int(m["g2"]), "mese": int(m["m2"])}
    if m["h"]:
        return "ora", {"n": int(m["h"]), "min": int(m["mm"]) if m["mm"] else {"un quarto": 15, "tre quarti": 45}.get(m["mezza"], 30)}
    if m["n"]:
        return "misura", {"n": m["n"], "u": m["u"]}
    if m["solo"]:
        return "mese", {"mese": del_gruppo._MESE[m["solo"]], "scritto": m["solo"]}
    n = m["nudo"]
    if p in _ORARIO and n.isdigit() and int(n) <= 24:
        return "ora", {"n": int(n), "min": 0}
    if p in _DEL_MESE and n.isdigit() and 1 <= int(n) <= 31:
        return "giorno", {"n": int(n), "mese": None}
    return "numero", {"n": n, "p": p}


def _vanno_insieme(prima: str, dopo: str) -> bool:
    return prima == dopo or dopo == "numero" or (prima, dopo) in (("numero", "misura"), ("giorno", "mese"), ("numero", "giorno"), ("settimana", "giorno"))


def _giorno(v: dict) -> str:
    return f"{v['n']} {v.get('scritto') or (_nome_mese(v['mese']))}" if v.get("mese") else f"il {v['n']}"


def _nome_mese(n: int) -> str:
    return ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")[n - 1]


def _unisci(prima: str, a: dict, dopo: str, b: dict) -> Cambio | None:
    """Il valore nuovo prende da quello di prima il pezzo che non ha ripetuto: «il 10 gennaio, anzi l'11»."""
    if dopo == "numero":   # «20 euro, no scusa, 25»: e' la stessa cosa di prima
        if prima in ("giorno", "ora", "settimana"):
            if not str(b["n"]).isdigit():
                return None
            b, dopo = {"n": int(b["n"]), "min": 0, "mese": None}, "giorno" if prima == "settimana" else prima
        else:
            b, dopo = {"n": b["n"], "u": a.get("u")}, prima
    if dopo == "mese" and prima == "giorno":
        return Cambio("giorno", _giorno(a), f"{a['n']} {b['scritto']}", (a["n"], a.get("mese")), (a["n"], b["mese"]))
    if dopo == "giorno":
        if prima == "settimana":
            if not a.get("n"):
                return None
            a = {"n": a["n"], "mese": a.get("mese")}
        mese = b.get("mese") or a.get("mese")
        a, b = {**a, "mese": a.get("mese") or mese}, {**b, "mese": mese, "scritto": b.get("scritto") or a.get("scritto")}
        a.setdefault("scritto", b.get("scritto"))
        a["scritto"] = a.get("scritto") or b.get("scritto")
        return None if (a["n"], a["mese"]) == (b["n"], b["mese"]) or not str(a["n"]).isdigit() else Cambio("giorno", _giorno(a), _giorno(b), (int(a["n"]), a["mese"]), (b["n"], b["mese"]))
    if dopo == "ora":
        come = lambda v: f"{v['n']}:{v['min']:02d}" if v.get("min") else f"{v['n']}"  # noqa: E731
        uguali = (a["n"], a.get("min", 0)) == (b["n"], b.get("min", 0))
        return None if uguali else Cambio("ora", f"alle {come(a)}", f"alle {come(b)}", (a["n"], a.get("min", 0)), (b["n"], b.get("min", 0)))
    if dopo == "settimana":
        if a["sett"] == b["sett"]:
            return None
        return Cambio("settimana", a["sett"], b["sett"], (a["sett"],), (b["sett"],))
    if dopo == "mese":
        return None if a["mese"] == b["mese"] else Cambio("mese", a["scritto"], b["scritto"], (a["mese"],), (b["mese"],))
    u = b.get("u") or a.get("u")
    if prima == "misura" and b.get("u") and liscio(b["u"])[:3] != liscio(a["u"])[:3] or a["n"] == b["n"]:
        return None
    return Cambio("misura" if u else "numero", f"{a['n']} {u}" if u else str(a["n"]), f"{b['n']} {u}" if u else str(b["n"]), (str(a["n"]), u), (str(b["n"]), u))


def _ancora_buono(c: Cambio, resto: str) -> bool:
    """Il valore di prima l'ha detto anche per un'altra cosa: «alle 10, anzi alle 11; e quello delle 10 lascialo»."""
    n = re.escape(str(c.da[0]))
    if c.tipo == "giorno":
        return bool(re.search(rf"(?<![\d/.,])0?{n}(?: (?:{_M})\b|/\d)|(?:\b(?:il|al|dal|del|nel) |\b(?:l|all|dall|dell)'){n}(?![\d:.,/]|\w)", resto))
    if c.tipo == "ora":
        return bool(re.search(rf"\b(?:alle|dalle|delle|le|ore|at|um) {n}(?![\d/]|\w)", resto))
    return bool(re.search(rf"(?<![\w.,]){n}(?![\w]|[.,]\d)", resto))


def correzioni(testo) -> list[Cambio]:
    """Le correzioni di quella richiesta, nell'ordine."""
    if not isinstance(testo, str) or not re.search(_MARCA, liscio(testo[:6000])):
        return []
    t = re.sub(rf"\b(?:primo|first|erster?|premier|primero|primeiro) (?=(?:di |de |of )?(?:{_M})\b)", "1 ", liscio(conti_detti.cifre(re.sub(r"[«\"“][^«»\"“”\n]{0,2000}[»\"”]", " ", testo[:6000]))))
    if _VERBATIM.search(t):
        return []
    fuori = []
    for m in _CORREGGE.finditer(t):
        b = re.compile(r"(?:(?:facciamo|metti|mettiamo|fai|sono|era|erano|e'|make it|say) )?").match(t, m.end())
        b = _COSA.match(t, b.end())
        inizio = max(m.start() - 90, max(t.rfind(c, 0, m.start()) for c in "?!;\n") + 1, 0)
        prima = [x for x in _COSA.finditer(t[:m.start()], inizio) if m.start() - x.end() <= 45]
        if not b or not prima:
            continue
        dopo, vb = _leggi(b)
        letti = [(x, *_leggi(x)) for x in prima]
        adatti = [x for x in letti if _vanno_insieme(x[1], dopo)]
        if not adatti or dopo == "numero" and len({x[1] for x in adatti}) > 1 and m.start() - adatti[-1][0].end() > 3:   # «4 persone alle 8 di sera, anzi 5»: non si sa quale dei due
            continue
        a, tipo, va = adatti[-1]
        c = _unisci(tipo, va, dopo, vb)
        if not c:
            continue
        c.certo = not _ancora_buono(c, t[:a.start()] + " § " + t[b.end():])
        if (p := _PERCHE.match(t, b.end())) and (sue := _FINE_DEL_PERCHE.split(p[1], maxsplit=1)[0].strip(" ,")) and _IN_PRIMA.search(sue):
            c.motivo = sue
        fuori.append(c)
    return fuori[:6]


_NOME = r"[A-ZÀ-Þ][\w'’]{1,30}(?: [A-ZÀ-Þ][\w'’]{1,30})?"
_DUE_NOMI = re.compile(rf"\b(?:a|ad|al|alla|con|per|da|di|to|for|with|an|für|mit|à|pour|avec|para|com) (?P<a>{_NOME})[ ,.…–-]{{0,6}}\b(?:[Aa]nzi(?:,? no)?|[Nn]o,? scusa|[Ss]cusa(?:mi)?,? no|[Vv]olevo dire|[Nn]o,? aspetta|(?:no,? )?wait,?(?: no)?|I mean|sorry|mejor dicho|quiero decir|pardon|besser gesagt)[ ,.…–-]{{1,6}}"
                        rf"(?:(?:a|ad|al|alla|con|per|da|di|to|for|with|an|für|mit|à|pour|avec|para|com) )?(?P<b>{_NOME})")


def _nomi(testo: str) -> list[Cambio]:
    return [Cambio("nome", m["a"], m["b"]) for m in _DUE_NOMI.finditer(testo[:6000]) if m["a"] != m["b"]][:3] if isinstance(testo, str) else []


def nota(chiesto) -> str:
    """Da mettere in fondo alla richiesta, nella copia che legge l'AI. "" = non si e' corretto."""
    cc = [*correzioni(chiesto), *_nomi(chiesto)]
    if not cc:
        return ""
    fuori = "mentre scriveva l'utente si e' corretto, vale l'ultima cosa che ha detto: " + "; ".join(f"«{c.nuovo}», e non piu' «{c.vecchio}»" for c in cc) + "."
    motivi = [c.motivo for c in cc if c.motivo]
    return fuori + (f" Il perche' («{'», «'.join(motivi)}») lo racconta a te: in un documento o in un messaggio per altri non va scritto." if motivi else "")


# ---- quello che si scrive

_VOCALE = (8, 11)
_CON_L_APOSTROFO = {"al": "all'", "dal": "dall'", "del": "dell'", "nel": "nell'", "sul": "sull'", "il": "l'"}


def _articolo(art: str, n: int) -> str:
    """«al 10» → «all'11», «dell'8» → «del 9»."""
    pulito = art.strip()
    ultima = re.split(r"\s", pulito)[-1] if pulito else ""
    if not ultima:
        return art
    piano, davanti = liscio(ultima).replace("’", "'"), pulito[:len(pulito) - len(ultima)]
    nuova = _CON_L_APOSTROFO.get(piano, piano) if n in _VOCALE else {v: k for k, v in _CON_L_APOSTROFO.items()}.get(piano, piano)
    if nuova == piano:
        return art
    nuova = nuova.capitalize() if ultima[0].isupper() else nuova
    return davanti + nuova + ("" if nuova.endswith("'") else " ")


def _che_giorno_e(giorno: int, mese: int, oggi: datetime.date) -> str:
    g = next((d for a in (oggi.year, oggi.year + 1) if (d := date_campo._data(a, mese, giorno)) and d >= oggi), None)
    return _GIORNI_IT[g.weekday()] if g else ""


def _cambia(testo: str, c: Cambio, oggi: datetime.date) -> str:
    """Il testo col valore giusto al posto di quello di prima."""
    if c.tipo == "giorno":
        (vecchio, mese), (nuovo, mese_n) = c.da, c.a
        if not mese or mese != mese_n and not mese_n:
            return testo
        nomi = "|".join(sorted({*del_gruppo._NOMI_MESI[mese - 1], *(x[:3] for x in del_gruppo._NOMI_MESI[mese - 1])}, key=len, reverse=True))
        art = r"(?P<art>\b(?:(?:fino|sino|entro)\s)?(?:al|dal|del|nel|sul|il)\s|\b(?:all|dall|dell|nell|sull|l)['’])?"
        sett = r"(?P<sett>(?:luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica)\s)?"

        def fai(m):
            giorno = _che_giorno_e(nuovo, mese_n, oggi) if m["sett"] else ""
            giorno = (giorno.capitalize() if m["sett"][0].isupper() else giorno) + " " if giorno else ""
            dopo = m["dopo"]
            if mese_n != mese:
                dopo = re.sub(r"[^\W\d_]{3,}", _nome_mese(mese_n), dopo, count=1) if re.search(r"[^\W\d_]{3,}", dopo) else re.sub(r"\d+", f"{mese_n:02d}", dopo, count=1)
            davanti = m["art"] or ""
            return (davanti if giorno else _articolo(davanti, nuovo)) + giorno + str(nuovo) + dopo
        fatto = re.sub(rf"(?i){art}{sett}(?<![\d/.,:])0?{vecchio}(?P<dopo>(?:°|º|\.)?(?:\s(?:di\s)?(?:{nomi})(?![\w'])|[/.-]0?{mese}(?!\d)))", fai, testo)
        if mese_n == mese:   # «dal 4 al 10», e il mese e' detto piu' in la'
            fatto = re.sub(rf"(?i)(?P<art>\b(?:(?:fino|sino|entro)\s)?(?:al|dal|il)\s|\b(?:all|dall|l)['’])(?P<sett>)0?{vecchio}(?P<dopo>)(?![\d:.,/%°]|\s?(?:€|euro|kg|km|ore|%|minut|person|pezz|post|copie|litr|gramm|grad|{_M})|\w)", fai, fatto)
        return fatto
    if c.tipo == "ora":
        (h, mi), (hn, mn) = c.da, c.a

        def ora(m):
            sera = int(m["h"]) == h + 12 and h < 12
            nuova = hn + 12 if sera and hn < 12 else hn
            segno = m["segno"] or (":" if mn else "")
            return m["prima"] + (f"0{nuova}" if m["h"].startswith("0") and nuova < 10 else str(nuova)) + (f"{segno}{mn:02d}" if segno else "")
        minuti = rf"(?P<segno>[:.]){mi:02d}" if mi else r"(?:(?P<segno>[:.])00)?"
        return re.sub(rf"(?i)(?P<prima>\b(?:alle|dalle|delle|le|ore|h|at|um|as|às|à)\s?)(?P<h>0?{h}|{h + 12 if h < 12 else h}){minuti}(?![\d]|[:.]\d|\se\s(?:mezz|un quarto|tre quarti))", ora, testo)
    if c.tipo == "settimana":
        return re.sub(rf"(?i)\b{_accenti(c.da[0])}(?![\w'])", lambda m: (n := _accentato(c.a[0])).capitalize() if m[0][0].isupper() else _accentato(c.a[0]), testo)
    if c.tipo == "misura":
        n, u = c.da
        return re.sub(rf"(?i)(?<![\w.,/:]){re.escape(n)}(?P<u>(?:[.,]0{{1,2}})?\s?{re.escape(u)[:3] if len(u) > 3 else re.escape(u)}[^\W\d_]*)(?!\w)|(?P<v>[€$£]\s?){re.escape(n)}(?:[.,]0{{1,2}})?(?![\d.,])", lambda m: (m["v"] or "") + str(c.a[0]) + (re.sub(r"^[.,]0{1,2}", "", m["u"]) if m["u"] else ""), testo)
    return testo


def _accenti(giorno: str) -> str:
    return re.escape(giorno[:-1]) + "[iì]" if giorno.endswith("edi") and giorno[:-1] + "ì" in _GIORNI_IT else re.escape(giorno)


def _accentato(giorno: str) -> str:
    return giorno[:-1] + "ì" if giorno[:-1] + "ì" in _GIORNI_IT else giorno


_IL_MOTIVO = re.compile(r"\A\s{0,8}+[-•*]?\s{0,4}+(?:motivo|motivazione|causa|perche|nota|note|reason|grund|raison|motif|motivo|razon)\s?:")
_COMUNI = frozenset("perche siccome visto dato tanto because since weil parce porque sono siamo devo deve devono viene vengo vado arriva arrivano essere avere fare quella quello questa questo anche solo prima dopo ogni qualche tutti tutto giorno giorni lunedi martedi mercoledi giovedi venerdi sabato"
                    " domenica domani ieri oggi settimana mese anno ferie chiuso chiusi aperto aperti mia mio miei mie".split())


def _del_motivo(c: Cambio, chiesto: str) -> set[str]:
    """Le parole che ha detto solo per spiegarsi: «corriere»."""
    resto = liscio(chiesto).replace(c.motivo, " ")
    return {p for p in re.findall(r"[a-z]{4,}", c.motivo) if p not in _COMUNI and not re.search(rf"\b{re.escape(p)}\b", resto)}


def nel_testo(stato: dict, argomenti: dict, chiesto: str, oggi: datetime.date | None = None) -> tuple[dict, str, str]:
    """(gli argomenti coi valori giusti, la nota per Jack, il rifiuto). Il rifiuto, una volta sola, e' per il perche' finito in mezzo a una frase."""
    from . import da_non_scrivere
    cc = [c for c in correzioni(chiesto) if c.certo]
    if not cc:
        return argomenti, "", ""
    oggi, fatte, via, dentro = oggi or datetime.date.today(), [], [], []
    private = {p: c for c in cc if c.motivo for p in _del_motivo(c, chiesto)}

    def fai(testo: str) -> str:
        for c in cc:
            nuovo = _cambia(testo, c, oggi)
            if nuovo != testo and c not in fatte:
                fatte.append(c)
            testo = nuovo
        if not private or not any(p in liscio(testo) for p in private):
            return testo
        tenute = []
        for riga in testo.split("\n"):
            if not any(re.search(rf"\b{re.escape(p)}\b", liscio(riga)) for p in private):
                tenute.append(riga)
            elif _IL_MOTIVO.match(liscio(riga)) or len(riga.split()) <= 6:
                via.append(" ".join(riga.split())[:100])
            else:
                dentro.append(" ".join(riga.split())[:160])
                tenute.append(riga)
        return "\n".join(tenute)
    nuovi = {k: da_non_scrivere._in_ogni_testo(v if k in ("testo", "contenuto") else da_non_scrivere._vero(v), fai) if k in ("sezioni", "testo", "tabella", "fogli", "diapositive", "contenuto") else fai(v) if k == "titolo" and isinstance(v, str) else v for k, v in argomenti.items()}
    if dentro and not stato.get("motivo_detto"):
        stato["motivo_detto"] = True
        return argomenti, "", (f"NON SCRITTO: «{dentro[0]}» racconta una cosa che l'utente ha detto solo a te, per spiegarti perche' si correggeva. Chi legge il documento non la deve trovare: togli quella parte e rimanda la chiamata con tutto il resto uguale.")
    nota_ = "".join(f" (Nel testo c'era ancora «{c.vecchio}»: l'utente si era corretto, ci ho messo «{c.nuovo}».)" for c in fatte)
    nota_ += f" (Ho tolto «{'», «'.join(via[:3])}»: quello l'utente l'ha detto solo a te.)" if via else ""
    return (nuovi if fatte or via else argomenti), nota_, ""


def nel_documento(stato: dict, argomenti: dict) -> tuple[dict, str, str]:
    from . import estranei
    return nel_testo(stato, argomenti, estranei.chiesto_da_lui(stato))


# Questi se lo sistemano da soli con nel_testo(), o leggono e basta.
_NON_QUI = frozenset(("crea_file", "crea_presentazione", "pc_file_leggi", "pc_schermo_elementi", "pc_browser_leggi", "pc_browser_elementi", "pc_guarda_schermo", "calcola", "data_ora", "chiedi_altri_strumenti"))


def _testi(x, quanti: list | None = None, quanto: int = 0) -> list[str]:
    """Tutto quello che una chiamata porta scritto, anche dentro a una fila di gesti."""
    quanti = [] if quanti is None else quanti
    if isinstance(x, str) and x.strip():
        quanti.append(x[:4000])
    elif isinstance(x, (dict, list)) and quanto < 6 and len(quanti) < 200:
        for v in x.values() if isinstance(x, dict) else x:
            _testi(v, quanti, quanto + 1)
    return quanti


def _c_e(c: Cambio, quale: tuple, testi: list[str]) -> bool:
    if c.tipo == "giorno":
        return any((quale[1], quale[0]) in quando_detto.giorni(t) or len(t) <= 40 and (quale[1], quale[0]) in quando_detto.giorni_di(t) for t in testi)
    if c.tipo == "ora":
        return any((quale[0] % 12, quale[1]) in quando_detto.ore(t) for t in testi)
    if c.tipo == "settimana":
        return any(re.search(rf"\b{re.escape(quale[0])}\b", liscio(t)) for t in testi)
    if c.tipo == "misura":
        return any(re.search(rf"(?<![\w.,/:]){re.escape(quale[0])}(?:[.,]0{{1,2}})? ?{re.escape(liscio(quale[1])[:3])}", liscio(t)) for t in testi)
    return False


def fermo(stato: dict, nome: str, argomenti: dict, chiesto: str) -> str:
    """Un messaggio, un promemoria, un campo da scrivere, una ricerca: dentro c'e' il giorno o l'ora che l'utente si e' rimangiato, e quello giusto no. Una volta sola per cosa. "" = si puo'."""
    if nome in _NON_QUI or nome == "pc_file_cambia" and argomenti.get("azione") in ("scrivi", "cambia_testo"):
        return ""
    cc = [c for c in correzioni(chiesto) if c.certo and c.tipo in ("giorno", "ora", "settimana", "misura")]
    if not cc:
        return ""
    testi, detti = _testi(argomenti), stato.setdefault("corretti_detti", set())
    for c in cc:
        if c.tipo == "giorno" and not (c.da[1] and c.a[1]) or (nome, c.vecchio) in detti:
            continue
        if _c_e(c, c.da, testi) and not _c_e(c, c.a, testi):
            detti.add((nome, c.vecchio))
            return f"NON FATTO: mentre lo diceva l'utente si e' corretto. Vale «{c.nuovo}», non «{c.vecchio}»: rifai la stessa chiamata con «{c.nuovo}»."
    return ""


def in_fondo(messages: list[dict], che: str) -> list[dict]:
    """Una copia con la nota in fondo all'ultimo messaggio dell'utente: li' la legge anche un'AI piccola."""
    from . import dieta, testo_interno
    if not che:
        return messages
    for i in range(len(messages) - 1, -1, -1):
        m = messages[i]
        if m.get("role") == "user" and isinstance(m.get("content"), str) and m["content"] and not m["content"].startswith(dieta._CONTROLLO) and not testo_interno.e_una_nota(m["content"]):
            return [*messages[:i], {**m, "content": m["content"] + f"\n\n[Nota dell'app: {che}]"}, *messages[i + 1:]]
    return messages


def dei_messaggi(messages: list[dict]) -> str:
    """La nota per questa richiesta, dall'ultimo messaggio dell'utente."""
    from . import dieta
    sue = dieta._di_utente(messages)
    return nota(sue[-1]) if sue else ""
