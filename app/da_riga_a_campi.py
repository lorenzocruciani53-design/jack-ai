"""«I lavori di novembre li ho segnati in «appunti novembre»: riportali nel programma»: ogni riga, coi campi gia' riempiti (26/12/2026).

Con un'AI vera: appunti letti, programma davanti, e nel programma sono finiti «spinaci» e «mele», copiati dalle righe che c'erano gia'. Mai «olive», «stallatico», «fave». E la risposta: «Non manca nulla».
Qui la riga e il modulo si mettono insieme senza AI: la data dal giorno e dal titolo, le tendine con la voce che dice la riga («concimata» → Concimazione), il numero con la sua unita', e nel campo che resta
quello che resta della riga («con lo stallatico» → stallatico). Di una tabella: le colonne che si chiamano come i campi.

- nota():      appunti e modulo ci sono tutti e due: le chiamate gia' pronte, una per riga. Se l'AI risponde senza averle fatte le fa l'app (al_posto_suo.py);
- sbagliati(): sta per premere «Aggiungi», e nei campi c'e' qualcosa che quella riga non dice;
- segna():     quale riga e' andata;
- mancano():   prima di rispondere, quelle che non ha messo;
- verita():    se dice lo stesso di averle messe tutte, la nota in fondo.
Le scelte tonde («Ad acqua», «A secco») e le caselle («Urgente») le dice la riga come il resto (26/12/2026: di cinque capi in lavanderia ne aveva messi tre, e «sono state inserite tutte e 5»).
Una riga che non si capisce tutta non si inventa: la chiamata esce coi puntini, e la finisce l'AI. Se sono poche quelle che si capiscono si sta zitti. Solo regole, sta sul server: vale per programmi e siti."""
from __future__ import annotations

import datetime
import json
import re
import unicodedata

from . import come_nel_foglio, conti_giusti, dagli_appunti, dato_rimasto, elenco_visto, estranei, fine_lavoro, nessuno_fuori, numero_detto, pc_pagina, quando_detto
from .quale_riga import liscio

_I = re.IGNORECASE
MASSIME, IN_VISTA = 40, 12   # righe capite in tutto, e chiamate scritte in una volta
_AGGIUNGE = re.compile(r"^(?:aggiung|inseri|registr|nuov|add|insert|new|record|hinzuf|eintrag|erfass|ajout|enregistr|a[nñ]ad|agreg|registr|adicion|inser|salv|save|speicher|guard)\w*", _I)
_NOTE = re.compile(r"\b(?:not[ae]|osservazion\w+|comment\w+|annotazion\w+|remarks?|notes?|bemerkung\w*|observa\w+|remarque\w*|facoltativ\w+|optional|altro)\b")
_ORA = re.compile(r"\b(?:ora|orario|time|uhrzeit|heure|hora)\b")   # «Ore» sono quante: 3 ore
_TELEFONO = re.compile(r"\b(?:tel\w*|cell\w*|phone|mobile|handy|movil|fono)\b")
_POSTA = re.compile(r"\b(?:e-?mail|posta|correo|courriel)\b")
_QUANTI = re.compile(r"\b(?:quantit\w+|q\.?ta|numero|n\.|num|quant[ie]|peso|import\w+|prezzo|costo|totale|somma|pagat[oa]|durata|distanza|pezzi|amount|quantity|qty|number|price|cost|total|weight|duration|menge|anzahl|preis|betrag|cantidad|precio|importe|"
                     r"quantite|prix|montant|quantidade|preco|valor)\b")
# Le unita' che dicono la stessa cosa stanno insieme: «(kg)» nel nome del campo, «chili» negli appunti.
_MISURE = {u: k for k, uu in {"kg": "kg kili chili chilo kilo kilos chilogrammi", "g": "g gr grammi", "q": "q ql quintali quintale", "t": "t ton tonnellate", "l": "l lt litri litro liter litre litros", "hl": "hl ettolitri", "ml": "ml", "m": "m mt metri metro meters",
                              "mq": "mq m2 m²", "ha": "ha ettari ettaro", "km": "km chilometri", "ore": "h ore ora hours hour std stunden horas heures", "min": "min minuti minutes minuten", "eur": "€ eur euro euros", "pz": "pz pezzi pezzo pcs pieces stk",
                              "colli": "colli collo", "sacchi": "sacchi sacco bags", "casse": "casse cassa cassette cassetta", "persone": "persone persona people pers"}.items() for u in uu.split()}
_NUMERO = re.compile(r"(?<![\w.,/:])(€ ?)?(\d{1,3}(?:\.\d{3})+(?:,\d{1,3})?|\d{1,9}(?:[.,]\d{1,3})?)(?![\d/:]|[.,]\d)(?: ?(€|m[2²]|[a-z]{1,12})(?![\w]))?")
_UN_ORA = re.compile(r"(?<![\d:.,])(?:(?:alle|ore|h) ?)?([01]?\d|2[0-3])[:.]([0-5]\d)(?![\d:.,]|\.\d)|\b(?:alle|ore) ([01]?\d|2[0-3])(?![\d:.,/])\b")
_UN_TELEFONO = re.compile(r"(?<![\w+])\+?\d(?:[ ./-]?\d){6,14}(?!\w)")
_UNA_POSTA = re.compile(r"[\w.+-]{1,60}@[\w-]{1,60}(?:\.[\w-]{1,20}){1,4}")
_LEGA = frozenset("""il lo la i gli le l un uno una del dello della dell dei degli delle di d da dal dallo dalla dai dalle con col coi per in nel nello nella nei negli nelle a al allo alla ai agli alle su sul sullo sulla sui e ed o od
the a an of with for on in to and by der die das den dem ein eine einen mit von für und les une des du de avec pour et el los las con para y os as com fatto fatta fatti fatte""".split())
# Quello che cambia in fondo a una parola della stessa famiglia: concimata, concimazione, concime
_FINE = ("azione", "amento", "imento", "atura", "itura", "zione", "ando", "endo", "iamo", "ura", "ato", "ata", "ati", "ate", "ito", "ita", "iti", "ite", "uto", "uta", "uti", "ute", "are", "ere", "ire", "ing", "ion", "ed", "en", "ung", "et", "ada", "ado", "ar", "age",
         "o", "a", "i", "e", "s", "t")
