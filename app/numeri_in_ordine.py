"""«Mettendo davanti un numero, 1, 2, 3, in ordine di data»: i numeri li mette il programma, dalle date scritte DENTRO ai documenti (25/12/2026).

Le prenotazioni di un viaggio hanno la data nel testo, non nel nome: un'AI vera le ha numerate a caso, senza averle lette. E l'ordine «per data» del computer e' quello di quando il file e' stato
salvato, che con le prenotazioni non c'entra. Adesso:
- finche' non sono stati letti tutti, il numero non si da': li apre l'app;
- la data giusta di ognuno la sceglie il codice («check-in», «partenza», «dal 3 al 5 agosto»; non «prenotato il», non «cancellazione gratuita fino al»), e con quelle mette i numeri;
- se di uno la data non si capisce lo dice, con quello che c'e' scritto, e lascia decidere.
Vale anche per «in ordine di importo» e «in ordine alfabetico». Le foto restano come prima: la data dello scatto la legge il PC. Solo regole."""
from __future__ import annotations

import datetime
import json
import re

from . import date_campo, dentro_i_documenti, nomi_da_esempio
from .quale_riga import liscio

_I = re.IGNORECASE
_NUMERA = re.compile(r"\bnumer(?:a(?:l[aei]|mi|mel[aei]|re|rl[aei]|ndo\w{0,3})?|ali|ale|o|i|ate|ati|at[ei]|azione|ers?|ieren?|iere)\b|\bnumber(?:s|ed|ing)?\b|\bnummer(?:n|iere?n?|ier)?\b|\bnuméro\w*|\bnúmero\w*|\bnumbers?\b|\b0?1\s?,\s?0?2\s?,\s?0?3\b|\bprogressiv\w+", _I)
_NOMI = re.compile(r"\brinomin|\bnom[ei]\b|\bdavanti\b|\bdavanti a\b|\bprima del nome\b|\bfiles?\b|\bdocument\w*|\brenam|\bnames?\b|\bin front\b|\bprefix|\bumbenenn|\bdateiname|\bvoran|\brenomm|\bdevant\b|\brenombr|\bdelante\b|\brenome|\bna frente\b", _I)
_PER = (
    ("importo", re.compile(r"\b(?:in )?ordine (?:di |d['’])(?:importo|prezzo|costo|spesa)|\bper (?:importo|prezzo|costo)\b|\bdal(?:la|le)? (?:più |piu['’] |meno )(?:car|costos|econom|bass|alt)\w*|\bby (?:amount|price|cost|total)\b|\b(?:cheapest|most expensive|dearest) first\b|nach (?:betrag|preis)|par (?:montant|prix)|por (?:importe|precio|valor|preço)", _I)),
    ("nome", re.compile(r"ordine alfabetic|alfabeticament|in alfabetic|alphabetical|\bby name\b|alphabétique|alphabetisch|orden alfabético|ordem alfabética", _I)),
    ("data", re.compile(r"\b(?:in )?ordine (?:di (?:data|tempo|giorno)|cronologic|temporal)|c[h]?ronolog|\bper (?:data|giorno)\b|\b(?:by|in) date(?: order)?\b|\bdate order\b|\border of (?:the )?dates?\b|\boldest (?:first|to)|\bearliest (?:first|to)|\bnewest (?:first|to)|\blatest first|nach (?:dem )?datum|par (?:ordre de )?date|por (?:orden de )?fecha|"
                        r"por (?:ordem de )?data|\bdal(?:la|le|l['’])? ?(?:\w{3,14} )?(?:più |piu['’] |meno )(?:vecchi|recent|antic|vicin|lontan)\w*|\bdal(?:la)? prim[oa] all['’]ultim[oa]|(?:secondo|in base al?la) (?:la )?data|\bprima quell[aeoi] (?:più |piu['’] )?(?:vecchi|vicin)\w*", _I)),
)
_ALL_INDIETRO = re.compile(r"\bdal(?:la|le|l['’])? ?(?:\w{3,14} )?(?:più |piu['’] )(?:recent|nuov|car|costos|alt|lontan)\w*|\bdal(?:la|le)? meno (?:vecchi|econom)\w*|\bdecrescent|\bdescending\b|\b(?:newest|latest|most recent|most expensive|dearest) (?:first|to)|absteigend|décroissant|descendente|\bal contrario\b", _I)
_IMMAGINI = frozenset("jpg jpeg png heic heif gif bmp tif tiff webp raw cr2 nef arw dng mp4 mov avi mkv wmv webm m4v 3gp mp3 wav m4a flac ogg aac".split())

