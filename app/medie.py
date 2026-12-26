"""Medie, valori piu' alti e piu' bassi, «quante volte sopra 140»: di una tabella letta li fa il programma, non un'AI (25/12/2026).

Provando Jack con un'AI vera: «la media della mia pressione di dicembre, la massima e la minima, e quante volte la massima e' andata sopra 140». Il documento giusto l'aveva letto; di sedici misure ha
detto 135 invece di 134, contando anche quella con scritto «non vale», e sette volte sopra 140 invece di tre.
- nota(): i conti gia' fatti sulle righe che ha chiesto (il mese, la settimana, «di matematica»), da mettere sotto al testo letto;
- a_mente(): sta per rispondere con un altro numero (fine_lavoro.py lo rimanda a rifarlo);
- verita(): se lo ridice, il numero giusto lo mette il codice.
Una tabella di Word, un foglio Excel, un CSV, o un elenco scritto a mano («4/12 142/86 mal di testa»). Solo regole, niente AI. Sta sul server: vale per ogni computer.

Un numero sbagliato dato per certo e' peggio di nessun numero (26/12/2026): si parla solo quando la domanda e' capita per intero (la legge quale_media.py) e la tabella anche. In tutti gli altri casi nota() da' "", e i
conti li fa l'AI col documento davanti."""
from __future__ import annotations

import collections
import datetime
import re
from decimal import ROUND_HALF_UP, Decimal

from . import chi_parla, conta_righe, conti_detti, conti_giusti, date_campo, del_gruppo, quale_media, somme
from .quale_riga import liscio

_I = re.IGNORECASE
_RIGHE, _COLONNE = 20_000, 6

# ---- che cosa vuole sapere

_IN_TUTTO = re.compile(r"\bin tutto\b|\btotal\w*|\bsomm[aei]\w{0,4}\b|\bcomplessiv\w*|\bquanto (?:ho|abbiamo|hanno|ha|avro|dev\w+) (?:speso|incassato|pagato|guadagnato|preso|spend\w*|pag\w*)\b|\bhow much\b|\bsum\b|\bsumme\b|\binsgesamt\b|\bau total\b|\ben total\b|\bsuma\b|\bsoma\b")
_QUANTE = re.compile(r"\bquant[eio]\b|\bquali\b|\bin che giorn\w+|\bcont\w{1,5}\b|\belenc\w+|\bhow (?:many|often)\b|\bwhich\b|\bcount\b|\bwie (?:viele\w?|oft)\b|\bwelche\w?\b|\bcombien\b|\bquel(?:le)?s\b|\bcuant[ao]s\b|\bquant[ao]s\b")


def _soglie(chiesto: str) -> list[tuple[str, float, int]]:
    """[(segno, numero, dove sta)]: «sopra 140», «almeno 6», «piu' di ottomila passi»; «tra 130 e 145» sono due. «Non piu' di 10» non e' anche «piu' di 10»."""
    return [(s.segno, s.n, s.dove) for gruppo in quale_media.Domanda(chiesto).soglie for s in gruppo]


def vuole(chiesto) -> bool:
    """Una media, il valore piu' alto o piu' basso, o quante volte sopra o sotto un numero."""
    if not isinstance(chiesto, str):
        return False
    t = quale_media._NON_MEDIA.sub(" ", " ".join(liscio(chiesto[:4000]).split()))
    return bool(quale_media._LA_MEDIA.search(t) or quale_media._ESTREMO.search(t) or quale_media._MASSIMO.search(t) or _QUANTE.search(t) and _soglie(chiesto))


def anche_il_totale(chiesto) -> bool:
    return bool(_IN_TUTTO.search(liscio(str(chiesto or "")[:4000])))


# ---- le date

_CON_LE_BARRE = re.compile(r"(?:[^\W\d]{2,10}\.?,? )?(\d{1,2})[/-](\d{1,2})(?:[/-](\d{4}|\d{2}))?(?:[ T,]{1,2}\D{0,8}\d{1,2}(?:[:.]\d{2}){0,2}[^\d]{0,12})?")
_COI_PUNTI = re.compile(r"(?:[^\W\d]{2,10}\.?,? )?(\d{1,2})\.(\d{1,2})\.(\d{4}|\d{2})?(?: \d{1,2}[:.]\d{2})?")
_ISO = re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T].{0,20})?")
_COL_NOME = re.compile(r"(?:[^\W\d]{2,10}\.?,? )?\d{1,2}(?:°|º|\.|st|nd|rd|th)?[ -](?:di |de |of )?[^\W\d]{3,10}\.?,?(?:[ -](?:del |de )?\d{4})?|[^\W\d]{3,10}\.? \d{1,2}(?:st|nd|rd|th)?(?:,? \d{4})?", _I)
_MESE_E_ANNO = re.compile(r"([a-z]{3,10})\.?(?:[ -/']{1,3}(20\d\d|\d\d))?|(\d{1,2})[/-](20\d\d)|(20\d\d)[/-](\d{1,2})")


def _date(celle: list[str]) -> list[tuple[int | None, int, int] | None]:
    """(anno o None, mese, giorno) di ogni casella. «03/10» e' il 3 ottobre, a meno che nella stessa colonna ci sia un «10/25»."""
    con_barre = [_CON_LE_BARRE.fullmatch(c) or _COI_PUNTI.fullmatch(c) if 0 < len(c) <= 40 else None for c in celle]
    mese_prima = any(m and int(m[2]) > 12 >= int(m[1]) for m in con_barre) and not any(m and int(m[1]) > 12 for m in con_barre)
    fuori, gia = [], {}
    for c, m in zip(celle, con_barre):
        g = None
        if m:
            a, b = (int(m[2]), int(m[1])) if mese_prima else (int(m[1]), int(m[2]))
            g = (date_campo._anno(m[3] or ""), b, a)
        elif len(c) <= 40 and (m := _ISO.fullmatch(c)):
            g = (int(m[1]), int(m[2]), int(m[3]))
        elif 4 <= len(c) <= 40 and _COL_NOME.fullmatch(c):
            if c not in gia:
                gia[c] = next(iter(date_campo._giorni(c, None)), None)
            g = gia[c]
        fuori.append(g if g and 1 <= g[1] <= 12 and 1 <= g[2] <= 31 else None)
    return fuori


def _giorno_o_mese(celle: list[str], in_inglese: bool = False) -> bool:
    """«01/12/2026, 02/12/2026»: tutte si possono leggere anche all'americana, e lette cosi' sarebbero in ordine mentre all'italiana no. Se chiede in inglese basta che si possano leggere."""
    tre = [(int(m[1]), int(m[2]), int(m[3] or 0)) for c in celle if (m := _CON_LE_BARRE.fullmatch(c)) and len(c) <= 40]
    if not tre or any(a > 12 or b > 12 for a, b, _y in tre):
        return False
    if in_inglese and any(a != b for a, b, _y in tre):
        return True
    noi, loro = [(y, b, a) for a, b, y in tre], [(y, a, b) for a, b, y in tre]
    return noi != sorted(noi) and noi != sorted(noi, reverse=True) and loro in (sorted(loro), sorted(loro, reverse=True))


def _mensili(celle: list[str]) -> list[tuple[int | None, int, int] | None]:
    """«Gennaio», «gennaio 2025», «gen 26», «01/2025»: una riga che vale per il mese intero. Il giorno e' 0."""
    fuori, corti = [], set()
    for c in celle:
        g, m = None, _MESE_E_ANNO.fullmatch(liscio(c)) if 0 < len(c) <= 24 else None
        if m and m[1] and (mese := quale_media._MESE_DI.get(m[1]) or quale_media._CORTI.get(m[1])):
            corti |= {m[2]} if m[2] and len(m[2]) == 2 else set()
            g = (int(m[2]) + (2000 if len(m[2]) == 2 else 0) if m[2] else None, mese, 0)
        elif m and (m[3] or m[5]) and 1 <= int(m[3] or m[6]) <= 12:
            g = (int(m[4] or m[5]), int(m[3] or m[6]), 0)
        fuori.append(g)
    return fuori if len(corti) <= 2 and all(15 <= int(a) <= 40 for a in corti) else [None] * len(celle)   # «gen 5, gen 6, gen 7» sono giorni


def _oggi() -> datetime.date:
    from zoneinfo import ZoneInfo
    return datetime.datetime.now(ZoneInfo("Europe/Rome")).date()


# ---- le tabelle

_VUOTA = re.compile(r"\(vuota\)|[-–—/.*x]{1,3}|n\.? ?d\.?|n/?a\.?|ass(?:ente|\.)?|absent|fehlt|nessun[oa]?|none|null|s\.?v\.?", _I)
_NON_VALE = re.compile(r"\bnon val(?:e|ido|ida|gono|idi|ide)\b(?! la pena)|\b(?:da )?non cont(?:a|are|ano|ata|ato|arla|arlo)\b|\bda (?:scartare|non considerare|ignorare|cancellare)\b|\bscartat[oaie]\b|\berrore di (?:misura|lettura|battitura|trascrizione)\b"
                       r"|\b(?:doesn' ?t|does not|don' ?t|do not) count\b|\binvalid\b|\bvoid(?:ed)?\b|\bignore this\b|\bungultig\b|\bzahlt nicht\b|\bstorniert\b|\bne compte pas\b|\binvalide\b|\bno vale\b|\bno cuenta\b|\bnao (?:vale|conta)\b")
_FORSE_NON_VALE = re.compile(r"\bannullat[oaie]\b|\bsbagliat[oaie]\b|\berrat[oaie]\b|\bcancell?ed\b|\bannulee?\b|\banulad[oa]\b|\bwrong\b|\bfalsch\b|\bfaux\b|\bfausse\b|\bequivocad[oa]\b|\berrad[oa]\b")
_E_SBAGLIATA = re.compile(r"(?:(?:e |era |e stata |risulta |tutto |tutta )?(?:la |il |lo |questa |questo )?(?:misura|misurazione|lettura|riga|valore|numero|dato|pressione|prova|quest[ao])? ?(?:e |era |e stat[ao] )?(?:annullat[oaie]|sbagliat[oaie]|errat[oaie]|cancell?ed|annulee?|anulad[oa]|wrong|falsch|equivocad[oa]|errad[oa]))(?: da rifare)?")
_UN_ALTRO_SBAGLIO = re.compile(r"\b(?:ho|abbiamo|ha|hai|avevo) (?:sbagliat[oaie]|annullat[oaie])\b|\b(?:\d{1,3}|un[oa']?|due|tre|quattro|cinque|sei|qualche|alcun[ei]|molt[ei]|poch[ei]|strada|risposta|risposte) (?:[a-z]{2,14} ){0,2}(?:sbagliat|errat|annullat)[oaie]\b|\b(?:strada|giorno|ora|treno|numero di telefono|indirizzo|abbonamento) (?:sbagliat|errat|annullat)[oaie]\b")
_QUELL_ALTRA = re.compile(r"\b(?:quell[ao]|la|il|the|lo) (?:di )?(?:prima|precedente|prec\.?|sopra|previous|one before|one above)\b")
_LA_VALIDA = re.compile(r"\b(?:val(?:e|ida) (?:quest[ao]|solo quest[ao])|(?:quest[ao]) (?:val[ei]|e (?:quell[ao] )?(?:buon[ao]|valid[ao]|giust[ao]))|this one counts)\b")
_UN_ALTRA_NON_VALE = re.compile(r"\b(?:l' ?altr[ao]|la prima|il primo|le altre|gli altri|la seconda|il secondo|la mattina|la sera|quell[ae] del(?:la|le)?|the other|the first)\b")
_DOPPIO = re.compile(r"\b(?:val(?:e|gono)|cont(?:a|ano)|pes(?:a|ano)) (?:il |per )?(?:doppi|tripl|due|tre|meta|mezz|\d)\w*|\bvoto doppio\b|\bcounts? (?:double|twice)\b|\bzahlt doppelt\b|\bcompte double\b|\bvale (?:doble|em dobro)\b")
_DA_SCARTARE = re.compile(r"(?:da |e |to be )?(?:(annullat[oaie]|annullare|scartat[oaie]|scartare|esclus[oaie]|escludere|escludi|ignora|ignorare|errat[oaie]|sbagliat[oaie]|cancellat[oaie]|stornat[oaie]|storno|non val(?:e|id[oaie])|cancell?ed|void(?:ed)?|invalid|excluded?|ignored?|wrong|storniert|ungultig|falsch"
                          r"|annulee?|invalide|exclue?|anulad[oa]|cancelad[oa]|excluid[oa])|(valid[oaie]?|vale|contare|conta|counts?|gultig|buon[ao]|ok))[?]?")   # il nome di una colonna di si' e no