# «quelli di Aldo no», «dal 10 in poi»: quali righe vuole lo decide l'AI, l'app non ne mette da sola
_SOLO_QUESTE = re.compile(r"\b(?:sol[oaie]|soltanto|tranne|eccetto|esclus[oaie]|salvo|a parte|a partire|in poi|da(?:l|ll'|lla)? \d{1,2} (?:al|in)|fino a\w*|only|except|from the|until|nur|au(?:ß|ss)er|sauf|seulement|excepto|menos|exceto)\b", _I)
_SENZA_QUELLE = re.compile(r"\bnon (?:l[aie] |gli |mi )?(?:mett|inseri|riport|registr|aggiung|copi|scriv|segna)\w*", _I)
_ANCHE_QUELLE = re.compile(r"\banche (?:quell\w+ |le |i )?(?:che )?(?:non |annullat|saltat|rimandat)", _I)


def _pulita(riga: str) -> str:
    return unicodedata.normalize("NFC", " ".join(str(riga).replace("’", "'").split()))


def _radici(p: str) -> set[str]:
    return {p[:-len(f)] for f in _FINE if p.endswith(f) and len(p) - len(f) >= 4} | {p}


class _Riga:
    """Una riga degli appunti, con segnato quello che e' gia' andato in un campo."""
    def __init__(self, riga: str):
        self.testo = _pulita(riga)[:400]
        self.piana = liscio(self.testo)
        if len(self.piana) != len(self.testo):
            self.testo = self.piana
        self.presi = [False] * len(self.testo)
        self.caselle: dict[str, bool] = {}

    def prendi(self, da: int, a: int) -> None:
        self.presi[da:a] = [True] * (a - da)

    def libero(self, da: int, a: int) -> bool:
        return not any(self.presi[da:a])

    def trova(self, frase: str) -> list[tuple[int, int]]:
        return [m.span() for m in re.finditer(rf"(?<!\w){re.escape(frase)}(?!\w)", self.piana) if self.libero(*m.span())] if frase else []

    def parole(self) -> list[tuple[str, int, int]]:
        return [(m[0], *m.span()) for m in re.finditer(r"[^\W\d_]{3,}", self.piana) if self.libero(*m.span())]


# ------------------------------------------------------------------ il modulo

def _campi(stato: dict, chi: tuple) -> list[dict]:
    """I campi che si riempiono, nell'ordine in cui si vedono, con le voci delle tendine."""
    elenco, tendine, fuori = (stato.get("elenchi_pc") or {}).get(chi) or {}, (stato.get("scelte_pc") or {}).get(chi) or {}, []
    for n, (tipo, nome, dentro) in sorted(elenco.items()):
        if tipo in dato_rimasto._CAMPI and nome and not dato_rimasto._DI_SERVIZIO.search(nome):
            voci = [v for v in (*(tendine.get(pc_pagina.piano(nome)) or ()), *([dentro] if dentro and tipo == "menu a tendina" else ())) if v]
            fuori.append({"n": n, "tipo": tipo, "nome": nome, "dentro": dentro, "voci": list(dict.fromkeys(voci))})
    gruppo: list[tuple[int, str, str]] = []
    for n, (tipo, nome, dentro) in [*sorted(elenco.items()), (0, ("", "", ""))]:
        if tipo == "scelta" and nome and (not gruppo or n == gruppo[-1][0] + 1):
            gruppo.append((n, nome, dentro))
            continue
        if 2 <= len(gruppo) <= 12:
            fuori.append({"n": gruppo[0][0], "tipo": "scelta", "nome": " / ".join(g[1] for g in gruppo), "dentro": next((g[1] for g in gruppo if g[2] == "scelta"), ""), "voci": [g[1] for g in gruppo]})
        gruppo = [(n, nome, dentro)] if tipo == "scelta" and nome else []
    return fuori


def _caselle(elenco: dict) -> list[str]:
    return [v[1] for v in elenco.values() if v[0] == "casella" and v[1] and not dato_rimasto._DI_SERVIZIO.search(v[1])]


_PER_UN_ALTRO = re.compile(r"\b(?:nuov\w{1,3}|altr\w{1,3}|continua|another|new|next|neu\w{0,3}|weiter\w{0,3}|nouve\w{1,3}|autre|nuev[oa]|otr[oa]|nov[oa]|outr[oa])\b", _I)


def _pulsanti(elenco: dict) -> list[str]:
    """I pulsanti che aggiungono la riga, per primo quello da premere: uno solo, o «Salva e nuovo» con «Salva e chiudi». [] = non si sa."""
    suoi = [v[1] for v in elenco.values() if v[0] == "pulsante" and fine_lavoro._CHIUDE.search(v[1]) and _AGGIUNGE.search(v[1]) and not dato_rimasto._NON_UN_MODULO.search(v[1])]
    aggiungono = [n for n in suoi if not re.match(r"(?i)salv|save|speicher|guard", n)]
    suoi = list(dict.fromkeys(aggiungono or suoi))
    if len(suoi) > 1:
        ancora = [n for n in suoi if _PER_UN_ALTRO.search(n.partition(" ")[2])]
        return [ancora[0], *(n for n in suoi if n != ancora[0])] if len(ancora) == 1 and len({liscio(n).split()[0] for n in suoi}) == 1 else []
    return suoi


# ------------------------------------------------------------------ una riga nei suoi campi

def _la_voce(r: _Riga, voci: list[str]) -> tuple[str, list[tuple[int, int]]] | None:
    """La voce della tendina che dice la riga, una sola: «Vigna grande», «Concimazione» per «concimata», «Piero Gatti» per «(Piero)»."""
    piane = {v: " ".join(liscio(v).split()) for v in voci}
    dette = {v: dove for v, p in piane.items() if (dove := r.trova(p))}
    intere = [v for v in dette if not any(v != w and piane[v] in piane[w] and all(any(a >= c and b <= d for c, d in dette[w]) for a, b in dette[v]) for w in dette)]
    if intere:
        return (intere[0], dette[intere[0]][:1]) if len(intere) == 1 else None
    parole, trovate = r.parole(), {}
    for v, p in piane.items():
        sue = [w for w in re.findall(r"[^\W\d_]{3,}", p) if w not in _LEGA]
        dove = [next(((a, b) for w, a, b in parole if _radici(w) & _radici(s)), None) for s in sue]
        if sue and all(dove):
            trovate[v] = dove
    if not trovate:   # «(Piero)», e la voce e' «Piero Gatti»
        for w, a, b in parole:
            sue = [v for v, p in piane.items() if w in p.split()] if r.testo[a].isupper() else []
            if len(sue) == 1:
                trovate[sue[0]] = [(a, b)]
    return next(iter(trovate.items())) if len(trovate) == 1 else None


def _unita_di(nome: str) -> str:
    piano = liscio(nome)
    dentro = re.findall(r"\(([^)]{1,20})\)", piano) + re.findall(r"[a-z€²]{1,14}", piano)
    return next((_MISURE[x.strip(" .")] for x in dentro if x.strip(" .") in _MISURE and (len(x.strip(" .")) > 1 or f"({x})" in piano)), "")