_FOTO = frozenset("jpg jpeg png heic heif tif tiff webp".split())

_MESE = r"[^\W\d_]{3,12}"
_UNA_DATA = re.compile(rf"(?<![\d./:-])(?:(?P<a1>20\d\d)[-/.](?P<m1>\d{{1,2}})[-/.](?P<g1>\d{{1,2}})(?!\d)|(?P<g2>[0-3]?\d)[/.-](?P<m2>[01]?\d)[/.-](?P<a2>20\d\d|\d\d)(?![\d])|"
                       rf"(?P<g3>[0-3]?\d)(?:°|º|er|st|nd|rd|th|\.)?(?:\s?(?:-|–|—|al|to|bis|au|e)\s?(?P<fino>[0-3]?\d)(?:°|º|st|nd|rd|th|\.)?)?\s{{1,2}}(?:di |de |of )?(?P<n3>{_MESE})\.?,?(?:\s{{1,2}}(?:del |de |di )?(?P<a3>20\d\d)(?!\d))?)", _I)
_ALL_INGLESE = re.compile(rf"(?<![^\W\d_])(?P<n3>{_MESE})\.?\s{{1,2}}(?P<g3>[0-3]?\d)(?:st|nd|rd|th)?(?![\d:.]\d|\d)(?:,?\s{{1,2}}(?P<a3>20\d\d)(?!\d))?", _I)   # «August 2, 2027»: dopo, se no «Partenza 28 dicembre» sarebbe «Partenza 28»
_NON_CONTA = re.compile(r"\b(?:prenotat[oaie]|prenotazione (?:del|effettuata|fatta|ricevuta|confermata il)|data (?:di |della )?(?:prenotazione|emissione|stampa|acquisto|ordine)|emess[oaie]|emission\w*|stampat\w*|ordinat[oaie]|acquistat\w*|pagat[oaie]|saldat[oaie]|pagament\w*|(?:da )?pagare|saldo|acconto|caparra|scad\w*|"
                        r"ricevut[oa] il|sent\b|gesendet|envoyé|enviad[oa]|cancellazion\w*|cancellabil\w*|annulla\w*|disdett\w*|disdir\w*|rimbors\w*|nat[oa] (?:il|a)|nascita|valid\w* fino|entro\b|conferma (?:del|inviata)|inviat[oaie]|booked on|booking date|issued?|printed|purchased?|order(?:ed)? (?:on|date)|paid|payment|due\b|deposit|cancel\w*|refund\w*|"
                        r"birth|born|expir\w*|gebucht|ausgestellt|zahl\w*|storn\w*|geburt\w*|réservé le|émis|payé|paiement|annul\w*|naissance|reservado el|emitid\w*|pagad\w*|cancelac\w*|nacimiento)\b", _I)
_E_LEI = re.compile(r"\b(?:check[ -]?in|arriv\w*|dal\b|dalle\b|inizi\w*|ingress\w*|entrata|entry|einfahrt|entrée|entrada|andata|ritiro|presa in consegna|data (?:del|della|di) (?:viaggio|partenza|arrivo|evento|visita|volo|spettacolo|concerto|servizio|soggiorno|fattura|documento|verbale|riunione)|"
                    r"arrival|from\b|start\w*|outbound|pick[ -]?up|departure date|travel date|date of (?:travel|visit|service)|invoice date|anreise|ankunft|hinflug|hinfahrt|abholung|beginn|vom\b|arrivée|aller\b|départ|du\b|llegada|ida\b|recogida|desde|chegada|entrada|retirada)", _I)