_SI, _NO = re.compile(r"si|x|yes|y|s|ja|oui|sim|true|vero|v|1|✓|✔|☑"), re.compile(r"no|n|nein|non|nao|false|falso|f|0|-")
_SI_MEDIA = re.compile(r"et[aà]\b.*|age\b.*|sconto\b.*|discount\b.*|saldo\b.*|balance\b.*|kontostand|solde", _I)
_CONTI_DELLA_RIGA = re.compile(r"(?:la |il |valore |voto )?(medi[ao]|average|avg\.?|mean|durchschnitt|schnitt|moyenne|promedio|massim[oa]|minim[oa]|max\.?|min\.?|maximum|minimum)(?: (?:generale|complessiv[ao]|totale|finale|mensile|annual?e|annua|dei voti|del mese|dell' ?anno|del periodo|mese|anno|overall))?[ :.]{0,2}")
_TAGLIE = re.compile(r"piccol[aoie]|grand[ei]|small|large|xl|xs|s|m|l|maxi|mini|normale|intera|grosse|klein|gross|petite?|pequen[oa]|baby")
_CON_UNITA = re.compile(r"([−–+-]?\d[\d.,]{0,14}) ?([^\d\s.,/:+½-][^\d]{0,12})")
_COPPIA = re.compile(r"(\d{2,3}) ?(?:/|su|-|–|over|uber|sur|sobre) ?(\d{2,3})(?: ?mmhg)?", _I)
_PRESSIONE = re.compile(r"\bpression\w*|\bblood pressure\b|\bblutdruck\w*|\btension\b|\bpresion\b|\bpressao\b")
_INIZIA_COL_GIORNO = re.compile(r"[-•*–· \t]{0,4}((?:[^\W\d]{3,10}\.?,? )?(?:\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?|\d{1,2}\.\d{1,2}\.(?:\d{2,4})?|\d{1,2} [^\W\d]{3,10}\.?(?: \d{4})?))(?![\d/])[ :;,]{0,3}(?:[–-] {1,2})?"
                                r"(?:(?:ore|h|alle|at|um) ?\d{1,2}(?:[:.]\d{2})?[ :;,]{0,3}(?:[–-] {1,2})?|\d{1,2}:\d{2}(?=[ :;,–-])[ :;,]{0,3}(?:[–-] {1,2})?)?(.*)")
_CON_SEGNO = r"[−–-]?\d{1,6}(?:[.,]\d{1,3})?"
_I_NUMERI = re.compile(rf"{_CON_SEGNO}(?:(?: ?(?:/|;|\||– ) ?| su | over | ){_CON_SEGNO}){{0,5}}(?![\d/:])")
_DEL_GIORNO = re.compile(r"(?:giorn[oi]|gg|dat[ae]|day|date|tag|datum|jour|dia|fecha|quando|when)\.?")
_ORA_DEL_GIORNO = re.compile(r"(?:ora|orario|ore|time|uhrzeit|heure|hora|ora (?:di )?.{2,12}|orario (?:di )?.{2,12}|inizio|fine|entrata|uscita|arrivo|partenza|sveglia|dalle|alle|dalle ore|alle ore|start|end|begin|beginn|ende|debut|fin|inicio|bedtime|wake ?up|a letto|a nanna|apertura|chiusura)\.?")
_ORE_DORMITE = re.compile(r"\b(?:or[e]|sonno|dormit\w*|durata|hours?|sleep\w*|slept|duration|stunden|schlaf\w*|dauer|heures?|sommeil|duree|horas?|sueno|duracion|duracao|tempo|lavorat\w*)\b")
_UNA_DURATA = re.compile(_ORE_DORMITE.pattern + r"|\b(?:time|zeit\w*|temps|tiempo|tempi|ritard\w*|delay\w*|verspat\w*|retard\w*|retras\w*|atras\w*|straordinar\w*|uberstund\w*|overtime|paus[ae]\w*|attes[ae]|wait\w*|veglia|risveg\w*|stud[iy]\w*|allenament\w*|workouts?|training|cors[ae]|corrid\w*|runs?|running|lauf\w*|course|camminat\w*|walk\w*|passeggiat\w*|nuot\w*|bici\w*"
                         r"|giro|giri|laps?|percorr\w*|viaggi\w*|trips?|scherm\w*|screen\w*|telefonat\w*|chiamat\w*|calls?|riposo|rest|naps?|pisolin\w*|lavoro|work\w*|arbeit\w*|travail|trabajo|trabalho|h|min|minuti|minutes?|minuten|minutos|profond[oa]|deep|light|leggero|rem|lezion\w*|compit\w*|tv)\b")
_COI_MINUTI = re.compile(r"(\d{1,3}) ?(?:h|ore|ora|hrs?|hours?|std\.?|stunden|heures?|horas?)\.? ?(?:e |and |und |et |y )?(?:(\d{1,2}) ?(?:m|min|minuti|minutes?|minuten|minutos|')?\.?)?", _I)
_VOTO = re.compile(r"(\d{1,2})(?:[.,](\d{1,2}))? ?(½|1/2|\+|-|−|–)")
_FRATTO = re.compile(r"(\d{1,3}(?:[.,]\d{1,2})?) ?/ ?(5|6|10|15|20|30|60|100|110)")
_LETTURA = re.compile(r"(?:.*\b)?(?:lettur[ae]|contatore|contachilometri|km (?:total[ie]|segnati|auto|macchina)|chilometr(?:i|aggio) total[ie]|odometer|meter reading|reading|zahlerstand|kilometerstand|releve|compteur|lectura|contador|odometro|leitura|hodometro)\b.*")
_PESI = re.compile(r"(?:cfu|crediti|ects|credits?|peso|pesi|coefficient[ei]|weight|gewicht(?:ung)?|coeff?\.?|creditos)(?: .{0,12})?")


def _tavole(testo: str, dati: bytes, nome: str) -> list[tuple[str, list[list[str]], bool, bool]]:
    """[(il titolo che ha sopra, le righe, numeri all'inglese, foglio Excel)]."""
    fine, fuori = nome.rsplit(".", 1)[-1].lower(), []
    if fine in ("xlsx", "xlsm", "xltx"):
        if not isinstance(dati, (bytes, bytearray)):
            return []
        from . import ufficio
        tagli: list = []
        percento = _in_percento(dati)
        for k, (foglio, righe) in enumerate(ufficio.fogli_excel(dati, tagliato=lambda: tagli.append(1))):
            lette = [["" if v is None else " ".join(str(v).split()) for v in r] for r in righe]
            if tagli or len(lette) > _RIGHE:
                return []
            for j in percento.get(foglio, ()):
                for r in lette:
                    if j < len(r) and re.fullmatch(r"-?\d+(?:\.\d+)?(?:e-\d+)?", r[j]):
                        r[j] = f"{(Decimal(r[j]) * 100).normalize():f}%"
            fuori.append((foglio, lette, False, True))
        return fuori[:12]
    if fine in ("csv", "tsv", "txt"):
        righe, inglese = somme._da_csv(testo)
        if righe and (fine != "txt" or len({len(r) for r in righe}) == 1 and _testata(righe) == 0):
            return [("", righe, inglese, False)] if len(righe) <= _RIGHE else []
        if fine != "txt" and not righe:
            return []
    blocco, sopra, tutte = [], "", [*testo.splitlines()[:_RIGHE], ""]
    for k, riga in enumerate(tutte):
        if " | " in riga:
            blocco.append([" ".join(c.split()) for c in riga.split(" | ")])
            continue
        if blocco and 0 < len(riga.strip()) <= 20 and _mensili([riga.strip()])[0] and " | " in tutte[k + 1] and any(_da_contare(c.strip()) for c in tutte[k + 1].split(" | ")):   # «DICEMBRE», da solo in mezzo alla tabella
            blocco.append([riga.strip(), *[""] * (len(blocco[0]) - 1)])
            continue
        if len(blocco) >= 3:
            fuori.append((sopra, blocco, False, False))
        blocco = []
        sopra = riga.strip()[:120] or sopra
    return fuori[:12] or _scritte_a_mano(testo)


class _InPercento:
    """Le caselle col formato «%»: Excel dentro scrive 0,2 e fa vedere 20% (26/12/2026)."""

    def __init__(self, stili: set[str]):
        self.stili, self.colonna, self.volte, self.tutte = stili, 0, collections.Counter(), collections.Counter()

    def apre(self, nome, attributi):
        if nome == "s:c":
            from .ufficio import _colonna
            self.colonna = _colonna(attributi.get("r") or "") or self.colonna + 1
            self.volte[self.colonna - 1] += (attributi.get("s") or "0") in self.stili
        elif nome == "s:row":
            self.colonna = 0

    def chiude(self, nome):
        pass

    testo = chiude


def _in_percento(dati: bytes) -> dict[str, set[int]]:
    """{foglio: le colonne in percento}. Il file si rilegge solo se nei suoi stili c'e' un «%»."""
    from . import ufficio
    try:
        with ufficio._Pacco(dati, 6) as pacco:
            principale, stili = pacco.principale(), ufficio._Stili()
            dove = pacco.collegamenti(principale)
            pezzo = next((p for t, p in dove.values() if t == "styles"), "")
            if pezzo.lower() not in pacco.pezzi:
                return {}
            pacco.passa(pezzo, stili)
            con = {str(i) for i, f in enumerate(stili.formati) if f in ("9", "10") or "%" in stili.scritti.get(f, "")}
            if not con:
                return {}
            cartella, fuori = ufficio._Cartella(), {}
            pacco.passa(principale, cartella)
            for nome, chiave in cartella.fogli[:12]:
                tipo, pezzo = dove.get(chiave, ("", ""))
                if tipo == "worksheet" and pezzo.lower() in pacco.pezzi:
                    pacco.passa(pezzo, lettore := _InPercento(con))
                    fuori[nome] = {j for j, n in lettore.volte.items() if n >= 2}
            return fuori
    except Exception:  # noqa: BLE001 - un foglio che non si apre lo dice gia' chi lo legge
        return {}