def _il_numero(r: _Riga, nome: str, soli: bool) -> tuple[str, tuple[int, int]] | None:
    """Il numero della riga che va in quel campo: quello con la stessa unita', o l'unico che c'e'."""
    unita, trovati = _unita_di(nome), []
    for m in _NUMERO.finditer(r.piana):
        if r.libero(m.start(2), m.end(2)):
            sua = "eur" if m[1] else _MISURE.get(m[3] or "", "")
            trovati.append((m[2], sua, (m.start(), m.end() if sua else m.end(2))))
    con = [t for t in trovati if t[1] == unita] if unita else []
    if len(con) == 1:
        return con[0][0], con[0][2]
    if con or not soli or len(trovati) != 1 or unita and trovati[0][1]:   # due numeri coi chili; o negli appunti sono quintali
        return None
    return trovati[0][0], trovati[0][2]


def _resto(r: _Riga) -> list[str]:
    """Quello che nella riga non e' ancora andato da nessuna parte, senza articoli: [«poltiglia bordolese»]."""
    libero = "".join("\x00" if p else c for c, p in zip(r.testo, r.presi))
    fuori = []
    for pezzo in re.split(r"[\x00,;|()\[\]\n→>*•]+|\s[-–—:]+\s|(?<=\w)[.:](?=\s|$)|\s{2,}", libero):
        parole = pezzo.strip(" -–—:.'\"«»").split()
        while parole and liscio(parole[0]).strip("'") in _LEGA:
            parole.pop(0)
        while parole and liscio(parole[-1]).strip("'") in _LEGA:
            parole.pop()
        testo = re.sub(r"^(?:l|un|dell|all|nell|dall|sull|d)'(?=\w)", "", " ".join(parole), flags=_I)
        if re.search(r"[^\W_]{2}", testo):
            fuori.append(testo[:120])
    return fuori


_GIORNO_DENTRO = re.compile(r"(?<!\w)(?:lun(?:edi)?|mar(?:tedi)?|mer(?:coledi)?|gio(?:vedi)?|ven(?:erdi)?|sab(?:ato)?|dom(?:enica)?|mon(?:day)?|tue(?:sday)?|wed(?:nesday)?|thu(?:rsday)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?|"
                            r"(?:mon|diens|donners|frei|sams|sonn)tag|mittwoch|sonnabend|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|lunes|martes|miercoles|jueves|viernes|sabado|domingo)\.?,? {1,2}\d{1,2}(?!\d|[:,.]\d)")


def _la_data(r: _Riga, righe: list[str], i: int, documento: str, oggi) -> tuple[datetime.date | None, bool]:
    giorno, sicuro = dagli_appunti.data_della_riga(righe, i, documento, oggi)
    if not giorno and len(dentro := list(_GIORNO_DENTRO.finditer(r.piana))) == 1:   # «Wanda Corsi: 3 camicie, pronte venerdi' 8»
        da, a = dentro[0].span()
        giorno, sicuro = dagli_appunti.data_della_riga([*righe[:i], r.piana[da:], *righe[i + 1:]], i, documento, oggi)
        if giorno:
            if (d := dagli_appunti._MESE_DOPO.match(r.piana[a:a + 60])) and dagli_appunti.date_campo._che_mese(d["m"]):
                a += d.end()
            elif d := dagli_appunti._BARRA_DOPO.match(r.piana[a:a + 20]):
                a += d.end()
            r.prendi(da, a)
            return giorno, sicuro
    if not giorno:
        return None, False
    if m := dagli_appunti._COMINCIA.match(r.piana):
        fine = m.end("n")
        if (d := dagli_appunti._MESE_DOPO.match(m["dopo"])) and dagli_appunti.date_campo._che_mese(d["m"]):
            fine += d.end()
        elif d := dagli_appunti._BARRA_DOPO.match(m["dopo"]):
            fine += d.end()
        r.prendi(0, fine)
    elif n := re.search(r"(?<![\d/.])\d{1,2}[/.]\d{1,2}[/.]\d{4}(?!\d)|(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)|\b\d{1,2} [a-z]{3,10} \d{4}\b", r.piana):
        r.prendi(*n.span())
    return giorno, sicuro


_FORMATO = re.compile(r"(?<!\w)(?:gg?|dd?|tt?|jj?|mm?)([/.-])(?:gg?|dd?|tt?|jj?|mm?)\1(?:aaaa|yyyy|jjjj|aa|yy)(?!\w)|(?<!\w)(?:aaaa|yyyy)-mm-(?:gg|dd)(?!\w)")


def _col_formato_accanto(campi: list[dict], elenco: dict) -> tuple[tuple[int], str] | None:
    """«Pronto per il», e subito dopo c'e' scritto «(gg/mm/aaaa)»: e' il campo della data. Uno solo, se no non si sa."""
    trovati = {}
    for n, (tipo, nome, _d) in elenco.items():
        if tipo == "testo" and (f := _FORMATO.search(liscio(nome))) and (prima := max((c["n"] for c in campi if n - 2 <= c["n"] < n and c["tipo"] == "campo di testo"), default=0)):
            trovati[prima] = f[0]
    for c in campi:
        if c["tipo"] == "campo di testo" and (f := _FORMATO.search(liscio(c["nome"]))):
            trovati[c["n"]] = f[0]
    return ((next(iter(trovati)),), next(iter(trovati.values()))) if len(trovati) == 1 else None


def _nel_formato(giorno: datetime.date, formato: str) -> str:
    """12 gennaio 2027 in «gg/mm/aaaa», «mm/dd/yyyy», «tt.mm.jjjj»."""
    def pezzo(m: re.Match) -> str:
        p = m[0]
        return f"{giorno.month:02d}" if p[0] == "m" else (f"{giorno.year}" if len(p) == 4 else f"{giorno.year % 100:02d}") if p[0] in "ay" or len(p) == 4 else f"{giorno.day:02d}"
    return re.sub(r"[a-z]+", pezzo, formato)


def _dice_la_casella(r: _Riga, casella: str) -> bool | None:
    """«URGENTE», «urgenti pure questi»: la casella «Urgente» va spuntata; «non urgente» no. None = la riga non ne parla."""
    parole, sue = r.parole(), [w for w in re.findall(r"[^\W\d_]{4,}", liscio(casella)) if w not in _LEGA]
    dove = [next(((a, b) for w, a, b in parole if _radici(w) & _radici(s)), None) for s in sue]
    if not sue or not all(dove):
        return None
    da, a = min(d[0] for d in dove), max(d[1] for d in dove)
    no = re.search(r"(?<!\w)(?:non|no|senza|not|without|nicht|kein\w{0,2}|pas|sans|sin|sem|nao)(?!\w)[^,;.]{0,12}$", r.piana[:da])
    inizio, fine = max(r.piana.rfind(s, 0, da) for s in ",;:(") + 1, min((k for s in ",;)" if (k := r.piana.find(s, a)) >= 0), default=len(r.piana))
    if len(r.piana[inizio:fine].split()) <= 4 and r.libero(inizio, fine):   # «urgenti pure questi» parla solo di quello
        da, a = inizio, fine
    r.prendi(da, a)
    return not no