_LA_DATA = re.compile(r"\b(?:data|date|datum|fecha|giorno|quando|when|on|day|tag|jour|d[ií]a)\b", _I)   # «Data: 3 agosto»: vale se non c'e' un «check-in» (in cima a una mail e' il giorno in cui l'hanno mandata)
_PARTE = re.compile(r"\b(?:partenza|parte\b|volo|treno|traghetto|autobus|pullman|departs?|departure|flight|train|ferry|bus|abflug|abfahrt|zug|fähre|vol\b|bateau|salida|vuelo|tren|partida|voo)", _I)
_FINE = re.compile(r"\b(?:check[ -]?out|uscita|exit\b|ausfahrt|sortie|sa[ií]da|ritorn\w*|riconsegn\w*|fine\b|rientr\w*|al\b|fino al?|return\w*|drop[ -]?off|end\b|until|till|to\b|abreise|rückflug|rückfahrt|rückgabe|bis\b|ende\b|retour|jusqu\w*|vuelta|devoluci\w*|hasta|regreso|volta\b|devolu\w*|até)", _I)
_SOLDI = re.compile(r"(?:€|\beuro?\b|\beur\b|\$|£)\s{0,2}(?P<a>\d{1,3}(?:[.,' ]\d{3})*(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?)(?!\d)|(?<![\d.,])(?P<b>\d{1,3}(?:[.,']\d{3})+(?:[.,]\d{1,2})?|\d{1,7}(?:[.,]\d{1,2})?)\s{0,2}(?:€|\beuro\b|\beur\b|\$|£)", _I)
_TOTALE = re.compile(r"\b(?:total[ei]?\w*|da pagare|importo|dovuto|a saldo|amount due|amount|grand total|gesamt\w*|summe|betrag|montant|à payer|importe|valor)\b", _I)
_DAVANTI = re.compile(r"^\s*(?P<n>\d{1,3})(?P<s>\s?[-–_.)]\s?|\s{1,2})(?=\S)")


_ALTRO_CHE_FILE = re.compile(r"\brig(?:a|he)\b|\bfogli?o?\b|\bcolonn[ae]\b|\btabell[ae]\b|\bcapitol[io]\b|\belenc(?:o|hi)\b|\blist[ae]?s?\b|\bpagin[ae]\b|\brows?\b|\b(?:spread)?sheets?\b|\bcolumns?\b|\btables?\b|\bchapters?\b|\bpages?\b", _I)


def vuole(chiesto) -> dict | None:
    """{"per": "data" | "importo" | "nome", "giu": all'indietro}. None = non ha chiesto dei numeri in ordine davanti ai nomi."""
    c = str(chiesto or "")[:6000]
    for frase in re.split(r"[.;!?\n](?=\s|$)", c):
        if _NUMERA.search(frase) and (_NOMI.search(c) or not _ALTRO_CHE_FILE.search(c)):   # «le prenotazioni: numerale in ordine di data»
            for per, come in _PER:
                if come.search(frase):
                    return {"per": per, "giu": bool(_ALL_INDIETRO.search(frase))}
    return None


def _corto(f: str) -> str:
    return re.split(r"[\\/]", str(f))[-1].strip()


def _tipo(f: str) -> str:
    return _corto(f).rpartition(".")[2].lower()


def _file(a: dict) -> list[str]:
    f = a.get("file")
    return [str(x) for x in ([f] if isinstance(f, str) else f or []) if str(x).strip()]