def _scritte_a_mano(testo: str) -> list[tuple[str, list[list[str]], bool, bool]]:
    """«4/12 142/86 mal di testa», una riga per giorno; anche una tabella di un PDF, dove le colonne sono separate da uno spazio. Con una riga che non torna, niente."""
    righe, nomi, quanti, prima = [], [], None, ""
    for riga in testo.splitlines()[:5000]:
        r = " ".join(riga.split())
        if not (m := _INIZIA_COL_GIORNO.match(r[:300])):
            if not righe:
                nomi, prima = r.split(), prima or r
            continue
        if quanti in (None, 0) and somme._DURATA.fullmatch(m[2].strip()):   # «1/12 7:30»: le ore dormite
            quanti = 0
            righe.append([m[1], m[2].strip(), ""])
            continue
        n = _I_NUMERI.match(m[2])
        if not n or quanti == 0:
            return []
        numeri = [x.replace("−", "-").replace("–", "-") for x in re.findall(_CON_SEGNO, n[0])]
        unita = re.match(r" ?(°c?|%|kg|km|cm|mm|mmhg|mg/dl|kcal|bpm|passi|euro|€|h|ore|litri|l|gradi)(?!\w)", m[2][n.end():], _I)
        if quanti is None:
            quanti = len(numeri)
        if len(numeri) != quanti:
            return []
        righe.append([m[1], *numeri, m[2][n.end() + (unita.end() if unita else 0):].strip(" .,;:-–")])
    if len(righe) < 3:
        return []
    if not quanti:
        return [("", [["Giorno", "Ore", "Note"], *righe], False, False)] if _ORE_DORMITE.search(liscio(testo[:400])) else []
    testa = ["Giorno", *nomi[1:1 + quanti]] if quanti < len(nomi) <= quanti + 3 and _DEL_GIORNO.fullmatch(liscio(nomi[0])) and not any(c.isdigit() for c in "".join(nomi)) else (
        ["Giorno", "Massima", "Minima"] if quanti == 2 and all(int(float(r[1].replace(",", "."))) >= 70 > 20 and float(r[1].replace(",", ".")) > float(r[2].replace(",", ".")) for r in righe) and _PRESSIONE.search(liscio(testo[:4000]))
        else ["Giorno", *([_come_si_chiama(prima)] if quanti == 1 else [f"{i}° numero" for i in range(1, quanti + 1)])])
    return [("", [[*testa, "Note"], *righe], False, False)]


def _come_si_chiama(titolo: str) -> str:
    """«Peso di Ugo», e sotto le date coi numeri: la colonna si chiama «Peso». «valore» se il titolo non lo dice."""
    dette = [p for p in re.findall(r"[^\W\d_]{3,}", titolo[:60]) if any(c[0] not in ("voti", "eta", "ore", "sonno") and c[2].match(liscio(p)) for c in quale_media._CONCETTI)]
    return dette[0].capitalize() if len(dette) == 1 and len(titolo.split()) <= 6 else "valore"


def _da_contare(c: str) -> bool:
    return bool(somme._cifra(c) or somme._DATA.fullmatch(c) or _CON_LE_BARRE.fullmatch(c) or somme._DURATA.fullmatch(c) or _COPPIA.fullmatch(c) or _CON_UNITA.fullmatch(c) or _ISO.fullmatch(c) or _VOTO.fullmatch(c) or _COI_MINUTI.fullmatch(c))


def _testata(righe: list[list[str]]) -> int:
    """Dov'e' la riga coi nomi delle colonne. -1 = non c'e'. Come quella di somme.py, ma riconosce anche «1/12», «132/80», «12,5 °C» e «7:30»."""
    for i, r in enumerate(righe[:30]):
        piene = [c for c in r if c and c != "(vuota)"]
        if somme.di_anni(r, righe[i + 1:i + 5]) or _di_date(r, righe[i + 1:i + 5]):
            return i
        if len(piene) >= 2 and not any(_da_contare(c) for c in piene) and any(_da_contare(c) for x in righe[i + 1:i + 6] if sum(map(bool, x)) >= 2 for c in x if c):
            return i
    return -1


def _di_date(r: list[str], dopo: list[list[str]]) -> bool:
    """«Alunno | 3/10 | 17/10 | 4/11»: i voti di tre giorni, uno accanto all'altro."""
    altre = [c for c in r[1:] if c and c != "(vuota)"]
    return bool(r and r[0]) and len(altre) >= 2 and not _da_contare(r[0]) and all(_CON_LE_BARRE.fullmatch(c) for c in altre) and len(dopo) >= 2 and all(x and x[0] and not _da_contare(x[0]) and not any(_CON_LE_BARRE.fullmatch(c) for c in x[1:]) for x in dopo[:2])


def _tondo(v: float, d: int) -> float:
    """118,975 -> 118,98, come a scuola: scritto cosi' com'e' il computer direbbe 118,97."""
    return float(Decimal(repr(round(v, 8))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))


class _Misura:
    """Una colonna di numeri. strane = le caselle senza un numero preciso («circa 110»); lette = quelle dove il numero l'ha interpretato il programma («6-» = 5,75)."""

    def __init__(self, nome: str, valori: list, decimali: int, ore: bool, unita: str, strane: list[str], lette: tuple[str, ...] = ()):
        self.nome, self.valori, self.decimali, self.ore, self.unita, self.strane, self.lette = nome, valori, decimali, ore, unita, strane, lette
        n = [v for v in valori if v is not None]
        self.sale = len(n) >= 3 and all(a < b for a, b in zip(n, n[1:])) and n[0] >= 100 and n[0] >= 5 * (n[-1] - n[0])
        self.lettura = bool(_LETTURA.fullmatch(liscio(nome)) or self.sale and re.search(r"\b(?:km|kwh|mc|smc|chilometri|kilometer|miles)\b", liscio(f"{nome} {unita}")))   # il numero sul contatore, non quanto si e' consumato

    def scrive(self, v: float, fine: int = 0) -> str:
        if self.ore:
            m = round(v)
            return f"{m // 60}:{m % 60:02d}"
        d = max(self.decimali, fine)
        t = somme._scrivi(_tondo(v, d), d)
        return (t.rstrip("0").rstrip(",") if "," in t and self.decimali != 2 else t) + self.unita


def _in_minuti(nome: str, piene: list[str]) -> tuple[re.Pattern | None, bool]:
    """(come sono scritte le ore di quella colonna, si capiscono?): «7:30», «7h30», e «7.30» quando sono minuti e non mezz'ore («7.25, 7.50»)."""
    if sum(bool(somme._DURATA.fullmatch(c)) for c in piene) >= 0.9 * len(piene):
        return somme._DURATA, True
    if sum(bool(_COI_MINUTI.fullmatch(c)) for c in piene) >= 0.9 * len(piene) and any((m := _COI_MINUTI.fullmatch(c)) and m[2] for c in piene):
        return _COI_MINUTI, True
    if not _ORE_DORMITE.search(liscio(nome)):
        return None, True
    punti = [m for c in piene if (m := re.fullmatch(r"(\d{1,2})[.,](\d{1,2})", c))]
    if len(punti) < 2 or any(len(m[2]) == 1 for m in punti):
        return None, True
    decimi = {m[2] for m in punti}
    if any(int(x) >= 60 for x in decimi) or decimi & {"25", "75"} and decimi <= {"00", "25", "50", "75"}:
        return None, True
    return (re.compile(r"(\d{1,2})[.,](\d{2})"), True) if not decimi <= {"00", "50"} and not decimi & {"25", "75"} and len(punti) + sum(c.isdigit() for c in piene) == len(piene) else (None, False)


def _misura(nome: str, celle: list[str], inglese: bool, excel: bool, si_chiama: str = "") -> _Misura | None:
    """La colonna, se e' di numeri. Fino a una casella su dieci puo' dire altro («circa 12»): quella non si conta, e si dice."""
    n = nome.strip()
    if somme._NON_SI_SOMMA.fullmatch(n) and not _SI_MEDIA.fullmatch(n) and not somme._QUANTI_SONO.fullmatch(n):
        return None
    pulite, unita = ["" if not c or _VUOTA.fullmatch(c) else c for c in celle], ""
    piene = [c for c in pulite if c]
    if len(piene) < 2:
        return None
    come, chiare = _in_minuti(n, piene)
    if not chiare:
        return None
    if come:
        if _ORA_DEL_GIORNO.fullmatch(liscio(n)) and not (n.casefold() == "ore" and all(int(re.match(r"\d+", c)[0]) < 16 for c in piene)):   # «Ora: 8:00» e' quando, non quanto
            return None
        if not si_chiama and not _UNA_DURATA.search(liscio(n)) and not n.startswith("colonna "):   # «Treno: 7:32»
            return None
        lette = [come.fullmatch(c) for c in pulite]
        return _Misura(si_chiama or n, [int(m[1]) * 60 + int(m[2] or 0) if m else None for m in lette], 0, True, "", [c for c, m in zip(pulite, lette) if c and not m])
    interpretate: dict[str, float] = {}
    if quale_media.natura(n) == "misura" and re.search(r"vot|grad|mark|not", liscio(n)):   # i voti: 6-, 7+, 6½, 7/10
        if len({m[2] for c in piene if (m := _FRATTO.fullmatch(c))}) == 1 and sum(bool(_FRATTO.fullmatch(c)) for c in piene) == len(piene):
            pulite = [m[1] if (m := _FRATTO.fullmatch(c)) else c for c in pulite]
        else:
            for c in piene:
                if m := _VOTO.fullmatch(c):
                    interpretate[c] = float(f"{m[1]}.{m[2] or 0}") + {"+": 0.25, "½": 0.5, "1/2": 0.5}.get(m[3], -0.25)
                elif (m := re.fullmatch(r"([2-9]) ?[/-] ?(\d{1,2})", c)) and int(m[2]) == int(m[1]) + 1:   # «6/7»: fra il sei e il sette
                    interpretate[c] = int(m[1]) + 0.5
            pulite = [f"{interpretate[c]:g}".replace(".", ",") if c in interpretate else c for c in pulite]
        piene = [c for c in pulite if c]
    con = [_CON_UNITA.fullmatch(c) for c in piene]
    if sum(m is not None for m in con) >= 0.9 * len(piene) and len(quali := {liscio(m[2]).strip() for m in con if m}) == 1 and not next(iter(quali)).startswith(("circa", "?")):
        unita = next(m[2] for m in con if m)
        unita = unita if unita.startswith(("°", "%", "€")) else " " + unita.strip()
        pulite = [m[1] if (m := _CON_UNITA.fullmatch(c)) else c for c in pulite]
        piene = [c for c in pulite if c]
    strane = [c for c in piene if not somme._cifra(c)]
    if len(strane) > 0.1 * len(piene) and len(strane) != 1 or len(piene) - len(strane) < 2 or len(strane) * 3 > len(piene):
        return None
    colonna = somme._numeri("voto" if quale_media.natura(n) else "valore", [c if c and somme._cifra(c) else "" for c in pulite], inglese, excel)
    if colonna and colonna.ore:
        return None
    return _Misura(si_chiama or n, colonna.valori, colonna.decimali, False, unita, strane, tuple(f"«{c}» = {f'{v:g}'.replace('.', ',')}" for c, v in interpretate.items())) if colonna else None