def _etichette(r: _Riga, nomi: list[str]) -> None:
    """«pronte venerdì 8», e il campo si chiama «Pronto per il»: «pronte» dice quale campo e', non e' un dato."""
    radici = {x for n in nomi for w in re.findall(r"[^\W\d_]{4,}", liscio(n)) for x in _radici(w)}
    for w, a, b in r.parole():
        dopo = next((k for k in range(b, min(len(r.presi), b + 24)) if r.presi[k]), None)
        if dopo is not None and _radici(w) & radici and re.fullmatch(r"[ :]{0,3}(?:(?:per|il|lo|la|le|i|gli|entro|dal|di|the|on|for|by|am|bis|fur|pour|el|para) ){0,3}", r.piana[b:dopo]):
            r.prendi(a, b)


def _riempi(r: _Riga, campi: list[dict], elenco: dict, righe: list[str], i: int, documento: str, oggi) -> tuple[dict[str, str], list[str]]:
    """({campo: che cosa ci va}, [i campi che la riga non dice])."""
    messi, mancano, liberi = {}, [], []
    suo, formato = dagli_appunti._campo_della_data(elenco), ""
    if not suo and (accanto := _col_formato_accanto(campi, elenco)):
        suo, formato = accanto
    data = next((c for c in campi if suo and c["n"] == suo[0]), None)
    giorno, sicuro = _la_data(r, righe, i, documento, oggi)
    if data:
        if giorno and sicuro:
            messi[data["nome"]] = _nel_formato(giorno, formato) if formato and not data["dentro"] else dagli_appunti._come_quella(giorno, data["dentro"] or "", elenco)
        else:
            mancano.append(data["nome"])
    altri = [c for c in campi if c is not data]
    r.caselle = {c: detta for c in _caselle(elenco) if (detta := _dice_la_casella(r, c)) is not None}
    for che, modo in ((_POSTA, _UNA_POSTA), (_ORA, _UN_ORA), (_TELEFONO, _UN_TELEFONO)):
        sue = [c for c in altri if c["tipo"] != "menu a tendina" and che.search(liscio(c["nome"])) and c["nome"] not in messi]
        trovate = [m for m in modo.finditer(r.piana) if r.libero(*m.span())] if len(sue) == 1 else []
        if len(trovate) == 1:
            m = trovate[0]
            messi[sue[0]["nome"]] = f"{int(m[1] or m[3]):02d}:{m[2] or '00'}" if che is _ORA else r.testo[m.start():m.end()]
            r.prendi(*m.span())
        elif sue and che is not _POSTA:
            mancano += [c["nome"] for c in sue]
    for c in [c for c in altri if c["tipo"] == "scelta"]:   # «a secco»: solo se c'e' scritta proprio lei. Se la riga non lo dice resta quella gia' scelta
        dette = {v: dove for v in c["voci"] if len(v) >= 3 and (dove := r.trova(" ".join(liscio(v).split())))}
        dette = {v: d for v, d in dette.items() if not any(v != w and liscio(v) in liscio(w) for w in dette)}
        if len(dette) == 1:
            messi[c["nome"]], dove = next(iter(dette.items()))
            r.prendi(*dove[0])
    altri = [c for c in altri if c["tipo"] != "scelta"]
    for c in [c for c in altri if c["tipo"] == "menu a tendina" and c["voci"]]:
        if voce := _la_voce(r, c["voci"]):
            messi[c["nome"]] = voce[0]
            for dove in voce[1]:
                r.prendi(*dove)
        else:
            mancano.append(c["nome"])
    quanti = [c for c in altri if c["nome"] not in messi and c["nome"] not in mancano and c["tipo"] != "menu a tendina" and (_unita_di(c["nome"]) or _QUANTI.search(liscio(c["nome"])))]
    for c in quanti:
        if numero := _il_numero(r, c["nome"], len(quanti) == 1):
            messi[c["nome"]] = numero[0]
            r.prendi(*numero[1])
        else:
            mancano.append(c["nome"])
    _etichette(r, [c["nome"] for c in campi if c["nome"] in messi])
    liberi = [c for c in altri if c["nome"] not in messi and c["nome"] not in mancano]
    note = [c for c in liberi if _NOTE.search(liscio(c["nome"]))]
    veri, resta = [c for c in liberi if c not in note], _resto(r)
    if len(veri) == 1 and veri[0]["tipo"] != "menu a tendina" and resta and (len(resta) == 1 or len(note) == 1):
        messi[veri[0]["nome"]] = resta[0]
        if resta[1:]:
            messi[note[0]["nome"]] = ", ".join(resta[1:])
    else:
        mancano += [c["nome"] for c in veri]
        if resta and not veri and len(note) == 1:
            messi[note[0]["nome"]] = ", ".join(resta)
        elif resta and not veri and any(len(x) > 3 for x in resta) and not note:   # la riga dice qualcosa che nel modulo non ha posto: lo vede l'AI
            mancano.append("")
    return messi, mancano


# ------------------------------------------------------------------ una tabella: le colonne si chiamano come i campi

def _nome_nudo(nome: str) -> frozenset:
    parole = re.findall(r"[^\W_]{2,}", re.sub(r"\([^)]*\)", " ", liscio(nome)))
    return frozenset([w for w in parole if w not in _LEGA] or parole)   # «Fatto da» e' fatto solo di parole piccole