def serve(a: dict, chiesto) -> dict | None:
    """Questa «rinomina» deve dare dei numeri in ordine, a dei documenti: le foto le mette in fila il PC, con la data dello scatto."""
    v = vuole(chiesto)
    file = [f for f in _file(a) if not any(c in f for c in "*?")]
    if not v or file and all(_tipo(f) in _IMMAGINI for f in file):
        return None
    nomi = [str(n) for n in (a["nomi"] if isinstance(a.get("nomi"), list) else [a["nomi"]] if a.get("nomi") else [])]
    if nomi and not any(_DAVANTI.match(n) for n in nomi) and not _modello(nomi, [_corto(f) for f in file]):   # sta rinominando un'altra cosa: inutile leggere tutto
        return None
    return v


# ---- la data giusta di un documento

def _date(riga: str, oggi: datetime.date) -> list[tuple[int, datetime.date, bool]]:
    """[(dove comincia, giorno, e' la fine di un periodo)] di una riga: di «3-5 agosto» il primo e l'ultimo."""
    fuori, riga = [], riga[:400]
    trovate = list(_UNA_DATA.finditer(riga))
    for m in trovate:
        riga = riga[:m.start()] + "\0" * len(m[0]) + riga[m.end():]
    for m in sorted([*trovate, *_ALL_INGLESE.finditer(riga)], key=lambda m: m.start()):
        d = {k: "" for k in ("a1", "a2", "m1", "m2", "g1", "g2", "fino")} | m.groupdict()
        anno = next((int(d[k]) for k in ("a1", "a2", "a3") if d[k]), 0)
        anno = anno + 2000 if 0 < anno < 100 else anno
        mese = int(d["m1"] or d["m2"]) if d["m1"] or d["m2"] else date_campo._che_mese(date_campo._piano(d["n3"]))
        giorni = [int(x) for x in (d["g1"] or d["g2"] or d["g3"], d["fino"]) if x]
        for n, g in enumerate(giorni):
            quale = date_campo._data(anno or oggi.year, mese, g) if mese else None
            if quale and not anno and quale < oggi - datetime.timedelta(days=60):   # «3 gennaio», scritto a dicembre: e' quello che viene
                quale = date_campo._data(oggi.year + 1, mese, g) or quale
            if quale:
                fuori.append((m.start() + n, quale, n > 0))
    return fuori


def data_di(testo: str, oggi: datetime.date | None = None) -> tuple[datetime.date | None, list[datetime.date]]:
    """(la data che conta, tutte quelle che potrebbero contare). None = ce n'e' piu' d'una e non si sa quale."""
    oggi, forti, dette, normali, altre = oggi or datetime.date.today(), [], [], [], []
    for riga in str(testo or "").splitlines()[:400]:
        trovate = _date(riga, oggi)
        for i, (da, g, fine) in enumerate(trovate):
            prima = riga[(trovate[i - 1][0] + 4 if i else 0):da]
            vicino = prima[-60:]
            if _NON_CONTA.search(vicino) or not i and _NON_CONTA.search(riga[:da]):
                altre.append(g)
            elif fine or _FINE.search(vicino) and not _E_LEI.search(vicino):
                normali.append((g, True))
            elif _E_LEI.search(vicino) or _PARTE.search(vicino):
                forti.append(g)
            elif _LA_DATA.search(vicino):
                dette.append(g)
            else:
                normali.append((g, False))
    if forti or len({*dette}) == 1:
        return min(forti or dette), sorted({*(forti or dette)})
    normali += [(g, False) for g in dette]
    libere = sorted({g for g, fine in normali if not fine})
    if libere:
        return (libere[0] if len(libere) == 1 or len(libere) == 2 and any(fine for _g, fine in normali) else None), libere
    resto = sorted({g for g, _f in normali} or {*altre})
    return (resto[0] if len(resto) == 1 else None), resto


_UN_ORA = re.compile(r"(?<![\d.,:/€-])([01]?\d|2[0-3])[:.h]([0-5]\d)(?![\d%]|[.,:/]\d| ?(?:euro|€|kg|km|eur)\b)|\b(?:ore|alle|dalle|um|at|à|a las|às) ([01]?\d|2[0-3])\b(?![.,:/]\d)", _I)