class _Tavola:
    """Una tabella letta: le righe buone, quando sono, le colonne di numeri e quelle di parole. dubbia = qualcosa si puo' leggere in due modi, e allora non se ne dice niente."""

    def __init__(self, titolo: str, righe: list[list[str]], inglese: bool, excel: bool, chiesto: str, altri_titoli: tuple[str, ...] = ()):
        inizio = _testata(righe)
        larga = max((len(r) for r in righe), default=0)
        testa = [c if c != "(vuota)" else "" for c in righe[inizio]] if inizio >= 0 else []
        self.titoli = [x for x in dict.fromkeys((titolo, *altri_titoli)) if x]
        self.di_che = {p for x in self.titoli for p in re.findall(r"[^\W\d_]{2,}|[€%]", liscio(x))}
        self.nomi = [(testa[j] if j < len(testa) else "") or f"colonna {j + 1}" for j in range(larga)]
        self.righe, self.escluse, sezioni, sezione, self.dubbia = [], [], [], "", ""
        self._voci: dict[int, dict[str, list[int]]] = {}
        self._calendario = self._chi = None
        self.nome_del_giorno = ""
        corpo = []
        for r in righe[inizio + 1:]:
            r = ["" if c == "(vuota)" else c for c in r] + [""] * (larga - len(r))
            piene = [c for c in r if c]
            if not piene or r == self.nomi:
                continue
            if len(piene) == 1 and not somme._cifra(piene[0]) and larga > 1:   # «DICEMBRE», in mezzo alla tabella: vale per le righe sotto
                sezione = piene[0]
                continue
            corpo.append((r, sezione))
        fuori = self._righe_di_conti(corpo) | ({} if _NON_VALE.search(liscio(chiesto)) else self._che_non_valgono(corpo) | self._segnate(corpo))
        for i, (r, dove) in enumerate(corpo):
            if i in fuori:
                if fuori[i] == "non vale":
                    self.escluse.append(" | ".join(c for c in r if c))
                continue
            self.righe.append(r)
            sezioni.append(dove)
        self.quando, self.misure, self.parole, self.ambigue, self.giorni_ambigui = [None] * len(self.righe), [], [], [], False
        colonna_del_giorno = -1
        for j, nome in enumerate(self.nomi):
            celle = [r[j] for r in self.righe]
            piene = [c for c in celle if c]
            if not piene:
                continue
            numeri_di_sicuro = quale_media.natura(nome) and not _DEL_GIORNO.fullmatch(liscio(nome))   # «Voto: 7/10» non e' il 7 ottobre
            date = [] if numeri_di_sicuro else _date(celle)
            if date and sum(d is not None for d in date) < 0.9 * len(piene):
                date = _mensili(celle)
            if date and celle[0] and sum(d is not None for d in date) >= 0.9 * len(piene):
                if colonna_del_giorno >= 0:   # «Emessa il» e «Pagata il»: di quale delle due?
                    self.due_date = True
                    continue
                self.nome_del_giorno = "" if nome.startswith("colonna ") else liscio(nome)
                colonna_del_giorno, ultima, self.giorni_ambigui = j, None, _giorno_o_mese(celle, quale_media._che_lingue(quale_media._liscia(chiesto)) == {"en"})
                for i, d in enumerate(date):   # la data scritta una volta sola vale anche per le righe sotto
                    ultima = d or (ultima if not celle[i] else None)
                    self.quando[i] = ultima
                continue
            coppie = [_COPPIA.fullmatch(c) for c in piene]
            if sum(m is not None and int(m[1]) >= 50 and int(m[2]) >= 30 for m in coppie) >= 0.9 * len(piene):
                due = ("massima", "minima") if _PRESSIONE.search(liscio(f"{nome} {titolo} {' '.join(altri_titoli)} {chiesto}")) else ("primo numero", "secondo numero")
                for k, come in enumerate(due, 1):
                    if m := _misura("valore", [x[k] if (x := _COPPIA.fullmatch(c)) else c for c in celle], False, False, come):
                        self.misure.append(m)
                continue
            if m := _misura(nome, celle, inglese, excel):
                self.misure.append(m)
            elif not all(somme._cifra(c) for c in piene):
                self.parole.append((nome, celle))
                if sum(bool(re.search(r"\d", c)) for c in piene) >= 0.5 * len(piene):
                    self.ambigue.append(nome)   # ci sono dei numeri, ma non si leggono tutti
        if colonna_del_giorno < 0:
            self._coi_mesi_sopra(titolo, sezioni)
        self._l_anno_del_titolo()

    due_date = anno_dubbio = anno_dal_titolo = False

    def _l_anno_del_titolo(self) -> None:
        """Il foglio si chiama «2025» e le righe dicono solo «Gennaio»: sono del 2025, non di quest'anno."""
        date = [q for q in self.quando if q]
        if not date or any(q[0] for q in date):
            return
        anni = next((a for x in self.titoli if (a := set(re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", x)))), set())
        if len(anni) == 1 and all(a[1:] <= b[1:] for a, b in zip(date, date[1:])) or len(anni) == 1 and all(a[1:] >= b[1:] for a, b in zip(date, date[1:])):
            self.quando, self.anno_dal_titolo = [(int(next(iter(anni))), q[1], q[2]) if q else None for q in self.quando], True
        elif anni:   # «Stagione 2025/2026», o da dicembre a febbraio sotto a «Bollette 2026»
            self.anno_dubbio = len(anni) == 1

    def _righe_di_conti(self, corpo: list[tuple[list[str], str]]) -> dict[int, str]:
        """Le righe «Totale», «Media», «Massimo» in fondo. «Massimo Verdolini» e' un alunno, «Total Erg» un distributore; e «Media», in mezzo a «Piccola» e «Grande», una taglia."""
        fuori: dict[int, str] = {}
        for i, (r, _s) in enumerate(corpo):
            if any(somme._DI_TOTALE.match(c) for c in r if c):
                fuori[i] = "totale"
        for i, (r, _s) in enumerate(corpo):
            piene = [c for c in r if c]
            m = _CONTI_DELLA_RIGA.fullmatch(liscio(piene[0])) if i not in fuori else None
            if not m:
                continue
            k = r.index(piene[0])
            sopra = [x for n, (x, _z) in enumerate(corpo[:i]) if n not in fuori]
            torna = self._e_un_conto(m[1], r, sopra, k)
            altre = [x[k] for x in sopra if x[k]]
            if torna or altre and sum(bool(_CON_LE_BARRE.fullmatch(c) or _ISO.fullmatch(c) or _COL_NOME.fullmatch(c) or somme._cifra(c)) for c in altre) >= 0.8 * len(altre):
                fuori[i] = "conto"
                if torna and all(n in fuori or n <= i for n in range(len(corpo))) and altre and re.match(r"massim|max|minim", m[1]) and any(re.fullmatch(r"[A-Z][a-z]{2,12}", x) for x in altre) and not any(re.search(r"\d", x) for x in altre):
                    self.dubbia = "«Massimo» in fondo a dei nomi: e' uno di loro?"
            elif not any(_TAGLIE.fullmatch(liscio(x[k])) for x, _z in corpo) and re.match(r"medi|aver|avg|mean|durch|schn|moy|prom", m[1]):
                self.dubbia = "una riga «Media» che non torna"
        return fuori

    @staticmethod
    def _e_un_conto(quale: str, r: list[str], sopra: list[list[str]], k: int) -> bool:
        """I numeri di quella riga sono la media (o il massimo, o il minimo) di quelli sopra."""
        visti = 0
        for j, c in enumerate(r):
            if j == k or not c:
                continue
            m, celle = _misura("valore", [x[j] for x in sopra], False, False), re.match(r"-?[\d.,]+", c)
            sue = [v for v in m.valori if v is not None] if m else []
            if not sue or not celle:
                continue
            try:
                v = conti_giusti.numero(celle[0].rstrip(".,"))
            except ValueError:
                continue
            vero = max(sue) if re.match(r"massim|max", quale) else min(sue) if re.match(r"minim|min", quale) else sum(sue) / len(sue)
            if abs(float(v) - vero) > (0.51 if float(v) == int(v) else 0.051):
                return False
            visti += 1
        return visti > 0

    def _che_non_valgono(self, corpo: list[tuple[list[str], str]]) -> dict[int, str]:
        """«non vale, avevo appena fatto le scale»: quella riga non si conta. «quella di prima non vale» parla della riga sopra; «ho sbagliato strada» di nessuna."""
        fuori: dict[int, str] = {}
        for i, (r, _s) in enumerate(corpo):
            for c in r:
                t = liscio(c) if len(c) > 4 and not somme._cifra(c) else ""
                if not t:
                    continue
                if _DOPPIO.search(t):
                    self.dubbia = "un valore che conta di piu' degli altri"
                if not (_NON_VALE.search(t) or _FORSE_NON_VALE.search(t) or _LA_VALIDA.search(t)):
                    continue
                for clausola in re.split(r"[,;.:()–—]| - | ma | perche | but ", t):
                    clausola = " ".join(clausola.split())
                    if _LA_VALIDA.search(clausola) and not _NON_VALE.search(clausola):
                        stesso = [n for n, (x, _z) in enumerate(corpo) if n != i and x[0] == r[0] and x[0]]
                        if not stesso and i and not r[0]:
                            stesso = [i - 1]
                        if len(stesso) == 1:
                            fuori[stesso[0]] = "non vale"
                        elif stesso:
                            self.dubbia = "quale misura vale"
                        continue
                    certa, forse = _NON_VALE.search(clausola), _FORSE_NON_VALE.search(clausola)
                    if not certa and (not forse or _UN_ALTRO_SBAGLIO.search(clausola)):
                        continue
                    if _QUELL_ALTRA.search(clausola):
                        if not i:
                            self.dubbia = "quale misura non vale"
                        else:
                            fuori[i - 1] = "non vale"
                    elif _UN_ALTRA_NON_VALE.search(clausola) or not certa and not _E_SBAGLIATA.fullmatch(clausola):
                        self.dubbia = "quale misura non vale"
                    else:
                        fuori[i] = "non vale"
        return fuori

    def _segnate(self, corpo: list[tuple[list[str], str]]) -> dict[int, str]:
        """Una colonna «Annullata» o «Valida», coi si' e i no: le righe annullate non si contano. Con dentro altro («da Ugo») non si sa."""
        fuori: dict[int, str] = {}
        for j, nome in enumerate(self.nomi):
            if not (come := _DA_SCARTARE.fullmatch(liscio(nome).strip())):
                continue
            celle = [liscio(r[j]).strip() for r, _s in corpo]
            chiare = [bool(_SI.fullmatch(c) or _NO.fullmatch(c)) for c in celle]
            if not any(chiare) and (come[2] or not any(celle)):   # «Conta: 12» e' un'altra cosa
                continue
            for i, c in enumerate(celle):
                if (_SI if come[1] else _NO).fullmatch(c):
                    fuori[i] = "non vale"
                elif (c or come[2]) and not chiare[i]:
                    self.dubbia = f"la colonna «{nome}»"
        return fuori

    def _coi_mesi_sopra(self, titolo: str, sezioni: list[str]) -> None:
        """Le righe dicono solo «1», «2», «3», e il mese sta nel titolo o in una riga di mezzo."""
        dai = {}
        for dove in {*sezioni, titolo}:
            mesi = {n for n, _p in del_gruppo._mesi_in(dove[:80])}
            if len(mesi) == 1:
                anno = re.search(r"\b(20\d\d)\b", dove)
                dai[dove] = (int(anno[1]) if anno else None, next(iter(mesi)))
        giorno = next((j for j, n in enumerate(self.nomi) if re.fullmatch(r"(?:giorno|gg|g|day|tag|jour|dia|data|date|datum|fecha)\.?", liscio(n))), -1)
        for i, sezione in enumerate(sezioni):
            if chi := dai.get(sezione) or dai.get(titolo):
                g = self.righe[i][giorno] if giorno >= 0 else ""
                self.quando[i] = (chi[0], chi[1], int(g) if g.isdigit() and 1 <= int(g) <= 31 else 0)

    def voci(self, c: int) -> dict[str, list[int]]:
        """{la voce, minuscola e senza accenti: le sue righe} di una colonna di parole: «Matematica» e «matematica» sono la stessa."""
        if c not in self._voci:
            gia, gruppi = {}, {}
            for i, x in enumerate(self.parole[c][1]):
                if x:
                    if x not in gia:
                        gia[x] = " ".join(liscio(x).split())
                    gruppi.setdefault(gia[x], []).append(i)
            self._voci[c] = gruppi
        return self._voci[c]

    def scritta(self, c: int, voce: str) -> str:
        return self.parole[c][1][self.voci(c)[voce][0]]

    def calendario(self, oggi: datetime.date) -> quale_media.Calendario | None:
        if self._calendario is None:
            self._calendario = quale_media.Calendario(self.quando, oggi)
            self._calendario.sicuro &= not self.anno_dubbio
            self._calendario.anni_scritti &= not self.anno_dal_titolo
        return self._calendario

    def uno_per(self, unita: str) -> bool:
        """C'e' una riga sola per ogni giorno (o mese, o settimana)?"""
        date = [q for q in self.quando if q]
        if date and unita in ("giorno", "mese"):
            chiavi = [q if unita == "giorno" else q[:2] for q in date]
            return len(date) == len(self.righe) and len(set(chiavi)) == len(chiavi) and (unita != "giorno" or all(q[2] for q in date))
        cerca = quale_media._CHE_TEMPO.get(unita)
        for c, (nome, celle) in enumerate(self.parole):
            if cerca and cerca.fullmatch(liscio(nome)):
                return len(self.voci(c)) == len(celle)
        return unita == "anno" and any(re.fullmatch(r"anno|year|jahr|annee|ano", liscio(n)) for n in self.nomi)

    def etichetta(self, i: int) -> str:
        d = self.quando[i]
        if d and not d[2] and not self.nome_del_giorno and self.parole and len(self.quando) > 1 and len(set(self.quando)) == 1:   # il mese sta nel titolo: e' lo stesso per tutti
            d = None
        if d and not d[2]:
            return quale_media.MESI[d[1] - 1] + (f" {d[0]}" if d[0] and not self.anno_dal_titolo else "")
        if d:
            return f"{d[2]}/{d[1]}" + (f"/{d[0]}" if d[0] and len({x[0] for x in self.quando if x}) > 1 else "")
        if self._chi is None:   # la colonna di parole che cambia di piu' da una riga all'altra
            quante = [len(self.voci(c)) for c in range(len(self.parole))]
            self._chi = quante.index(max(quante)) if quante and max(quante) > 1 else -1
        anno = next((j for j, n in enumerate(self.nomi) if re.fullmatch(r"anno|year|jahr|annee|ano", liscio(n))), -1) if self._chi < 0 else -1
        return (self._chi >= 0 and self.parole[self._chi][1][i][:40]) or (anno >= 0 and self.righe[i][anno]) or f"riga {i + 1}"


# ---- i conti

def _somma(voci: list[tuple[float, int]]) -> float:
    return float(sum(Decimal(repr(v)) for v, _i in voci))


def _la_media(tavola: _Tavola, v: quale_media.Voluto, c: _Misura, voci: list[tuple[float, int]]) -> tuple[str, str, float, str, bool] | None:
    """(come si scrive, come si chiama, quanto fa, scritto, va detto per forza?). «Al giorno» di una pressione e' la media e basta; di una spesa e' il totale diviso per i giorni. None = non si sa quale delle due."""
    m, natura = _somma(voci) / len(voci), "quantita" if c.ore else quale_media.natura(c.nome)
    semplice = (f"media {c.scrive(m, 2)}", f"la media di «{c.nome}»", m, c.scrive(m, 2), True)
    if natura == "misura" and v.al_giorno and v.di_ogni_giorno and not tavola.uno_per("giorno"):   # «la febbre media di ogni giorno», con due misure al giorno: ne vuole una per giorno
        return None
    if not (v.al_giorno or v.al_mese) or natura == "misura":
        return semplice
    nome = "giorno" if v.al_giorno else "mese"
    if v.al_giorno and v.al_mese or not natura and not tavola.uno_per(nome):
        return None
    if v.al_giorno and tavola.nome_del_giorno and (not re.match(r"(?:dat[ae]|giorn[oi]|gg|quando|date|day|when|datum|tag|jour|fecha|dia|del)\b", tavola.nome_del_giorno) or re.search(r"\b(?:fine|scad\w+|termine|consegna|restitu\w+|chiusura|end|due|finish\w*)\b", tavola.nome_del_giorno)):
        return None
    cal = v.calendario
    date = [cal.righe[i] for _v, i in voci] if cal and cal.prima else []
    if not date or any(r is None for r in date) or v.al_giorno and any(r[0] != r[1] for r in date):   # senza le date non si sa quanti giorni sono
        return semplice if tavola.uno_per(nome) else None
    if not cal.sicuro and v.al_mese:
        return None
    chiavi = {r[0] if v.al_giorno else (r[0].year, r[0].month) for r in date}
    tutte = [r for r in cal.righe if r] if v.voce or v.gruppi or v.filtro else date   # «per la luce»: una bolletta sola, ma la tabella e' di due mesi
    dal, al = v.date or (min(r[0] for r in tutte), max(r[1] for r in tutte))
    dal, al = min([dal, *(r[0] for r in date)]), max([al, *(r[1] if v.al_mese else r[0] for r in date)])
    quanti = (al - dal).days + 1 if v.al_giorno else (al.year - dal.year) * 12 + al.month - dal.month + 1
    media, somma = _somma(voci) / len(chiavi), c.scrive(_somma(voci))
    detta = f"in media al {nome} {c.scrive(media, 2)} ({somma} in tutto, diviso {len(chiavi)} {('giorno' if v.al_giorno else 'mese') + ' segnato' if len(chiavi) == 1 else ('giorni' if v.al_giorno else 'mesi') + ' segnati'})"
    segnati = quanti == len(chiavi) or c.ore or bool(re.search(r"\bpass[oi]\b|\bsteps?\b|\bschritte\b|\bpas\b|\bpasos\b|\bpassos\b|\bsonno\b|\bdormit|\bsle(?:ep|pt)", liscio(c.nome)))   # dei giorni in cui non ha contato i passi non si sa niente; in quelli senza spese ha speso zero
    if quanti > len(chiavi) and not (v.al_mese and quanti > 240):
        detta += f"; contando anche {'i giorni' if v.al_giorno else 'i mesi'} senza niente, dal {dal.day}/{dal.month} al {al.day}/{al.month}, sono {quanti} e la media e' {c.scrive(_somma(voci) / quanti, 2)}"
    return detta, f"la media al {nome} di «{c.nome}»", media, c.scrive(media, 2), segnati


def _dal_contatore(tavola: _Tavola, v: quale_media.Voluto, c: _Misura, righe: list[int]) -> tuple[str, list] | None:
    """«Lettura kWh: 12450, 12630, 12850»: quanto si consuma e' la differenza, non la media delle letture. None = non si puo' dire."""
    cal = v.calendario
    if not (v.al_giorno or v.al_mese) or v.al_giorno and v.al_mese or not cal or not cal.prima or not cal.sicuro or v.periodo or v.voce or len(righe) != len(tavola.righe):
        return None
    lette = sorted((cal.righe[i][0], c.valori[i]) for i in righe if c.valori[i] is not None and cal.righe[i])
    if len(lette) < 2 or len(lette) != sum(c.valori[i] is not None for i in righe) or any(b[1] < a[1] or b[0] == a[0] for a, b in zip(lette, lette[1:])):
        return None
    (dal, prima), (al, ultima) = lette[0], lette[-1]
    quanto, giorni, mesi = float(Decimal(repr(ultima)) - Decimal(repr(prima))), (al - dal).days, (al.year - dal.year) * 12 + al.month - dal.month
    if v.al_mese and (dal.day != al.day or not mesi):
        return None
    n, nome = (mesi, "mese") if v.al_mese else (giorni, "giorno")
    media = quanto / n
    return (f"«{c.nome}» e' il numero sul contatore: da {c.scrive(prima)} ({dal.day}/{dal.month}) a {c.scrive(ultima)} ({al.day}/{al.month}) sono {c.scrive(quanto)}, in media al {nome} {c.scrive(media, 2)} (diviso {n} {'mesi' if v.al_mese else 'giorni'})",
            [(f"la media al {nome} di «{c.nome}»", media, c.scrive(media, 2))])


def _di_quelle(tavola: _Tavola, d: quale_media.Domanda, v: quale_media.Voluto, quali: list[int]) -> tuple[list[str], list] | None:
    """(le righe della nota, quello che la risposta deve dire: [(come si chiama, valore, com'e' scritto)]). None = c'e' qualcosa che non si puo' dire."""
    fuori, servono = [], []
    for c in [*v.colonne, *v.di_estremi] if v.media or v.estremi or not v.soglie else []:
        voci = [(c.valori[i], i) for i in quali if c.valori[i] is not None]
        if not voci:
            continue
        if c.lettura:
            if (dette := _dal_contatore(tavola, v, c, quali)) is None:
                return None
            fuori.append(dette[0])
            servono += dette[1]
            continue
        pezzi = []
        if v.media and c not in v.di_estremi:
            if (fatta := _la_media(tavola, v, c, voci)) is None:
                return None
            pezzi.append(fatta[0])
            if fatta[4] and not c.lette:
                servono.append(fatta[1:4])
            else:
                v.sicuro = False
        alto, basso = max(voci, key=lambda x: x[0]), min(voci, key=lambda x: x[0])
        for nome, (n, _i) in (("il valore piu' alto", alto), ("il piu' basso", basso)):
            uguali = [j for w, j in voci if w == n]
            pezzi.append(f"{nome} {c.scrive(n)} ({', '.join(tavola.etichetta(j) for j in uguali[:4])}{'…' if len(uguali) > 4 else ''})")
        fuori.append(f"«{c.nome}»: " + "; ".join(pezzi) + (f" (su {len(voci)} valori)" if len(voci) != len(quali) else ""))
    insiemi = []
    for s in v.soglie:
        for c in s.colonne[:_COLONNE]:
            if c.lettura:
                return None
            fatto = _quante_volte(tavola, d, s, c, quali)
            if fatto is None:
                return None
            fuori.append(fatto[0])
            servono += fatto[1] if s.insiste and len(s.colonne) == 1 else []
            if s in v.insieme:
                insiemi.append(fatto[2])
    if len(insiemi) > 1:
        tutte, una = set.intersection(*insiemi), set.union(*insiemi)
        fuori.append(f"Tutt'e {len(insiemi) if len(insiemi) > 2 else 'due'} insieme, nella stessa riga: {len(tutte)}; almeno una: {len(una)}. Di' quale delle due cose stai contando.")
    return fuori, servono


def _quante_volte(tavola: _Tavola, d: quale_media.Domanda, s: quale_media.Soglie, c: _Misura, quali: list[int]) -> tuple[str, list, set[int]] | None:
    """«Massima» sopra 140: 3 volte. Se chiede «quanti giorni» e in un giorno ci sono piu' misure, contano i giorni."""
    per, con = 60 if c.ore else 1, [i for i in quali if c.valori[i] is not None]
    trovate = [i for i in con if s.vale(c.valori[i], per)]
    come, sul_bordo = _come(s, c), len(s.soglie) == 2 and s.come == "e" and {x.segno for x in s.soglie} == {">=", "<="} and any(c.valori[i] == x.n * per for i in con for x in s.soglie)
    quante, cosa, volte = len(trovate), f"quante volte «{c.nome}» e' {come}", "volta" if len(trovate) == 1 else "volte"
    if s.unita in ("mese", "settimana", "anno") and not tavola.uno_per(s.unita):
        return None
    if s.unita == "giorno" and not tavola.uno_per("giorno"):
        date = [tavola.quando[i] for i in con]
        if any(q is None or not q[2] for q in date):
            if any(date) or not any(quale_media._CHE_TEMPO["giorno"].fullmatch(liscio(n)) for n in tavola.nomi):
                return None
            return None if len(con) != len({tavola.righe[i][0] for i in con}) else (f"«{c.nome}» {come}: {quante} {volte}", [(cosa, float(quante), str(quante))], set(trovate))
        if len(set(date)) < len(date):
            if quale_media.natura(c.nome) != "misura":   # due spese lo stesso giorno: «piu' di 50 euro» e' la somma
                return None
            quante, cosa, volte = len({tavola.quando[i] for i in trovate}), f"in quanti giorni «{c.nome}» e' {come}", "giorno" if len({tavola.quando[i] for i in trovate}) == 1 else "giorni"
    altre = len(con) - len(trovate)
    lista = ", ".join(f"{c.scrive(c.valori[i])} ({tavola.etichetta(i)})" for i in trovate[:d.esempi]) + ("…" if len(trovate) > d.esempi else "")
    return (f"«{c.nome}» {come}: {quante} {volte}" + (f" ({len(trovate)} misure)" if volte.startswith("giorn") and quante != len(trovate) else "") + (f": {lista}" if trovate else "") + (f". Le altre {altre} no." if altre > 1 and trovate else ". L'altra no." if altre and trovate else ""),
            [] if sul_bordo else [(cosa, float(quante), str(quante))], set(trovate))


def _come(s: quale_media.Soglie, c: _Misura) -> str:
    if not c.ore:
        return s.dice()
    return f" {s.come} ".join(quale_media._SI_DICE[x.segno].format(c.scrive(x.n * 60)) for x in s.soglie)


def _della_riga(tavola: _Tavola, d: quale_media.Domanda, v: quale_media.Voluto, i: int) -> tuple[str, float, str, int] | None:
    """(i suoi voti, la media, scritta, quanti) di un alunno coi compiti uno accanto all'altro. Le assenze e l'eta' non sono voti; con una colonna «Media» gia' fatta, o numeri di grandezze diverse, None."""
    if any(re.match(r"medi[ae]\b|average|durchschnitt|moyenne|promedio", liscio(c.nome)) for c in tavola.misure):
        return None
    colonne = v.colonne if v.nominate else [c for c in tavola.misure if not c.ore and not c.unita and (not quale_media.natura(c.nome) or re.search(r"\bvot[oi]\b|\bgrades?\b|\bnote\b|\bnota\b|\bmark", liscio(c.nome))) and not somme._DI_TOTALE.match(c.nome)]
    voti = [(c, c.valori[i]) for c in colonne if c.valori[i] is not None]
    mezzi = sorted(abs(sorted(x)[len(x) // 2]) for c in colonne if (x := [y for y in c.valori if y is not None]))
    if len(voti) < 2 or not mezzi or mezzi[0] * 3 < mezzi[-1] and not all(quale_media._mese_della_colonna(c.nome) for c in colonne) or any(c.lette for c in colonne):
        return None
    m = _somma([(x, 0) for _c, x in voti]) / len(voti)
    return ", ".join(f"{c.nome} {c.scrive(x)}" for c, x in voti), m, max((c for c, _x in voti), key=lambda c: c.decimali).scrive(m, 2), len(voti)


def _le_medie_di_ognuno(tavola: _Tavola, d: quale_media.Domanda, v: quale_media.Voluto, righe: list[int]) -> str | None:
    """«Chi ha la media piu' alta?», una riga per alunno: la media di ogni riga, e la piu' alta e la piu' bassa."""
    if len(righe) > 60 or len(righe) < 2:
        return None
    medie = [(tavola.etichetta(i), x) for i in righe if (x := _della_riga(tavola, d, v, i))]
    if len(medie) != len(righe) or len({x[3] for _n, x in medie}) != 1:   # a uno manca un voto: la sua media non e' come le altre
        return None
    return "La media di ogni riga: " + "; ".join(f"{n} {x[2]}" for n, x in medie) + "." + _la_piu_alta([(n, x[1], x[2]) for n, x in medie])


def _la_piu_alta(medie: list[tuple[str, float, str]]) -> str:
    alta, bassa = max(m for _n, m, _s in medie), min(m for _n, m, _s in medie)
    quali = lambda v: ", ".join(f"{n} ({s})" for n, m, s in medie if abs(m - v) < 1e-9)  # noqa: E731
    return f" La piu' alta: {quali(alta)}; la piu' bassa: {quali(bassa)}."


def _pesata(tavola: _Tavola, d: quale_media.Domanda, v: quale_media.Voluto, righe: list[int]) -> tuple[str, list] | None | bool:
    """La media coi crediti: 30 da tre crediti pesa meno di 24 da dodici. False = non c'entra, None = la vuole ma non si sa con che pesi."""
    pesi = [c for c in tavola.misure if _PESI.fullmatch(liscio(c.nome)) and (d.ponderata or not re.match(r"peso|weight|gewicht", liscio(c.nome))) and not c.ore]
    if not d.media or not pesi and not d.ponderata or d.aritmetica:
        return False
    if len(pesi) != 1 or len(v.gruppi) or v.al_giorno or v.al_mese:
        return None
    colonne = [c for c in v.colonne if c is not pesi[0]]
    if d.ponderata and not colonne:   # «la media ponderata coi CFU»: quella che pesano, se e' una sola
        colonne = [c for c in tavola.misure if c is not pesi[0]]
    if len(colonne) != 1:
        return None if d.ponderata or v.nominate and not colonne else False
    c, p = colonne[0], pesi[0]
    if any((c.valori[i] is None) != (p.valori[i] is None) for i in righe) or any((p.valori[i] or 0) < 0 for i in righe) or c.lette:
        return None
    coppie = [(Decimal(repr(c.valori[i])), Decimal(repr(p.valori[i]))) for i in righe if c.valori[i] is not None]
    if not (tutti_ := sum(q for _v, q in coppie)):
        return None
    m = float(sum(a * q for a, q in coppie) / tutti_)
    testo = f"«{c.nome}» pesata con «{p.nome}» ({c.scrive(float(sum(a * q for a, q in coppie)))} diviso {p.scrive(float(tutti_))}): {c.scrive(m, 2)}"
    if d.ponderata:
        return testo, [(f"la media ponderata di «{c.nome}»", m, c.scrive(m, 2))]
    v.sicuro, v.colonne = False, [c]
    return testo + ". Quella senza pesi e' qui sotto: di' quale delle due stai dando.", []


def _di_una(tavola: _Tavola, foglio: str, d: quale_media.Domanda) -> tuple[str, list] | None:
    """(la nota di quella tabella, quello che la risposta deve dire). ("", []) = non parla di quello che ha chiesto, o la domanda non e' capita tutta. None = parla proprio di quello, ma non si legge in un modo solo: allora zitti del tutto."""
    if not tavola.misure or len(tavola.righe) < 2 or (v := quale_media.leggi(d, tavola)) is None:
        return "", []
    davanti = f"[{foglio}] " if foglio else ""
    if tavola.dubbia or tavola.due_date and (v.periodo or v.niente or v.al_giorno or v.al_mese or d.mese_per_mese) or tavola.giorni_ambigui and (v.periodo or v.niente or v.gruppi):
        d.perche = tavola.dubbia or "le date"
        return None
    if v.niente:
        return f"- {davanti}{v.niente}: in questa tabella non c'e' nessuna riga di quel periodo. Dillo all'utente.", []
    fuori, servono, medie = [], [], []

    def giro(titolo: str, righe: list[int]) -> bool:
        if v.filtro:
            c = v.filtro.colonne[0]
            righe = [i for i in righe if c.valori[i] is not None and v.filtro.vale(c.valori[i], 60 if c.ore else 1)]
            titolo += f", solo con «{c.nome}» {_come(v.filtro, c)}"
        if not righe:
            return True
        fatto = _di_quelle(tavola, d, v, righe)
        if fatto is None:
            return False
        if fatto[0]:
            fuori.append(f"{davanti}{titolo} ({len(righe)} {'riga' if len(righe) == 1 else 'righe'}):")
            fuori.extend(f"- {x}" for x in fatto[0])
            servono.append(fatto[1])
            if len(v.colonne) == 1 and d.media and (x := [v.colonne[0].valori[i] for i in righe if v.colonne[0].valori[i] is not None]):
                medie.append((titolo.removeprefix("Solo "), _somma([(y, 0) for y in x]) / len(x), v.colonne[0].scrive(_somma([(y, 0) for y in x]) / len(x), 2)))
        return True
    titolo, righe = v.giri[0]
    if (pesata := _pesata(tavola, d, v, righe)) is None:
        return None if d.ponderata else ("", [])
    if pesata:
        fuori.append(f"{davanti}{titolo} ({len(righe)} righe):")
        fuori.append(f"- {pesata[0]}")
        if d.ponderata:
            return "\n".join(fuori), pesata[1] if v.righe_sicure else []
    if v.per_riga and not v.media_estrema and len(v.colonne if v.nominate else tavola.misure) == 1:   # «quanto ha versato in media ogni alunno»: una cifra a testa
        v.per_riga = False
    if v.per_riga or v.media_estrema and not v.gruppi:
        if (ognuno := _le_medie_di_ognuno(tavola, d, v, righe)) is None:
            return "", []
        return f"{davanti}{titolo} ({len(righe)} righe):\n- {ognuno}", []
    if v.voce and len(righe) == 1 and len(v.colonne) > 1:   # «che media ha Rossi?», coi compiti uno accanto all'altro
        if v.soglie or v.filtro or (sua := _della_riga(tavola, d, v, righe[0])) is None:
            return "", []
        voti, m, scritto, quanti = sua
        testo = f"Riga «{v.voce}»: {voti}; la media di questi {quanti} e' {scritto}"
        return davanti + testo, [(f"la media di «{v.voce}»", m, scritto)] if d.media else []
    if d.media and len(v.gruppi) > 1 and v.solo_i_gruppi and not v.nominate and len(tavola.misure) > 1 and all(len(r) == 1 for _t, r in v.gruppi):   # «la media di Bianchi e quella di Leone»: una riga a testa, coi compiti uno accanto all'altro
        if v.soglie or v.filtro or not all(sue := [_della_riga(tavola, d, v, r[0]) for _t, r in v.gruppi]):
            return "", []
        return "\n".join(f"- {davanti}Riga {t.removeprefix('Solo ')}: {voti}; la media di questi {quanti} e' {scritto}" for (t, _r), (voti, _m, scritto, quanti) in zip(v.gruppi, sue)), []
    if not all(giro(t, r) for t, r in (*(v.giri if not v.solo_i_gruppi else ()), *v.gruppi)):
        return "", []
    if not fuori:
        return "", []
    if v.gruppi and v.media_estrema and len(medie) > 2:
        fuori.append("- " + _la_piu_alta([m for m in medie if m[0] != titolo]).strip())
    if v.scelta:
        fuori.append("- Il periodo che ha chiesto l'utente va scelto tra quelli qui sopra: se non basta, dillo.")
    if tavola.escluse:
        fuori.append(f"- {'Riga non contata' if len(tavola.escluse) == 1 else 'Righe non contate'}, perche' c'e' scritto che non va contata: {'; '.join(f'«{r[:120]}»' for r in tavola.escluse[:6])}. Dillo all'utente in poche parole.")
    colonne = [*v.colonne, *(c for s in v.soglie for c in s.colonne if c not in v.colonne)]
    if strane := [(c.nome, s) for c in colonne for s in c.strane][:6]:
        fuori.append("- Caselle senza un numero preciso, non contate: " + "; ".join(f"«{s[:40]}» in «{n}»" for n, s in strane) + ". Dillo all'utente.")
    if lette := list(dict.fromkeys(x for c in colonne for x in c.lette))[:8]:
        fuori.append(f"- I voti scritti a meta' li ho letti cosi': {', '.join(lette)}. Dillo all'utente: se li conta in un altro modo la media cambia.")
    return "\n".join(fuori), servono[0] if len(servono) == 1 and v.sicuro and len(v.colonne) <= 3 and not any(c.lette for c in colonne) else []


def nota(testo: str, dati: bytes, nome: str, chiesto: str, oggi: datetime.date | None = None) -> tuple[str, list]:
    """(la nota per Jack, quello che la risposta deve dire). ("", []) = non c'e' niente da contare, o la domanda (o la tabella) si puo' intendere in piu' modi."""
    if not vuole(chiesto) or not isinstance(testo, str) or not isinstance(nome, str):
        return "", []
    try:
        d = quale_media.Domanda(chiesto, nome, oggi or _oggi())
        for d.esempi in (40, 8):
            if len(fatta := _i_conti(testo, dati, nome, chiesto, d)) == 2 and len(fatta[0]) <= 5000:   # mai tagliata: un numero a meta' e' un numero sbagliato
                return fatta
    except Exception:  # noqa: BLE001 - i conti in piu' sono un aiuto: il testo del file si legge lo stesso
        pass
    return "", []


def _i_conti(testo: str, dati: bytes, nome: str, chiesto: str, d: quale_media.Domanda) -> tuple[str, list]:
    pezzi, servono, vuoti = [], [], []
    prima = next((r.strip()[:120] for r in testo[:2000].splitlines()[:5] if r.strip() and " | " not in r and not re.search(r"[;\t]|,\S", r)), "")
    base = re.split(r"[\\/]", nome)[-1].rsplit(".", 1)[0].replace("_", " ").replace("-", " ")
    for titolo, righe, inglese, excel in _tavole(testo, dati, nome):
        if len(righe) < 3 or max(map(len, righe)) > 60:
            continue
        tavola = _Tavola(titolo, righe, inglese, excel, chiesto, (prima, base))
        if (fatto := _di_una(tavola, titolo if excel else "", d)) is None:
            return "", []
        if fatto[0].startswith("- ") and "nessuna riga di quel periodo" in fatto[0]:
            vuoti.append(fatto[0])
        elif fatto[0]:
            pezzi.append(fatto[0])
            servono = fatto[1]
    if len(pezzi) > 3 or not pezzi and not vuoti:
        return "", []
    if len(pezzi) > 1:
        servono = []
        pezzi.append("- Sono tabelle diverse: ognuno di questi conti vale per la sua, non per tutte insieme.")
    corpo = "\n".join(pezzi or vuoti[:1])
    esatti = "" if "Caselle senza un numero preciso" in corpo or "li ho letti cosi'" in corpo else ", esatti"
    return f"\n\nCONTI GIA' FATTI da Jack, riga per riga{esatti}: nella risposta usa questi numeri, senza rifarli a mente.\n" + corpo, servono


_A_META = re.compile(r"\b(?:lette le prime|letto solo l'inizio|letti i primi|non si sono potute leggere|non e' in questo testo)\b", _I)   # l'ultima: una pagina e' solo un'immagine (attachments.pagine_mute)


def _letto_a_meta(testo: str, nome: str, com_e_letto: str) -> bool:
    """«Lette le prime 200 pagine su 460»: i conti sarebbero quelli di un pezzo, dati per esatti. Un foglio Excel qui si rilegge intero dal file."""
    return not nome.lower().endswith((".xlsx", ".xlsm", ".xltx")) and bool(_A_META.search(com_e_letto) or re.search(r"\n\[Lette le prime \d+ pagine su \d+\]\s*$", testo[-120:]))


def tutti(testo: str, dati: bytes, nome: str, chiesto: str, com_e_letto: str = "") -> tuple[str, list]:
    """(i conti gia' fatti da mettere sotto a un documento letto, quello che la risposta deve dire): le battute di un copione, le medie, i totali."""
    if not isinstance(testo, str) or not testo:
        return "", []
    dati, nome, chiesto, com_e_letto = dati if isinstance(dati, bytes) else b"", *(x if isinstance(x, str) else "" for x in (nome, chiesto, com_e_letto))
    if _letto_a_meta(testo, nome, com_e_letto):
        return "", []
    n, servono = chi_parla.nota(testo, chiesto, nome)
    if n:
        return n, servono
    n, servono = nota(testo, dati, nome, chiesto)
    if n and not anche_il_totale(chiesto):   # «la massima in tutto 2.958» non l'ha chiesto nessuno
        return n, servono
    totali = somme.nota(testo, dati, nome, chiesto) if somme.vuole(chiesto) or somme.classifica(chiesto) else ""
    if totali and not n and chi_parla.battute(testo[:20_000])[0]:   # «in quanti messaggi si nomina Marta?»: una chat con le virgole non e' una tabella di 7 righe
        totali = ""
    if totali and not n and vuole(chiesto):   # la media che qui non si e' capita non la si dice dall'altra parte
        totali = "\n".join(r for r in totali.split("\n") if " in media al mese = " not in r)
    return totali + n or conta_righe.nota(testo, dati, nome, chiesto), servono


def servono_i_conti(chiesto) -> bool:
    return somme.vuole(chiesto) or somme.classifica(chiesto) or vuole(chiesto) or chi_parla.vuole(chiesto)


# ---- quando sta per rispondere

def segna(stato: dict, chiesto, servono: list) -> None:
    """I conti fatti su quello che ha appena letto."""
    if servono:
        stato.setdefault("conti_letti", []).append({"chiesto": chiesto, "servono": servono})
        del stato["conti_letti"][:-12]


_VOLTE = r"(?:volt[ae]|times?|mal|fois|vece?s?|vez(?:es)?)"
_CONTATE = r"(?:giorn[oi]|misur\w{1,8}|battut[ae]|messagg[io]|repliche|interventi|days?|lines?|messages?|readings?|tage?n?|nachrichten|jours?|repliques|dias?|mensajes?|mensagens|falas|righe|nott[ei]|nights?|spese|vot[oi])"
_CONTEGGIO = re.compile(r"quante volte|in quanti giorni|battut[ae] di|messagg[io] di")
_UNA_DATA = re.compile(r"\b\d{1,2}[/.-]\d{1,2}(?:[/.-]\d{2,4})?\b|\b\d{1,2}(?:°|\.|st|nd|rd|th)? (?:di |de |of )?(?:" + quale_media._M + r")\b|\b(?:" + quale_media._M + r") \d{1,2}(?:st|nd|rd|th)?\b|\b\d{1,2}:\d{2}\b|\b(?:il|l'|del|dell'|al|dal|le|el|dia|am|the) ?\d{1,2}(?=[ ,.;:)]|$)(?! ?(?:volt|giorn|misur|or[ae]\b))"
                        r"|\b(?:su|di|altr[ei]|ultim[ie]|of|von|sur|de|last) \d{1,4}\b(?! volt)")
_MAI = re.compile(r"\bmai\b|\bnessun\w*|\bnever\b|\bnone\b|\bnie\b|\bkein\w*|\bjamais\b|\baucun\w*|\bnunca\b|\bningun\w*|\bnenhum\w*|\bzero\b|\bnon (?:e|ha|sono|hai|ci)\b|\bnot once\b|\bno times\b")
_UNA = re.compile(r"\buna? (?:sol[oa] |unic[oa] )?(?:volta|giorno|riga|battuta|misura|messaggio|intervento|replica)\b|\bun[oa] sol[oa]\b|\bnur eine?[nr]?\b|\bune? seule?\b|\buma? so\b|\bonce\b|\bone\b|\beinmal\b|\bune (?:seule )?fois\b|\buna (?:sola )?vez\b|\buma (?:unica |so )?vez\b|\b(?:solo|soltanto|only|nur|seulement) (?:il|l'|la|on|am|le|el|in)\b")
_CIRCA = re.compile(r"(?:\bcirca|\bquasi|\babout|\baround|\balmost|\bapprox\w*|\bungefahr|\betwa|\bfast|\benviron|\bpresque|\bunos|\bunas|\bcasi|\bcerca de|\baproximad\w+|\bpoco (?:piu|meno) di|\bsu(?:i|l|lle)|~|≈)\s{0,2}(?:€|\$|£|i |gli |le |the )?\s?$")


def _letture(x: str) -> set[float]:
    """«8,670.5», «8.670,5», «8,671»: tutto quello che possono voler dire, in italiano e in inglese."""
    fuori = set()
    for a, b in ((".", ","), (",", ".")):
        intero = x.replace(a, "") if re.fullmatch(rf"\d{{1,3}}(?:{re.escape(a)}\d{{3}})+(?:{re.escape(b)}\d+)?", x) else x if a not in x else None
        if intero is not None and re.fullmatch(rf"\d+(?:{re.escape(b)}\d+)?", intero):
            fuori.add(float(intero.replace(b, ".")))
    return fuori


def _detto(valore: float, risposta: str, nome: str = "", scritto: str = "") -> bool:
    """Quel numero nella risposta c'e', anche arrotondato o a parole («tre volte», «mai», «sette ore e mezza», «2,3 gradi sotto zero»). Vale anche un altro dei numeri giusti, quando la domanda si puo' leggere in due modi."""
    if any(_detto(altro, risposta, nome, "") for altro in getattr(valore, "oppure", ())):
        return True
    if valore - valore:   # infinito
        return True
    t = " ".join(liscio(conti_detti.cifre(risposta[:20_000].replace("’", "'"))).split())
    if _CONTEGGIO.match(nome):
        return _contato(int(valore), t, nome)
    if re.fullmatch(r"\d+:\d\d", scritto):   # le ore: valore sono minuti
        return _in_ore(valore, t)
    for m in re.finditer(r"(?<![\d.,/:])(?P<s>[-−–] ?)?(?P<n>\d(?:[\d.,]{0,14}\d)?)(?![\d/:])", t):
        prima, dopo = t[max(0, m.start() - 24):m.start()], t[m.end():m.end() + 26]
        sotto = bool(re.match(r" ?(?:°c?|gradi|degrees|grad|degres|grados|graus)? ?(?:sotto|below|unter|en dessous de|bajo|abaixo de) ?(?:lo )?(?:0|zero|null|cero)\b", dopo) or re.search(r"\bmeno $|\bminus $|\bmoins $|\bmenos $", prima))
        meno = sotto or bool(m["s"]) and (not prima.strip() or not re.search(r"[\d%°€a-z]$", prima) or prima.endswith((" ", "(")) and not re.search(r"\d ?$", prima))
        if meno != (valore < 0) and round(valore, 2):
            continue
        for n in _letture(m["n"]):
            v = abs(valore)
            if any(abs(n - round(v, d)) < 1e-9 for d in (1, 2, 3)) or abs(n - v) < 0.0051 or abs(n - float(_tondo(v, 2))) < 1e-9:
                return True
            if abs(n - round(v)) < 1e-9 and (v >= 20 or _CIRCA.search(prima)) or abs(n - v) <= 0.015 * v and _CIRCA.search(prima):
                return True
    return False


def _in_ore(minuti: float, t: str) -> bool:
    """7:15, 7.15, 7h15, «7 ore e 15 minuti», «7 ore e un quarto», 7,25 ore, 435 minuti."""
    m = round(minuti)
    ore, resto = m // 60, m % 60
    modi = [rf"\b{ore}[:.]{resto:02d}\b", rf"\b{ore} ?h(?:ours?|rs?|eures?|oras?)? ?(?:and |et |y |e )?{resto:02d}\b", rf"\b{ore} ?(?:ore|ora|h|hours?|hrs?|stunden?|std|heures?|horas?)\.? ?(?:e |ed |and |und |et |y )?0?{resto} ?(?:m|min|')"]
    if resto == 0:
        modi.append(rf"(?<![\d:.,]){ore} ?(?:ore|ora|h|hours?|stunden?|heures?|horas?)\b(?! (?:e|and|und|et|y) (?:\d|mezz|un quarto|half|halb|demi|media|meia))")
    for quanto, come in ((30, r"mezz[oa]|a half|half|halb|demie?|media|meia"), (15, r"un quarto|a quarter|quarter|un quart|un cuarto|um quarto"), (45, r"tre quarti|3 quarti|three quarters|trois quarts")):
        if resto == quanto:
            modi.append(rf"\b{ore} ?(?:ore|ora|h|hours?|stunden?|heures?|horas?)? ?(?:e|and|und|et|y) (?:{come})\b")
    if any(re.search(x, t) for x in modi) or resto == 0 and re.search(rf"\b{ore}:00\b", t):
        return True
    for x in re.finditer(r"(?<![\d.,/:])(\d{1,4}(?:[.,]\d{1,2})?) ?(ore|ora|h|hours?|stunden?|heures?|horas?|min\w*)\b", t):
        n = float(x[1].replace(",", "."))
        if abs(n - minuti) < 1 if x[2].startswith("min") else any(abs(n - round(minuti / 60, k)) < 1e-9 for k in (1, 2)) or _CIRCA.search(t[max(0, x.start() - 24):x.start()]) and abs(n * 60 - minuti) <= 10:
            return True
    return False


def _contato(n: int, t: str, nome: str) -> bool:
    """«Tre volte: il 4, il 14 e il 18». «Quattro volte: il 3, l'8…» non dice tre, anche se un 3 c'e'."""
    volte = {int(m[1]) for m in re.finditer(rf"(?<![\d.,/:])(?<!su )(?<!di )(?<!of )(\d{{1,6}}) ?{_VOLTE}\b", t)}
    volte |= {k for k, r in ((1, r"\bonce\b|\beinmal\b|\buna (?:sola |unica )?volta\b|\bune (?:seule )?fois\b|\buna (?:sola )?vez\b|\buma (?:unica |so )?vez\b"), (2, r"\btwice\b|\bzweimal\b"), (3, r"\bdreimal\b")) if re.search(r, t)}
    if volte and re.match(r"quante volte", nome):
        return n in volte
    if contate := {int(m[1]) for m in re.finditer(rf"(?<![\d.,/:])(?<!su )(?<!di )(?<!of )(?<!altre )(?<!altri )(?<!ultimi )(?<!last )(\d{{1,6}}) ?{_CONTATE}\b", t)}:
        if n in contate:
            return True
    soglie = set(re.findall(r"\d+", nome))
    if str(n) in soglie:   # «tre consegne hanno superato i 3 giorni»: il secondo 3 e' quello della domanda
        t, soglie = re.sub(rf"\b(?:di|sopra|oltre|sotto|almeno|superat\w*|super\w*|i|gli|le|la|il|ai|agli|alle|than|over|above|under|below|least|als|uber|unter|mindestens|de|moins|menos|que|da) {n}\b", " ", t), soglie - {str(n)}
    altri = {int(x) for x in re.findall(r"(?<![\d.,/:])(\d{1,6})(?![\d/:]|[.,]\d)", _UNA_DATA.sub(" ", t)) if x not in soglie}
    return n in altri or n == 0 and bool(_MAI.search(t)) and not (volte | contate) - {0} or n == 1 and bool(_UNA.search(t))


def _sbagliati(stato: dict, chiesto, risposta: str) -> list:
    if not isinstance(risposta, str):
        return []
    miei = [c for c in stato.get("conti_letti") or [] if c["chiesto"] == chiesto]
    if not miei or len({str(c["servono"]) for c in miei}) != 1:
        return []
    return [(n, v, s) for n, v, s in miei[0]["servono"] if not _detto(v, risposta, n, s)]


def a_mente(stato: dict, chiesto, risposta: str) -> str:
    """Il numero che sta per dire non e' quello che viene dalle righe. "" = va bene, o non c'era niente da contare."""
    if not _sbagliati(stato, chiesto, risposta):
        return ""
    servono = next(c["servono"] for c in stato["conti_letti"] if c["chiesto"] == chiesto)
    return "I conti fatti dal programma, riga per riga, sono questi: " + "; ".join(f"{n} = {s}" for n, _v, s in servono) + ". Nella tua risposta non ci sono tutti, o sono diversi. Riscrivila con questi numeri."


# Come si dice in fondo alla risposta, nella lingua di chi ha chiesto. {0} e' la colonna, {1} il numero della soglia.
_IN_FONDO = {
    "en": ("I double-checked the figures row by row: ", {"la media di": "average of {0}", "la media al giorno di": "daily average of {0}", "la media al mese di": "monthly average of {0}", "la media ponderata di": "weighted average of {0}", ">": "times {0} is above {1}", "<": "times {0} is below {1}",
                                                          ">=": "times {0} is {1} or more", "<=": "times {0} is {1} or less", "battute di": "lines spoken by {0}", "messaggi di": "messages from {0}"}),
    "de": ("Ich habe Zeile für Zeile nachgerechnet: ", {"la media di": "Durchschnitt von {0}", "la media al giorno di": "Tagesdurchschnitt von {0}", "la media al mese di": "Monatsdurchschnitt von {0}", "la media ponderata di": "gewichteter Durchschnitt von {0}", ">": "wie oft {0} über {1} liegt",
                                                        "<": "wie oft {0} unter {1} liegt", ">=": "wie oft {0} mindestens {1} ist", "<=": "wie oft {0} höchstens {1} ist", "battute di": "Repliken von {0}", "messaggi di": "Nachrichten von {0}"}),
    "fr": ("J'ai revérifié les calculs ligne par ligne : ", {"la media di": "moyenne de {0}", "la media al giorno di": "moyenne par jour de {0}", "la media al mese di": "moyenne par mois de {0}", "la media ponderata di": "moyenne pondérée de {0}", ">": "nombre de fois où {0} dépasse {1}",
                                                             "<": "nombre de fois où {0} est en dessous de {1}", ">=": "nombre de fois où {0} est d'au moins {1}", "<=": "nombre de fois où {0} est d'au plus {1}", "battute di": "répliques de {0}", "messaggi di": "messages de {0}"}),
    "es": ("He comprobado los cálculos fila por fila: ", {"la media di": "media de {0}", "la media al giorno di": "media al día de {0}", "la media al mese di": "media al mes de {0}", "la media ponderata di": "media ponderada de {0}", ">": "veces que {0} está por encima de {1}",
                                                          "<": "veces que {0} está por debajo de {1}", ">=": "veces que {0} es {1} o más", "<=": "veces que {0} es {1} o menos", "battute di": "frases de {0}", "messaggi di": "mensajes de {0}"}),
    "pt": ("Verifiquei as contas linha por linha: ", {"la media di": "média de {0}", "la media al giorno di": "média por dia de {0}", "la media al mese di": "média por mês de {0}", "la media ponderata di": "média ponderada de {0}", ">": "vezes que {0} está acima de {1}",
                                                      "<": "vezes que {0} está abaixo de {1}", ">=": "vezes que {0} é {1} ou mais", "<=": "vezes que {0} é {1} ou menos", "battute di": "falas de {0}", "messaggi di": "mensagens de {0}"}),
}
_SCENE = {"en": ("act", "scene"), "de": ("Akt", "Szene"), "fr": ("acte", "scène"), "es": ("acto", "escena"), "pt": ("ato", "cena")}
_ETICHETTA = re.compile(r"(la media(?: al giorno| al mese| ponderata)? di|battute di|messaggi di) («.+»|[^()]+?)(?: \((?:(?:atto (\d+) ?)?(?:scena (\d+))?|(\d+)/(\d+)/(\d{4}))\))?|quante volte («.+») e' (?:(sopra|sotto) (\S+)|da (\S+) in (su|giu'))")


def _tradotta(lingua: str, nome: str, scritto: str) -> str:
    """«la media di «Massima»» = 134, in inglese: «average of «Massima» = 134»."""
    m = _ETICHETTA.fullmatch(nome)
    if not m:
        return ""
    frasi = _IN_FONDO[lingua][1]
    numeri = (lambda x: x.translate(str.maketrans(".,", ",."))) if lingua == "en" else (lambda x: x)
    if m[1]:
        dove = f"{int(m[7])}-{int(m[6]):02d}-{int(m[5]):02d}" if m[5] else ", ".join(f"{n} {x}" for n, x in zip(_SCENE[lingua], (m[3], m[4])) if x)
        return f"{frasi[m[1]].format(m[2])}{f' ({dove})' if dove else ''} = {numeri(scritto)}"
    return f"{frasi[{'sopra': '>', 'sotto': '<', 'su': '>='}.get(m[9] or m[12], '<=')].format(m[8], numeri(m[10] or m[11]))} = {scritto}"


def verita(stato: dict, chiesto, risposta: str) -> str:
    """Gliel'ha detto il controllo e ne dice un altro: quello giusto lo scrive il codice, nella lingua di chi ha chiesto. Solo i numeri che mancano o sono diversi."""
    if not (servono := _sbagliati(stato, chiesto, risposta)):
        return ""
    from . import voce
    forse = quale_media._che_lingue(quale_media._liscia(str(chiesto)))   # il portoghese somiglia troppo all'italiano per voce.py
    lingua = voce.lingua_certa(str(chiesto)) or (next(iter(forse)) if len(forse) == 1 and "it" not in forse else "") or voce.lingua_certa(risposta[:2000]) or ("" if "it" in forse else "altra")
    if not lingua:
        return "Ho ricontrollato i conti riga per riga: " + "; ".join(f"{n} = {s}" for n, _v, s in servono).replace("e' ", "è ").replace("giu'", "giù") + "."
    if lingua not in _IN_FONDO or not all(dette := [_tradotta(lingua, n, s) for n, _v, s in servono]):
        return ""
    return _IN_FONDO[lingua][0] + "; ".join(dette) + "."