def _dalla_tabella(testo: str, campi: list[dict], elenco: dict) -> list[dict]:
    fuori: list[dict] = []
    for _foglio, colonne, righe in numero_detto.fogli(testo):
        abbina = {}
        for c in campi:
            sue = [i for i, x in enumerate(colonne) if _nome_nudo(x) and (_nome_nudo(x) == _nome_nudo(c["nome"]) or not _nome_nudo(x) - set(_MISURE) and _unita_di(x) and _unita_di(x) == _unita_di(c["nome"]))]
            if len(sue) == 1 and sue[0] not in abbina.values():
                abbina[c["nome"]] = sue[0]
        for c in campi:
            if c["tipo"] == "scelta" and c["nome"] not in abbina:
                voci = {liscio(v) for v in c["voci"]}
                sue = [i for i in range(len(colonne)) if i not in abbina.values() and righe and sum(i < len(r) and liscio(r[i].strip()) in voci for r in righe) * 5 >= len(righe) * 3]
                if len(sue) == 1:
                    abbina[c["nome"]] = sue[0]
        if len(abbina) < 2 or [c for c in campi if c["nome"] not in abbina and c["tipo"] != "scelta" and not _NOTE.search(liscio(c["nome"]))]:
            continue
        virgola = not any(re.search(r"\|\s{0,3}\d+\.\d{1,2}\s{0,3}(?:\||$)", v[1]) for v in elenco.values())
        for r in righe[:400]:
            messi, mancano = {}, []
            for c in campi:
                x = r[abbina[c["nome"]]].strip() if c["nome"] in abbina else ""
                if x in numero_detto._VUOTA:
                    if c["nome"] in abbina and not _NOTE.search(liscio(c["nome"])):
                        mancano.append(c["nome"])
                    continue
                if m := re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)(?: 00:00:00)?", x):
                    x = dagli_appunti._come_quella(datetime.date(int(m[1]), int(m[2]), int(m[3])), c["dentro"] or "", elenco)
                elif virgola and re.fullmatch(r"\d{1,9}\.\d{1,3}", x):
                    x = x.replace(".", ",")
                if c["voci"]:
                    voce = next((v for v in c["voci"] if liscio(v) == liscio(x)), None) or (_la_voce(_Riga(x), c["voci"]) or ("",))[0]
                    if not voce:
                        mancano.append(c["nome"])
                        continue
                    x = voce
                messi[c["nome"]] = x
            fuori.append({"i": len(fuori), "testo": " | ".join(x for x in r if x not in numero_detto._VUOTA)[:160], "campi": messi, "manca": mancano, "no": bool(dagli_appunti._NON_FATTO.search(liscio(" ".join(r))))})
    return fuori


# ------------------------------------------------------------------ tutte le righe

def _documento(stato: dict, chiesto: str) -> tuple[str, str]:
    """(il documento con quello che va riportato, che cosa c'e' scritto)."""
    letti, suo = stato.get("documenti_letti") or {}, dagli_appunti._senza_tipo(dagli_appunti.fonte(chiesto))
    sue = [(d, t) for d, t in letti.items() if suo and (suo == dagli_appunti._senza_tipo(d) or suo in dagli_appunti._senza_tipo(d))]
    if not suo and dagli_appunti._NEL_PROGRAMMA.search(chiesto[:4000]) and dagli_appunti._ALTROVE.search(chiesto[:4000]):   # «un file sul desktop, si chiama capi di stamattina»: senza virgolette e senza .txt, ma e' il nome di quello che ha letto
        detto = dagli_appunti._piano(chiesto[:4000])
        sue = [(d, t) for d, t in letti.items() if len(n := dagli_appunti._senza_tipo(d)) >= 6 and re.search(rf"(?<!\w){re.escape(n)}(?!\w)", detto)]
        sue = sue if len(sue) == 1 else []
    return sue[-1] if sue else ("", "")


def _davanti(stato: dict) -> tuple | None:
    chi = stato.get("elenco_davanti")
    return chi if chi and (stato.get("elenchi_pc") or {}).get(chi) else None


def leggi(testo: str, documento: str, campi: list[dict], elenco: dict, oggi: datetime.date | None = None) -> list[dict]:
    """[{"i", "testo", "campi", "manca", "no"}]: le righe che vanno nel modulo. [] = non si capisce abbastanza."""
    if len(campi) < 3 or not testo:
        return []
    if tabella := _dalla_tabella(testo, campi, elenco):
        return tabella[:MASSIME] if sum(not r["manca"] for r in tabella) * 2 >= len(tabella) else []
    righe, fuori = str(testo).splitlines()[:400], []
    for i, riga in enumerate(righe):
        if len(riga.strip()) < 8:
            continue
        no = dagli_appunti._NON_FATTO.search(liscio(riga))   # «… 6 kg (Aldo) --> NON FATTO, pioveva»: da li' in poi e' un commento
        messi, mancano = _riempi(una := _Riga(riga[:no.start()] if no and no.start() > 15 else riga), campi, elenco, righe, i, documento, oggi)
        if len(messi) >= 3 and len(messi) * 2 >= sum(c["tipo"] != "scelta" for c in campi):
            fuori.append({"i": i, "testo": " ".join(riga.split())[:160], "campi": messi, "manca": mancano, "no": bool(no), "caselle": una.caselle})
    piene = sum(not r["manca"] for r in fuori)
    return fuori[:MASSIME] if piene and piene * 5 >= len(fuori) * 3 else []


def _solo_quelli(chiesto: str, casella: str) -> bool:
    """«quelli urgenti segnali come urgenti»: quali sono lo dicono le righe. «Segnali tutti urgenti» no."""
    t = liscio(chiesto[:4000])
    radici = [re.escape(w[:5]) for w in re.findall(r"[^\W\d_]{4,}", liscio(casella)) if w not in _LEGA]
    return any(re.search(rf"\b(?:quell[ei]|quei|quegli|chi|se|dove|quando|those|the|ones|if|where|when|die|wenn|ceux|celles|si|los|las|os|as)\b[^.;!?\n]{{0,30}}\b{w}", t)
               and not re.search(rf"\b(?:tutt[iaeo]|all|every\w{{0,4}}|alle|tous|toutes|todos|todas)\b[^.;!?\n]{{0,25}}\b{w}", t) for w in radici)


def righe(stato: dict, chiesto) -> dict | None:
    """Gli appunti e il modulo messi insieme, per la finestra (o la pagina) che ha davanti. None = manca uno dei due, o non si capisce."""
    if not isinstance(chiesto, str) or not (chi := _davanti(stato)):
        return None
    documento, testo = _documento(stato, chiesto)
    elenco = stato["elenchi_pc"][chi]
    campi, bottoni = _campi(stato, chi), _pulsanti(elenco)
    bottone = bottoni[0] if bottoni else ""
    if not documento or not bottone or len(campi) < 3 or len({c["nome"] for c in campi}) != len(campi):
        return None
    firma = (chi, documento, len(testo), bottone, tuple((c["nome"], tuple(sorted(c["voci"]))) for c in campi))
    gia = stato.get("righe_pronte") or {}
    if gia.get("firma") != firma:
        trovate = leggi(testo, documento, campi, elenco)
        if not trovate:
            return None
        caselle = _caselle(elenco)
        dette = [c for c in caselle if any(c in (r.get("caselle") or {}) for r in trovate) and (_solo_quelli(chiesto, c) or not come_nel_foglio._ne_parla(chiesto, come_nel_foglio._nome(c)))]
        for r in trovate:   # «Cambio automatico», quando la riga dice «automatico»
            r["spunte"] = {} if come_nel_foglio._ne_parla(chiesto, frozenset(p for c in caselle for p in come_nel_foglio._nome(c))) else come_nel_foglio.spunte(testo, r["testo"], caselle)
            r["spunte"] = {**{c: bool((r.get("caselle") or {}).get(c)) for c in dette}, **r["spunte"]}
        gia = {"firma": firma, "chi": chi, "documento": documento, "bottone": bottone, "bottoni": {pc_pagina.piano(b) for b in bottoni}, "scelte": {c["nome"] for c in campi if c["tipo"] == "scelta"}, "righe": trovate, "tutta": len(testo) < 5900, "messe": gia.get("messe") if gia.get("documento") == documento and gia.get("messe") else set()}
        stato["righe_pronte"] = gia
    return gia