def ora_di(testo: str, giorno: datetime.date, oggi: datetime.date | None = None) -> tuple[int, int] | None:
    """L'ora di quel giorno: accanto alla data, o nelle due righe sotto. «14 marzo, ore 8:30» viene prima di «14 marzo, dalle ore 15:00» (26/12/2026)."""
    oggi, righe = oggi or datetime.date.today(), str(testo or "").splitlines()[:400]
    for i, riga in enumerate(righe):
        for da, g, _fine in _date(riga, oggi):
            if g != giorno or _NON_CONTA.search(riga[:da]):
                continue
            for dopo in (riga[da:400], *(r[:200] for r in righe[i + 1:i + 3])):
                if dopo != riga[da:400] and _date(dopo, oggi):   # li' comincia un altro giorno
                    break
                if m := _UN_ORA.search(re.sub(r"\d{1,4}[/.-]\d{1,2}[/.-]\d{2,4}", " ", dopo)):
                    return int(m[1] or m[3]), int(m[2] or 0)
    return None


def _valore(cifra: str) -> float:
    c = re.sub(r"[ ']", "", cifra)
    m = re.search(r"[.,](\d{1,2})$", c)
    intero = re.sub(r"[.,]", "", c[:m.start()] if m else c)
    return float(f"{intero or 0}.{m[1]}" if m else intero or 0)


def importo_di(testo: str) -> tuple[float | None, list[float]]:
    """(il totale, tutti gli importi)."""
    totali, tutti = [], []
    for riga in str(testo or "").splitlines()[:600]:
        qui = [_valore(m["a"] or m["b"]) for m in _SOLDI.finditer(riga[:400])]
        tutti += qui
        if qui and _TOTALE.search(riga):
            totali.append(qui[-1])
    diversi = sorted(set(totali or tutti))
    return (diversi[0] if len(diversi) == 1 else max(totali) if totali else None), diversi


# ---- la chiamata

def _naturale(nome: str) -> list:
    return [(0, int(x), "") if x.isdigit() else (1, 0, x) for x in re.findall(r"\d+|\D+", liscio(nome))]


def dove(stato: dict, a: dict) -> str:
    """La cartella da guardare tutta: un numero in ordine non si da' a uno alla volta."""
    return nomi_da_esempio.cartella(a) or ""