def _da_mettere(p: dict, chiesto: str) -> list[dict]:
    senza = not _ANCHE_QUELLE.search(chiesto)
    return [r for r in p["righe"] if r["i"] not in p["messe"] and not (r["no"] and senza)]


def _sceglie_lui(chiesto: str) -> bool:
    """Vuole solo alcune righe: quali lo capisce l'AI. «Quelli che non abbiamo fatto non li mettere» invece si sa."""
    t = liscio(chiesto[:4000])
    if _SOLO_QUESTE.search(t) or nessuno_fuori._SOLO_ALCUNI.search(t):
        return True
    return any(not re.search(r"\bnon\b[^.;\n]{0,25}\b(?:fatt|andat|riuscit)|annullat|saltat|rimandat|disdett", t[max(0, t.rfind(".", 0, m.start())):m.start()]) for m in _SENZA_QUELLE.finditer(t))


def chiamata(p: dict, r: dict, campi: list[dict]) -> str:
    """La fila di gesti che mette quella riga: coi nomi e senza numeri, che cambiano a ogni riga aggiunta."""
    passi = []
    for c in campi:
        valore = r["campi"].get(c["nome"])
        if valore is None and c["nome"] in r["manca"]:
            valore = "…"
        if c["tipo"] == "scelta":
            passi += [{"fai": "clicca", "nome": f"scelta: {valore}"}] if valore and valore != "…" else []
        elif valore is not None:
            passi.append({"fai": "scrivi", "nome": f"{c['tipo']}: {c['nome']}", "testo": valore, **({} if c["tipo"] == "menu a tendina" else {"sostituisci": True})})
    passi += [{"fai": "spunta" if si else "togli", "nome": f"casella: {nome}"} for nome, si in (r.get("spunte") or {}).items()]
    passi.append({"fai": "clicca", "nome": f"pulsante: {p['bottone']}"})
    dove = {"dove": "schermo"} if p["chi"][0] == "schermo" else {"dove": "browser", "mano": int(p["chi"][2]) if str(p["chi"][2]).isdigit() else 1}
    return "pc_passi con " + json.dumps({**dove, "passi": passi}, ensure_ascii=False)


def _gia_nell_elenco(elenco: dict, r: dict) -> bool:
    """Nel programma quella riga c'e' gia', tutta uguale, col suo giorno."""
    voluti = {" ".join(liscio(v).split()) for v in r["campi"].values()}
    return any(tipo in ("voce di elenco", "riga", "voce") and "|" in nome and voluti <= {" ".join(liscio(c).split()) for c in nome.split("|")} for tipo, nome, _d in elenco.values())


def _gia_visto(stato: dict, r: dict) -> bool:
    """Lo stesso, in un elenco visto prima di aprire il modulo: li' il nome puo' stare al contrario («Corsi Wanda»), e la data scritta in un altro modo."""
    parole = {w for v in r["campi"].values() if not dato_rimasto._UNA_DATA.fullmatch(v) for w in re.findall(r"[^\W_]+", liscio(v))}
    date = {g for v in r["campi"].values() if dato_rimasto._UNA_DATA.fullmatch(v) for g in quando_detto.giorni(v)}
    for t in (stato.get("letti_pc") or [])[-40:]:
        if not isinstance(t, str) or "inestra «" not in t and not t.startswith("Browser di Jack"):
            continue
        for m in _UNA_VOCE.finditer(t[:40_000]):
            if parole <= set(re.findall(r"[^\W_]+", liscio(m[1]))) and date <= set(quando_detto.giorni(m[1])):
                return True
    return False


_UNA_VOCE = re.compile(r"(?m)^\d{1,4}\. (?:voce di elenco|riga|voce): ([^\n]{8,400})$")


def nota(stato: dict, chiesto) -> str:
    """Appunti letti e modulo davanti: le righe gia' pronte. Una volta per modulo, e poi una dopo l'altra. "" = niente da dire."""
    if not (p := righe(stato, chiesto)):
        return ""
    elenco, campi = stato["elenchi_pc"][p["chi"]], _campi(stato, p["chi"])
    for r in p["righe"]:
        if r["i"] not in p["messe"] and not r["manca"] and (_gia_nell_elenco(elenco, r) or _gia_visto(stato, r)):
            p["messe"].add(r["i"])
            p.setdefault("c_erano", []).append(r["testo"])
    mancano = _da_mettere(p, chiesto)
    if not mancano or p.get("dette") == [r["i"] for r in mancano]:
        return ""
    prima, sceglie = "dette" not in p, _sceglie_lui(chiesto)
    p["dette"] = [r["i"] for r in mancano]
    if not sceglie:
        from . import al_posto_suo   # solo qui: si appoggia a tanti
        al_posto_suo.promessa(stato, [("pc_passi", json.loads(chiamata(p, r, campi)[len("pc_passi con "):])) for r in mancano if not r["manca"]], righe=True)
    corto = re.split(r"[\\/]", p["documento"])[-1]
    if not prima:
        r = mancano[0]
        return f"\n\n(Dall'app: di «{corto}» ne mancano {len(mancano)}. La prossima, «{r['testo']}»: {chiamata(p, r, campi)})"
    no = [r["testo"] for r in p["righe"] if r["no"] and r not in mancano and r["i"] not in p["messe"]]
    return (f"\n\n(Dall'app: le righe di «{corto}» e i campi di questa finestra li ho messi insieme io. " + ("Metti solo quelle che ha chiesto l'utente, " if sceglie else "Falle tutte, una dopo l'altra, ") + "cosi' come sono scritte:\n"
            + "\n".join(f"{k}. «{r['testo']}»: {chiamata(p, r, campi)}" + (f" (al posto dei puntini {'in ' + ', '.join(f'«{x}»' for x in r['manca'] if x) if any(r['manca']) else ''} scrivi quello che dice la riga)" if r["manca"] else "")
                        for k, r in enumerate(mancano[:IN_VISTA], 1))
            + (f"\nPoi le altre {len(mancano) - IN_VISTA}." if len(mancano) > IN_VISTA else "")
            + (f"\nQueste no, c'e' scritto che non sono state fatte: {'; '.join(f'«{x}»' for x in no[:6])}." if no else "") + (f"\nGia' nel programma: {'; '.join(f'«{x}»' for x in p['c_erano'][:6])}." if p.get("c_erano") else "") + ")")


# ------------------------------------------------------------------ prima di «Aggiungi»

def _uguali(a: str, b: str) -> bool:
    x, y = " ".join(liscio(a).split()), " ".join(liscio(b).split())
    if x == y:
        return True
    n, m = conti_giusti.numero(x) if re.fullmatch(r"\d{1,9}(?:[.,]\d{1,3})*", x) else None, conti_giusti.numero(y) if re.fullmatch(r"\d{1,9}(?:[.,]\d{1,3})*", y) else None
    return n is not None and n == m


def _torna(r: dict, valori: dict[str, str]) -> tuple[int, list[str]]:
    """(quanti campi dicono quello che dice la riga, quelli che dicono altro). Un testo piu' lungo o piu' corto con le stesse parole va bene: «olive da olio», «letame» no."""
    bene, male = 0, []
    for campo, suo in r["campi"].items():
        messo = valori.get(campo, "")
        if not messo:
            continue
        stesse = {w[:5] for w in re.findall(r"[^\W\d_]{4,}", liscio(messo))} & {w[:5] for w in re.findall(r"[^\W\d_]{4,}", liscio(suo + " " + r["testo"]))}
        if _uguali(messo, suo) or stesse and not re.fullmatch(r"[\d.,/ -]+", suo):
            bene += 1
        else:
            male.append(campo)
    return bene, male


def _nel_modulo(stato: dict, p: dict) -> dict[str, str]:
    """{campo: che cosa c'e' dentro}: quello che si vede, e quello che ci ha appena scritto."""
    chi = f"b{p['chi'][2] or 1}" if p["chi"][0] == "browser" else "s"
    fuori = {c["nome"]: c["dentro"] for c in _campi(stato, p["chi"]) if c["dentro"]}
    fuori.update({k: v for k, v in ((stato.get("nel_modulo") or {}).get(chi) or {}).items() if v})
    return fuori


def _bottone(stato: dict, a) -> str:
    """Come si chiama quello che sta per premere, anche se ha detto solo il numero."""
    if not isinstance(a, dict):
        return ""
    nome, chi = pc_pagina.nome_pulito(elenco_visto._senza_tipo(a.get("nome"))), _davanti(stato)
    return nome or (stato["elenchi_pc"][chi].get(elenco_visto._intero(a.get("numero"))) or ("", "", ""))[1] if chi else nome


def sbagliati(stato: dict, nome: str, a: dict, chiesto) -> str:
    """Sta per aggiungere una riga che gli appunti non dicono. "" = va bene, o non si sa."""
    if nome not in dagli_appunti._PREME or not isinstance(chiesto, str) or not (p := righe(stato, chiesto)) or pc_pagina.piano(_bottone(stato, a)) not in p["bottoni"]:
        return ""
    valori, campi, detto = _nel_modulo(stato, p), _campi(stato, p["chi"]), liscio(chiesto[:6000])
    date = {c["nome"] for c in campi if dato_rimasto._UNA_DATA.fullmatch(valori.get(c["nome"], "")) or "una data" in c["nome"].lower()}
    dati = {k: v for k, v in valori.items() if k not in date and not _NOTE.search(liscio(k))}
    if len(dati) < 2:
        return ""
    voti = sorted(((*_torna(r, dati), r) for r in p["righe"]), key=lambda v: (-v[0], len(v[1]), v[2]["i"] in p["messe"], v[2]["i"]))
    bene, male, r = voti[0]
    visti = stato.setdefault("righe_fermate", {})
    chiave = tuple(sorted(dati.items()))
    if not male and bene >= sum(k not in p["scelte"] or k in r["campi"] for k in dati):   # e' proprio quella riga
        if r["i"] in p["messe"] and not visti.get(chiave):
            visti[chiave] = 1
            altre = _da_mettere(p, chiesto)
            return f"NON PREMUTO: la riga «{r['testo']}» l'hai gia' messa, cosi' ci sarebbe due volte." + (f" La prossima e' «{altre[0]['testo']}»: {chiamata(p, altre[0], campi)}" if altre else " Le hai messe tutte.")
        if r["no"] and not _ANCHE_QUELLE.search(chiesto) and not visti.get(chiave):
            visti[chiave] = 1
            return f"NON PREMUTO: negli appunti c'e' scritto che questa non e' stata fatta: «{r['testo']}». L'utente vuole solo quelle fatte: vai alla prossima."
        adesso = {v[1]: v[2] == "spuntata" for v in stato["elenchi_pc"][p["chi"]].values() if v[0] == "casella" and v[2] in ("spuntata", "non spuntata")}
        storte = [(k, si) for k, si in (r.get("spunte") or {}).items() if k in adesso and adesso[k] != si]
        if storte and not visti.get(chiave):
            visti[chiave] = 1
            return ("NON PREMUTO: " + "; ".join(f"«{k}» {'va spuntata' if si else 'non va spuntata'}" for k, si in storte[:4]) + f", perche' la riga degli appunti dice «{r['testo']}». Quella giusta: {chiamata(p, r, campi)}")
        return ""
    scritto = liscio((stato.get("documenti_letti") or {}).get(p["documento"]) or "")
    strani = [k for k, v in dati.items() if k not in p["scelte"] and not any(_uguali(v, x["campi"].get(k, "")) for x in p["righe"]) and " ".join(liscio(v).split()) not in detto and not re.search(rf"(?<!\w){re.escape(' '.join(liscio(v).split()))}(?!\w)", scritto)]
    if not strani and not male or visti.get(chiave, 0) >= (4 if len(strani) >= 2 else 1):
        return ""
    visti[chiave] = visti.get(chiave, 0) + 1
    altre = _da_mettere(p, chiesto)
    giusta = r if bene * 2 >= len(dati) and r in altre else altre[0] if altre else None
    if not giusta:
        return "NON PREMUTO: " + ", ".join(f"«{dati[k]}» in «{k}»" for k in (strani or male)[:4]) + " negli appunti non c'e', e le righe degli appunti sono gia' tutte nel programma. Non aggiungere altro: svuota il modulo e rispondi."
    storti = [k for k in dati if k in giusta["campi"] and not _uguali(dati[k], giusta["campi"][k])]
    return ("NON PREMUTO: " + "; ".join(f"in «{k}» c'e' «{dati[k]}», e la riga «{giusta['testo']}» dice «{giusta['campi'][k]}»" if n == 0 else f"in «{k}» c'e' «{dati[k]}» invece di «{giusta['campi'][k]}»" for n, k in enumerate(storti[:5]))
            + f". Non si inventa niente: si mette quello che c'e' negli appunti. La riga giusta e' questa: {chiamata(p, giusta, campi)}")