def di_questi(testo_elenco: str, a: dict) -> list[str]:
    """I documenti fra cui mettere in ordine: quelli della cartella, o quelli della chiamata se la cartella e' una dove c'e' di tutto."""
    _cartella, file = nomi_da_esempio.nell_elenco(str(testo_elenco or ""))
    detti = [_corto(f) for f in _file(a) if not any(c in f for c in "*?")]
    documenti = [f for f in file if _tipo(f) in dentro_i_documenti._LEGGIBILI or f in detti]
    di_tutto = liscio(str(_cartella)) in ("desktop", "download", "documenti", "immagini", "documents", "downloads")
    foto = [f for f in file if _tipo(f) in _FOTO and f not in detti]
    if documenti and len(foto) <= max(2, len(documenti) // 2):   # la prenotazione fotografata, in mezzo alle altre: se l'AI se la dimentica i numeri sono sbagliati
        documenti += foto
    return detti if detti and (di_tutto or not documenti) else list(dict.fromkeys([*detti, *documenti]))


def da_leggere(stato: dict, v: dict, file: list[str], chiesto="") -> list[str]:
    """Anche la prenotazione fotografata, se sono poche: «numera le foto della gita» invece la data ce l'ha nel file, non scritta sopra."""
    leggo = dentro_i_documenti.le_foto(stato, chiesto, file)
    return [] if v["per"] == "nome" else [f for f in file if dentro_i_documenti.leggibile(f, leggo) and not dentro_i_documenti.letto(stato, f)][:36]


def _bella(x) -> str:
    return x.strftime("%d/%m/%Y") if isinstance(x, datetime.date) else f"{x:.2f} euro".replace(".", ",")


def sistema(stato: dict, a: dict, v: dict, file: list[str], chiesto="") -> tuple[dict, str, str]:
    """(la chiamata coi numeri giusti, che cosa si e' fatto, il rifiuto). file: tutti quelli fra cui mettere in ordine, gia' letti."""
    detti, proposti = [_corto(f) for f in _file(a)], a.get("nomi") if isinstance(a.get("nomi"), list) else [a["nomi"]] if a.get("nomi") else []
    modello = _modello([str(n) for n in proposti], detti)   # «Prenotazione {n}», «Prenotazione 1», «Prenotazione 2»: il numero e' in fondo, l'ordine e' lo stesso
    suoi = dict(zip(detti, map(str, proposti))) if len(detti) == len(proposti) and not modello else {}
    if proposti and not suoi and not modello:
        return a, "", ""
    if suoi and not any(_DAVANTI.match(n) and _DAVANTI.match(n)["n"] != (_DAVANTI.match(f) or {"n": ""})["n"] for f, n in suoi.items()):   # non sta mettendo numeri: rinomina e basta
        return a, "", ""
    vecchia = len(file) > 1 and all(_DAVANTI.match(f) for f in file)   # «1 volo», «2 casa»: li aveva gia' numerati, e quei numeri non sono dei nomi
    if v["per"] == "nome":
        chiari, dubbi = {f: _naturale(_senza(f, vecchia)) for f in file if _tipo(f) not in _FOTO or f in detti}, {}
    else:
        chiari, dubbi, senza = {}, {}, []
        for f in file:
            testo = dentro_i_documenti._di(stato, f)
            quale, tutte = (data_di if v["per"] == "data" else importo_di)(testo or "")
            if quale is not None:
                chiari[f] = quale
            elif testo is not None and not tutte and f not in detti:   # «lista valigie.txt»: non e' una prenotazione, e l'AI non l'ha nominata
                senza.append(f)
            else:
                dubbi[f] = tutte if testo is not None else None
        if not chiari:   # dentro non c'e' scritta nessuna data: come prima, quella del file
            return a, "", "" if not any(dubbi.values()) or _gia(stato, a) else _non_si_capisce(v, chiari, dubbi)
    scelti, persi = "", []
    if dubbi:
        numeri = {f: int(m["n"]) for f, n in suoi.items() if (m := _DAVANTI.match(n)) and f in chiari}
        ordine = sorted(numeri, key=numeri.get)
        storti = [f"«{x}» ({_bella(chiari[x])}) prima di «{y}» ({_bella(chiari[y])})" for x, y in zip(ordine, ordine[1:]) if (chiari[x] > chiari[y]) != v["giu"] and chiari[x] != chiari[y]]
        gia = _gia(stato, a)
        if (gia or all(x is None and _guardata(stato, f) for f, x in dubbi.items())) and not storti and (numeri or proposti):   # gliel'abbiamo detto (o la foto l'ha gia' guardata), e adesso ha deciso: l'ordine di quelli chiari torna
            return {k: x for k, x in a.items() if k != "ordina"}, "", ""
        con_date, persi = {f: x for f, x in dubbi.items() if x and v["per"] == "data"}, [f for f, x in dubbi.items() if not x or v["per"] != "data"]
        if persi and not (gia and storti):   # di uno non c'e' niente da mettere in fila: lo decide lei, una volta. Se insiste coi numeri sbagliati (26/12/2026: sei volte di fila) si mettono a posto gli altri
            return a, "", _non_si_capisce(v, chiari, dubbi) + (f" Nei tuoi numeri e' sbagliato: {'; '.join(storti[:4])}." if storti else "")
        chiari |= {f: min(x) for f, x in con_date.items()}   # «ingresso il 14, uscita il 18»: comincia il 14, e lo si dice
        scelti = "".join(f" Di «{f}» le date sono {len(x)} ({', '.join(map(_bella, x[:4]))}): ho preso la prima. Dillo all'utente." for f, x in list(con_date.items())[:4])
    chiave = {f: (x, _naturale(_senza(f, vecchia))) for f, x in chiari.items()}
    if v["per"] == "data":   # lo stesso giorno: prima quello delle 8:30, se di tutti si sa l'ora
        ore = {f: ora_di(dentro_i_documenti._di(stato, f) or "", x) for f, x in chiari.items()}
        chiave = {f: (x, ore[f] if all(ore[g] for g, y in chiari.items() if y == x) else (0, 0), _naturale(_senza(f, vecchia))) for f, x in chiari.items()}
    fila = sorted(chiari, key=chiave.get, reverse=v["giu"])
    for f in sorted(persi, key=lambda f: int((_DAVANTI.match(suoi.get(f, "")) or {"n": 999})["n"])):   # quelli senza data: dopo chi li precedeva nei numeri dell'AI
        n_suo = int((_DAVANTI.match(suoi.get(f, "")) or {"n": 999})["n"])
        prima = [i for i, g in enumerate(fila) if (m := _DAVANTI.match(suoi.get(g, ""))) and int(m["n"]) < n_suo]
        fila.insert(max(prima) + 1 if prima else 0 if n_suo < 999 else len(fila), f)
    if len(fila) < 2:
        return a, "", ""
    come = _come(suoi, chiesto, len(fila))
    nuovi = [modello.replace("{n}", str(n)) if modello and modello.strip() != "{n}" else come.format(n=n) + _resto(f, suoi.get(f, ""), vecchia) for n, f in enumerate(fila, 1)]
    if suoi and [suoi.get(f) for f in fila] == nuovi or suoi and len(suoi) == len(fila) and all(_uguali(suoi.get(f, ""), n, f) for f, n in zip(fila, nuovi)):
        return {k: x for k, x in a.items() if k != "ordina"}, "", ""
    nuova = {**{k: x for k, x in a.items() if k != "ordina"}, "cartella": nomi_da_esempio.cartella(a) or a.get("cartella"), "file": fila, "nomi": nuovi}
    perche = "in ordine alfabetico" if v["per"] == "nome" else ("nell'ordine delle date" if v["per"] == "data" else "nell'ordine degli importi") + " scritti dentro: ".replace("scritti", "scritte" if v["per"] == "data" else "scritti") + ", ".join(
        f"«{n}» {_bella(chiari[f]) if f in chiari else 'senza data: messo dove l’avevi messo tu'}" for n, f in zip(nuovi[:20], fila))
    lasciati = [] if v["per"] == "nome" else senza
    return nuova, f" (I numeri li ha messi l'app, {perche}.{scelti}" + (f" Senza niente di scritto da mettere in fila, e lasciati com'erano: {', '.join(f'«{f}»' for f in lasciati[:8])}." if lasciati else "") + " Nella risposta usa questi.)", ""


def chiamata(cartella: str) -> dict:
    """Quella che farebbe chi vuole solo un numero davanti a ogni nome: i nomi e i numeri li mette «sistema»."""
    return {"azione": "rinomina", "cartella": cartella, "file": ["*"], "nomi": ["{n}"]}


def pronta(a: dict, prima: dict, detto: str, no: str) -> str:
    """Sotto l'elenco della cartella: la chiamata gia' coi numeri giusti, o quello che manca per farla. "" = niente da dire."""
    if no:
        return "\n\nPER NUMERARLI: " + no.partition(": ")[2]
    if a is prima or not isinstance(a.get("nomi"), list) or len(a["nomi"]) < 2:
        return ""
    return (f"\n\nNUMERATI DALL'APP.{detto} Se dentro va bene, falla cosi' com'e' (se l'utente vuole anche nomi piu' chiari cambia solo le parole, i numeri no):\npc_file_cambia "
            + json.dumps(a, ensure_ascii=False))


def _modello(proposti: list[str], detti: list[str]) -> str:
    if len(proposti) == 1 and "{n}" in proposti[0]:
        return proposti[0]
    fatti = [re.fullmatch(r"(\D*?)(\d{1,3})(\D*)", re.sub(r"\.[A-Za-z]\w{1,4}$", "", n.strip())) for n in proposti]
    if len(proposti) < 2 or not all(fatti) or len({(m[1], m[3]) for m in fatti}) > 1 or not (fatti[0][1] + fatti[0][3]).strip(" -_.)"):
        return ""
    return f"{fatti[0][1]}{{n}}{fatti[0][3]}"


def _senza(f: str, vecchia: bool = False) -> str:
    """Il nome senza il numero d'ordine che aveva gia'; «7 note per anna» il suo 7 lo tiene."""
    return _DAVANTI.sub("", _corto(f), count=1) if _DAVANTI.match(_corto(f)) and (vecchia or not re.match(r"\s*\d{1,3}\s\D", _corto(f))) else _corto(f)


def _resto(f: str, suo: str, vecchia: bool = False) -> str:
    """Il nome dopo il numero: quello proposto dall'AI se ne ha dato uno, se no quello che aveva."""
    resto = _DAVANTI.sub("", suo, count=1).strip() if suo and _DAVANTI.match(suo) else suo.strip()
    if not resto:
        return _senza(f, vecchia)
    return resto if _tipo(resto) == _tipo(f) else f"{resto}.{_corto(f).rpartition('.')[2]}" if "." in _corto(f) else resto


def _come(suoi: dict, chiesto, quanti: int) -> str:
    """Come li scrive: «1 volo», «01_volo», «01 - volo». Quello dell'AI, che di solito ripete quello dell'utente."""
    segni = [m["s"] for n in suoi.values() if (m := _DAVANTI.match(n))]
    segno = max(set(segni), key=segni.count) if segni else " "
    due = quanti > 9 and not re.search(r"(?<!\d)1\s?,\s?2\s?,\s?3\b", str(chiesto or "")) or bool(re.search(r"(?<!\d)01\b", str(chiesto or ""))) or any((m := _DAVANTI.match(n)) and m["n"].startswith("0") for n in suoi.values())
    return ("{n:02d}" if due else "{n}") + segno


def _uguali(suo: str, nostro: str, f: str) -> bool:
    togli = lambda x: re.sub(r"\.\w{1,5}$", "", x) if _tipo(x) == _tipo(f) else x  # noqa: E731
    return liscio(togli(suo)) == liscio(togli(nostro))


def _guardata(stato: dict, f: str) -> bool:
    """La foto l'ha aperta sullo schermo: che data c'e' scritto lo sa lui."""
    return any(nome == "pc_apri" and liscio(_corto(f)) in liscio(detti) for nome, detti, _esito in stato.get("fatti_pc") or ())


def _gia(stato: dict, a: dict) -> bool:
    """Gli si e' gia' detto che di qualcuno la data non si capisce: adesso decide lui."""
    prima = stato.get("ordine_detto")
    stato["ordine_detto"] = True
    return bool(prima)


def _non_si_capisce(v: dict, chiari: dict, dubbi: dict) -> str:
    cosa = "la data" if v["per"] == "data" else "l'importo"
    righe = [f"- «{f}»: " + ("non si legge da qui (una foto o una scansione): aprila con pc_apri e guardala con pc_leggi_schermo" if tutte is None else f"non c'e' scritta {cosa}" if not tutte else "ce n'e' piu' d'una, " + ", ".join(map(_bella, tutte[:6])))
             for f, tutte in list(dubbi.items())[:12]]
    return (f"NON RINOMINATO: per metterli in ordine serve {cosa} scritta dentro, e di questi non si capisce qual e':\n" + "\n".join(righe)
            + (f"\nGli altri, gia' in ordine: {', '.join(f'«{f}» {_bella(chiari[f])}' for f in sorted(chiari, key=chiari.get, reverse=v['giu'])[:20])}." if chiari else "")
            + "\nDecidi tu dove vanno (se non si puo' sapere chiedilo all'utente), poi rifai «rinomina» in una volta sola, con tutti i file e il numero davanti a ognuno.")