def segna(stato: dict, valori: dict[str, str] | None, esito: str) -> None:
    """La riga e' partita: quale degli appunti era. «valori» viene da prima()."""
    p = stato.get("righe_pronte")
    if not p or not valori or str(esito).startswith(("Errore", "NON ", "FERMATO", "PAUSA", "L'utente NON")):
        return
    for r in p["righe"]:
        dati = {k: v for k, v in r["campi"].items() if k in valori}
        if r["i"] not in p["messe"] and len(dati) >= min(3, len(r["campi"])) and all(_uguali(valori[k], v) or not _torna(r, {k: valori[k]})[1] for k, v in dati.items()):
            p["messe"].add(r["i"])
            return


def prima(stato: dict, nome: str, a: dict) -> dict[str, str]:
    """Quello che c'e' nel modulo un momento prima di premere «Aggiungi» (dopo, il programma lo svuota). {} = sta facendo altro."""
    p = stato.get("righe_pronte")
    return _nel_modulo(stato, p) if p and nome in dagli_appunti._PREME and p["chi"] == _davanti(stato) and pc_pagina.piano(_bottone(stato, a)) in p["bottoni"] else {}


def gia_messa(stato: dict, a: dict) -> bool | None:
    """Questa fila di gesti e' una riga pronta che nel programma c'e' gia'. None = non e' una riga pronta."""
    p = stato.get("righe_pronte")
    if not p or not isinstance(a, dict) or not isinstance(a.get("passi"), list):
        return None
    scritti = {pc_pagina.nome_pulito(elenco_visto._senza_tipo(x.get("nome"))): str(x.get("testo") or "") for x in a["passi"] if isinstance(x, dict) and x.get("fai") == "scrivi"}
    scelti = {pc_pagina.nome_pulito(elenco_visto._senza_tipo(x.get("nome"))) for x in a["passi"] if isinstance(x, dict) and x.get("fai") == "clicca"}
    r = next((r for r in p["righe"] if {k: v for k, v in r["campi"].items() if k not in p["scelte"]} == scritti and all(r["campi"].get(k, v) in scelti for k, v in r["campi"].items() if k in p["scelte"])), None)
    return None if r is None else r["i"] in p["messe"]


def mancano(stato: dict, risposta, chiesto) -> str:
    """Sta per rispondere, e delle righe pronte ne mancano: le chiamate, che se non le fa l'AI le fa l'app."""
    p = stato.get("righe_pronte")
    if not p or not isinstance(chiesto, str) or _sceglie_lui(chiesto) or not p["tutta"] or p["chi"] not in (stato.get("elenchi_pc") or {}):
        return ""
    restano, detta = _da_mettere(p, chiesto), liscio(risposta)
    restano = [r for r in restano if liscio(r["testo"])[:30] not in detta]
    if not restano:
        return ""
    campi = _campi(stato, p["chi"])
    if len(campi) < 3:   # il modulo l'ha chiuso, o e' andato in un'altra finestra
        if not (restano := _mai_nominate(stato, p, restano)):
            return ""
        return f"di «{re.split(r'[\\/]', p['documento'])[-1]}» queste righe non le hai mai messe, nemmeno il nome:\n" + "\n".join(f"- {r['testo']}" for r in restano[:IN_VISTA]) + "\nRiapri il modulo come hai fatto prima, e mettile una per una."
    from . import al_posto_suo   # solo qui: si appoggia a tanti
    al_posto_suo.promessa(stato, [("pc_passi", json.loads(chiamata(p, r, campi)[len("pc_passi con "):])) for r in restano if not r["manca"]], righe=True)
    corto = re.split(r"[\\/]", p["documento"])[-1]
    return (f"di «{corto}» nel programma mancano ancora {len(restano)} righe" if len(restano) > 1 else f"di «{corto}» nel programma manca ancora una riga") + ":\n" + "\n".join(f"- «{r['testo']}»: {chiamata(p, r, campi)}" for r in restano[:IN_VISTA])


_SCRIVONO = re.compile(r"scrivi|clicca|passi|ognuno|foglio|cambia|incolla|tasti|comando|codice|compila")


def _mai_nominate(stato: dict, p: dict, quali: list[dict]) -> list[dict]:
    """Le righe di cui non ha scritto nemmeno il nome: queste di sicuro non le ha messe."""
    scritti = " ".join(liscio(str(c["function"].get("arguments"))) for x in stato.get("messages") or () if isinstance(x, dict) for c in x.get("tool_calls") or () if isinstance(c, dict) and isinstance(c.get("function"), dict)
                       and _SCRIVONO.search(str(c["function"].get("name"))))
    scritti += " " + " ".join(liscio(str(a)) for n, a, _e in stato.get("fatti_pc") or () if _SCRIVONO.search(str(n)))
    fuori = []
    for r in quali:
        nomi = [v for k, v in r["campi"].items() if k not in p["scelte"] and re.search(r"[^\W\d_]{3}", v)]
        lungo = max(nomi, key=len, default="")
        if lungo and " ".join(liscio(lungo).split()) not in " ".join(scritti.split()):
            fuori.append(r)
    return fuori


def verita(stato: dict, risposta, chiesto) -> str:
    """Glielo si e' detto, e dice lo stesso di averle messe: la nota per l'utente."""
    p = stato.get("righe_pronte")
    if not p or not isinstance(chiesto, str) or not isinstance(risposta, str) or _sceglie_lui(chiesto) or not p["tutta"]:
        return ""
    restano = _mai_nominate(stato, p, _da_mettere(p, chiesto))
    return "Attenzione: nel programma non risultano inserite queste righe: " + "; ".join(f"«{r['testo'][:80]}»" for r in restano[:6]) + "." if restano else ""


def insieme(stato: dict, a: dict) -> list[dict]:
    """L'app sta per mettere una riga pronta: tutte quelle che mancano, una dopo l'altra, senza ripassare dall'AI fra una e l'altra."""
    p = stato.get("righe_pronte")
    if gia_messa(stato, a) is not False or p["chi"] not in stato["elenchi_pc"]:
        return [a]
    campi = _campi(stato, p["chi"])
    return [json.loads(chiamata(p, r, campi)[len("pc_passi con "):]) for r in _da_mettere(p, estranei.intera(stato)) if not r["manca"]][:IN_VISTA] or [a]
