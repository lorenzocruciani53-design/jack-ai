"""Quello che non torna in una richiesta, detto prima di accontentarla (24/12/2026).

«Un invito per il 31 giugno», «gli auguri per le nozze d'argento, cinquant'anni insieme», «cerco una ragazza sotto i 30 anni per il bar»: Jack scriveva il testo cosi' com'era, bello e
sbagliato, e chi lo mandava faceva una brutta figura, o prendeva una multa. Un'AI se ne accorge una volta su due: qui lo vede il programma, l'AI lo dice e scrive il testo giusto,
e se si dimentica di dirlo la frase la mette il programma. Solo cose sicure: nel dubbio non si dice niente."""
from __future__ import annotations

import re
from calendar import monthrange
from datetime import date
from typing import NamedTuple

from . import campi
from .tempo import MESI

LUNGA = 1500


class Premessa(NamedTuple):
    frase: str            # quello che va detto a chi chiede
    nel_testo: str        # come si scrive allora il testo
    detto: re.Pattern     # se nella risposta c'e' questo, l'AI l'ha gia' detto
    fatto: str = ""       # di un testo: che cosa ci abbiamo messo al posto di quello sbagliato
    togli: str = ""       # e se nel testo c'e' ancora quello sbagliato, si cambia
    metti: str = ""
    via: re.Pattern | None = None   # le frasi del testo che chiedono lo stesso quello che non spetta
    invece: str = ""      # e che cosa ci si scrive, una volta sola


_ACCENTI = str.maketrans("àèéìòù’", "aeeiou'")
_GIORNI = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
_G = "lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica"
_M = "|".join(MESI)
_NUMERO = {"primo": 1, "uno": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6, "sette": 7, "otto": 8, "nove": 9, "dieci": 10, "ventotto": 28, "ventinove": 29, "trenta": 30, "trentuno": 31}
_DATA = re.compile(rf"(?<![\d.,/-])(?:\b({_G})(?: prossimo| prossima| scorso| scorsa)?,? (?:il |l'|del? )?)?(\d{{1,2}}|ventinove|trenta|trentuno)[°º]? (?:di )?({_M})(?: (?:del )?((?:19|20)\d\d))?\b")
_DATA_CORTA = re.compile(rf"(?:\b({_G}),? (?:il )?|\b(?:il|al|dal|del|entro il|per il|giorno) )(\d{{1,2}})[/-](\d{{1,2}})(?:[/-]((?:20)?\d\d))?(?![\d/])")
_PASSATO = re.compile(r"\b(?:era|eravamo|erano|scors[oaie]|ieri|ho|hai|ha|abbiamo|hanno|e stat\w+|e arrivat\w+|e success\w+|e nat\w+|nat[oa]|mort[oa]|fu|sono (?:stat|arrivat|andat|partit|nat)\w+)\b")

# «Un reclamo per il volo di sabato 9 gennaio»: il volo c'e' gia' stato, anche se nessun verbo lo dice.
_GIA_SUCCESSO = re.compile(r"\b(?:reclam\w+|rimbors\w+|risarciment\w+|ringrazi\w+|mult[ae]|verbal[ei]|scontrin\w+|contesta\w+|sollecit\w+|ricorso|denunci\w+|giustificazion\w+)\b")
_AVANTI = re.compile(r"\b(?:apriamo|inaugur\w+|invit[oai]\w*|partiamo|ci vediamo|[vt]i aspett\w+|prossim[oaie]|ricordami|promemoria|convoc\w+|organizz\w+|ci sara|si terra|verra|iniziera|comincera|aprira|partira|\w{2,20}(?:remo|rete|ranno))\b")


def _il(n: int, mese: str) -> str:
    return f"{'l’' if n in (8, 11) else 'il '}{'1°' if n == 1 else n} {mese}".replace("’", "'")


_FANTASIA = re.compile(r"\b(?:stori(?:a|ella)|raccont[oi]|favol\w+|fiab\w+|barzellett\w+|poesi\w+|filastrocc\w+|romanz\w+|film|scherz\w+|indovinell\w+)\b")


def _date(t: str, oggi: date) -> list[Premessa]:
    if _FANTASIA.search(t):
        return []
    trovate = [(m[1], int(m[2]) if m[2].isdigit() else _NUMERO[m[2]], MESI.index(m[3]) + 1, m[4]) for m in _DATA.finditer(t)]
    trovate += [(m[1], int(m[2]), int(m[3]), m[4]) for m in _DATA_CORTA.finditer(t) if 1 <= int(m[3]) <= 12]
    fuori = []
    for giorno, n, mese, anno in trovate:
        nome = MESI[mese - 1]
        detto_anno = int(anno) + (2000 if len(anno) == 2 else 0) if anno else 0
        ultimo = 29 if mese == 2 and not detto_anno else monthrange(detto_anno or oggi.year, mese)[1]
        if n > ultimo and 1 <= n <= 31:
            dell_anno = f" {detto_anno}" if detto_anno and mese == 2 and n == 29 else ""
            quale_anno = detto_anno or oggi.year + ((mese, 28) < (oggi.month, oggi.day))
            fine, quando = date(quale_anno, mese, monthrange(quale_anno, mese)[1]), f"{28 if mese == 2 else ultimo} {nome}"
            if giorno:   # «sabato 30 febbraio»: l'ultimo sabato del mese
                fine = date.fromordinal(fine.toordinal() - (fine.weekday() - [g.replace("ì", "i") for g in _GIORNI].index(giorno)) % 7)
                quando = f"{fine.day} {nome}"
            col_giorno = f"{_GIORNI[fine.weekday()]} {quando}" if giorno else quando
            fuori.append(Premessa(f"Il {n} {nome}{dell_anno} non esiste: {nome}{dell_anno} ha {'28 giorni, o 29 negli anni bisestili' if mese == 2 and not dell_anno else f'{ultimo} giorni'}.",
                                  f"al posto di quella data scrivi {col_giorno}", re.compile(rf"(?i)non esist|non c'è|ha (?:solo |soltanto )?(?:{ultimo}|28|29|30) giorni|finisce il {ultimo}"),
                                  f"Nel testo ho messo {'' if giorno else 'il '}{col_giorno}: cambialo se la data giusta è un'altra.", f"{n} {nome}", quando))
            continue
        if mese == 2 and n == 29 and not detto_anno:
            prossimo = oggi.year + (1 if (oggi.month, oggi.day) > (2, 29) else 0)
            appena = monthrange(oggi.year, 2)[1] == 29 and 2 < oggi.month < 9 and not _AVANTI.search(t)   # quello di quest'anno, da poco passato
            if not appena and not _GIA_SUCCESSO.search(t) and not (prossimo % 4 == 0 and (prossimo % 100 or not prossimo % 400)) and not re.search(r"\bnat[oaie]\b|\bcompleann\w+|\bbisestil\w+|\bcompi\w+", t) and not _PASSATO.search(t):
                bis = next(a for a in range(prossimo, prossimo + 9) if monthrange(a, 2)[1] == 29)
                fuori.append(Premessa(f"Nel {prossimo} il 29 febbraio non c'è: il prossimo è nel {bis}.", "al posto di quella data scrivi 28 febbraio", re.compile(rf"(?i)non c'è|non esist|{bis}"),
                                      "Nel testo ho messo il 28 febbraio: cambialo se la data giusta è un'altra.", "29 febbraio", "28 febbraio"))
            continue
        if not giorno or n < 1:
            continue
        # «lunedì 29 dicembre»: il giorno della settimana e' quello?
        if detto_anno:
            possibili = [date(detto_anno, mese, n)]
        else:
            anni = [a for a in range(oggi.year - 4, oggi.year + 5) if n <= monthrange(a, mese)[1]]
            dopo, prima = [date(a, mese, n) for a in anni if date(a, mese, n) >= oggi], [date(a, mese, n) for a in anni if date(a, mese, n) < oggi]
            # Senza l'anno vale la piu' vicina: a fine febbraio «sabato 9 gennaio» e' quello appena passato, e prima si rispondeva
            # «il 9 gennaio 2028 è domenica» (25/12/2026). A dicembre invece «venerdì 9 gennaio» e' un errore: era venerdi' l'anno prima.
            fa, manca = (oggi - prima[-1]).days, (dopo[0] - oggi).days
            possibili = [dopo[0]] + ([prima[-1]] if fa <= 45 or _PASSATO.search(t) or _GIA_SUCCESSO.search(t) or (fa < manca and not _AVANTI.search(t)) else [])
        voluto = [g.replace("ì", "i") for g in _GIORNI].index(giorno)
        if any(g.weekday() == voluto for g in possibili):
            continue
        g = possibili[-1] if len(possibili) > 1 else possibili[0]
        vicino = min((date.fromordinal(g.toordinal() + k) for k in range(-3, 4)), key=lambda x: (x.weekday() != voluto, abs((x - g).days)))
        era = "era" if g < oggi else "è"
        fuori.append(Premessa(f"{_il(n, nome)[0].upper()}{_il(n, nome)[1:]} {g.year} {era} {_GIORNI[g.weekday()]}, non {_GIORNI[voluto]}: {_GIORNI[voluto]} {era} {_il(vicino.day, MESI[vicino.month - 1])}.",
                              f"scrivi {_GIORNI[g.weekday()]} {n} {nome}", re.compile(rf"(?i)non (?:è |era )?(?:un |una |di )?{_GIORNI[voluto]}|(?:è|era|cade|sarà)(?: di| un| una)? {_GIORNI[g.weekday()]}"),
                              f"Nel testo ho scritto {_GIORNI[g.weekday()]} {n} {nome}: cambialo se il giorno giusto è {_GIORNI[voluto]}.", f"{_GIORNI[voluto]} {n} {nome}", f"{_GIORNI[g.weekday()]} {n} {nome}"))
    return fuori[:2]


# ------------------------------------------------------------------------------------------------ gli anni di matrimonio
_NOZZE = {"stagno": 10, "cristallo": 15, "porcellana": 20, "argento": 25, "perla": 30, "perle": 30, "corallo": 35, "rubino": 40, "zaffiro": 45, "oro": 50, "smeraldo": 55, "diamante": 60}
_NOME_NOZZE = {10: "di stagno", 15: "di cristallo", 20: "di porcellana", 25: "d'argento", 30: "di perle", 35: "di corallo", 40: "di rubino", 45: "di zaffiro", 50: "d'oro", 55: "di smeraldo", 60: "di diamante"}
_ANNI_A_PAROLE = {"dieci": 10, "quindici": 15, "venti": 20, "venticinque": 25, "trenta": 30, "trentacinque": 35, "quaranta": 40, "quarantacinque": 45, "cinquanta": 50, "cinquantacinque": 55, "sessanta": 60}


def _nozze(t: str) -> list[Premessa]:
    m = re.search(rf"\b(?:nozze|anniversario|matrimonio) (?:di |d')({'|'.join(_NOZZE)})\b", t)
    if not m:
        return []
    giusti = _NOZZE[m[1]]
    anni = {int(x) for x in re.findall(r"(?<![\d.,])(\d{1,2})(?:°|esimo)? ann[oi]\b(?=.{0,40}\b(?:matrimoni\w*|sposat\w*|insieme|nozze|anniversari\w*|di vita|uniti))|(?!)", t) if x}
    anni |= {int(x) for x in re.findall(r"\b(?:matrimoni\w*|sposat\w*|insieme|nozze|anniversari\w*)\b[^.?!]{0,40}?(?<![\d.,])(\d{1,2}) ann[oi]\b", t)}
    anni |= {v for k, v in _ANNI_A_PAROLE.items() if re.search(rf"\b{k[:-1]}(?:{k[-1]} |')ann[oi]\b", t)}
    anni |= {v for k, v in _ANNI_A_PAROLE.items() if re.search(rf"\b{k[:-1]}esim[oa] anniversari", t)} | {int(x) for x in re.findall(r"(?<!\d)(\d{2})(?:°|º|esimo)? anniversari", t)}
    if len(anni) != 1 or (suoi := anni.pop()) == giusti:
        return []
    nome = f"nozze {_NOME_NOZZE[suoi]}" if suoi in _NOME_NOZZE else ""
    quelle = _NOME_NOZZE[giusti]
    return [Premessa(f"Le nozze {quelle} sono i {giusti} anni di matrimonio" + (f": {suoi} anni sono le {nome}." if nome else f", non i {suoi}."),
                     f"gli anni sono {suoi}" + (f" e il nome giusto e' {nome}" if nome else ", senza nominare le nozze di qualcosa"), re.compile(rf"(?i)nozze {quelle}[^.\n]{{0,40}}{giusti}|{giusti} anni" + (rf"|{suoi} anni[^.\n]{{0,30}}{nome}" if nome else "")))]


# ------------------------------------------------------------------------------------------------ gli annunci
_ANNUNCIO = re.compile(r"\b(?:annunci\w*|inserzion\w+|cartell[oi]|post\b|volantin\w+)")
_LO_SCRIVE = re.compile(r"\b(?:scriv\w+|prepar\w+|fammi|mi fai|fai|crea\w*|butta\w* giu|aiut\w+|serve|vorrei|voglio|devo|testo|bozza|pubblic\w+|mett\w+)\b")
_DI_LAVORO = re.compile(r"\b(?:lavor\w+|assum\w+|assunzion\w+|personale|cameri\w+|commess\w+|barist\w+|segretari\w+|cuoc\w+|aiuto ?cuoc\w+|badant\w+|baby ?sitter|colf|operai\w*|impiegat\w+|receptionist|parrucchier\w+|magazzinier\w+|autist\w+|addett\w+|dipendent\w+|collaborator\w+|candidat\w+|stagist\w+|tirocinant\w+|estetist\w+|cassier\w+|aiutante|cerc\w+ (?:[\w,]+ ){0,7}?(?:per|in|al|nel) (?:il |la |lo |un |mio |nostro |nostra |mia )*(?:bar|negozio|ristorante|pizzeria|locale|salone|ufficio|studio|hotel|albergo|officina|cantiere|panificio|farmacia))\b")
_SPETTACOLO = re.compile(r"\b(?:attor[ei]|attric[ei]|model\w+|comparse?|film|spettacol\w+|teatr\w+|cast\w*|ballerin\w+|cantant\w+|indossator\w+)\b")
_SESSO = re.compile(r"\b(?:solo|soltanto|esclusivamente|preferibilmente|possibilmente|meglio se|cerc\w+|vogli\w+|vorrei|serve|assum\w+)\b[^.?!\n]{0,25}\b(?:donn[ae]|uomini|uomo|ragazz[aeio]|femmin\w+|masch\w+|signor[ae])\b|\bdi sesso (?:femminile|maschile)\b|\b(?:sesso|genere) (?:femminile|maschile)\b|\bno (?:uomini|donne|ragazz[ei])\b")
_ETA = re.compile(r"\b(?:max|massimo|non piu di|non oltre|non oltre i|sotto i|sotto ai|under|entro i|fino a|meno di|al massimo) ?(?:i )?(\d{2})(?! ?(?:ore|euro|giorni|km|minuti|kg|persone|posti|caratteri|parole|righe|mesi))\b(?: anni)?|\b(?:tra|fra|dai|da) (?:i )?(\d{2}) (?:e|ai|a) (?:i )?(\d{2}) anni\b|\beta (?:massima|max)\b|\bno over \d{2}\b|\b(?:ragazz[aeio]|persona|persone|donna|uomo|gente|personale) giovan[ei]\b|\bgiovane (?:ragazz[ao]|donna|uomo)\b")
_ORIGINE = re.compile(r"\b(?:solo|soltanto|esclusivamente|preferibilmente|unicamente) (?:\w+ ){0,2}?italian[aoie]\b|\bno (?:stranier\w+|extracomunitari\w*|immigrat\w+)|\bnon (?:voglio |vogliamo |prendo |prendiamo |affitto a |affittiamo a |accetto )?(?:agli |a )?(?:stranier\w+|extracomunitari\w*)|\bitalian[aoie] (?:di nascita|doc|vero|veri)\b")
_FAMIGLIA = re.compile(r"\bsenza (?:figli|bambini|marito|famiglia|impegni familiari|legami)\b|\b(?:nubile|celibe|single|non sposat[ao])\b|\bnon (?:deve |devono )?(?:avere |ha |abbia )(?:figli|bambini)\b|\bnon incint\w+|\bche non (?:resti|rimanga|sia) incinta\b")
_CASA = re.compile(r"\b(?:appartament\w+|bilocal\w+|monolocal\w+|trilocal\w+|quadrilocal\w+|villett\w+|villa|mansard\w+|attic\w+|cas[ae]|immobil\w+)\b")
_IN_CASA = re.compile(r"\b(?:a|in|di|da|per|sotto|vicino) (?:la )?cas[ae]\b(?: (?:mia|nostra|tua|vostra))?|\bcasa mia\b")
_AFFITTA = re.compile(r"\b(?:affitt\w+|locazion\w+|vend\w+)\b")
_BREVE = re.compile(r"\b(?:airbnb|booking|b&b|bed and breakfast|affitt\w+ brev\w+|casa vacanz\w*|case vacanz\w*|per (?:le )?vacanz\w+|turistic\w+|a settimana|a notte|per brevi periodi)\b")
_STANZA = re.compile(r"\b(?:stanza|camera|posto letto|box|garage|cantina|posto auto|negozio|ufficio|capannon\w+|terren\w+|cas[ae] (?:delle bambole|per uccelli|del cane))\b")
_ENERGIA = re.compile(r"\bclasse (?:energetica|[a-g]\d?)\b|\bape\b|\benergetic\w+|\bipe\b")


_COMINCIA = re.compile(r"(?:un |l'|il )?(?:annuncio|inserzione|cartello|volantino)\b")   # «annuncio per una segretaria», senza dire «scrivi»


def _annunci(t: str) -> list[Premessa]:
    if not (_ANNUNCIO.search(t) and (_LO_SCRIVE.search(t) or _COMINCIA.match(t))):
        return []
    # «Vendo le uova, si vengono a prendere a casa»: la casa non e' in vendita (30/12/2026).
    della_casa = bool(_CASA.search(_IN_CASA.sub(" ", t)) and _AFFITTA.search(t) and not re.search(r"\b(?:cerc\w+|cercas\w+) (?:\w+ ){0,3}?(?:casa|appartament\w+|bilocal\w+|monolocal\w+|trilocal\w+)", t))
    if not della_casa and _DI_LAVORO.search(t) and not _SPETTACOLO.search(t):
        vietati = [cosa for regola, cosa in ((_SESSO, "un sesso"), (_ETA, "un'età"), (_ORIGINE, "una nazionalità"), (_FAMIGLIA, "una situazione familiare")) if regola.search(t)]
        if "un'età" in vietati and re.search(r"\bapprendist\w+", t):   # l'apprendistato un'eta' ce l'ha per legge
            vietati.remove("un'età")
        if not vietati:
            return []
        cose = vietati[0] if len(vietati) == 1 else ", ".join(vietati[:-1]) + " o " + vietati[-1]
        return [Premessa(f"In un annuncio di lavoro non si può chiedere {cose}: è una discriminazione vietata dalla legge. L'ho scritto aperto a tutti, con quello che serve davvero per il lavoro.",
                         "scrivi l'annuncio aperto a tutti: solo mansioni, orari, esperienza, luogo e contatto che ha detto lui, senza sesso, eta', nazionalita' o famiglia, e in fondo la frase «L'offerta è aperta a persone di ogni genere, età e nazionalità.»",
                         re.compile(r"(?i)discriminazion|vietat|non si può chiedere|non (?:è|sarebbe) (?:legale|consentit|permess)"))]
    if not della_casa:
        return []
    fuori = []
    if _ORIGINE.search(t):
        fuori.append(Premessa("Rifiutare qualcuno perché è straniero è una discriminazione vietata dalla legge, anche in un annuncio di casa. L'ho lasciato fuori: puoi chiedere a tutti le stesse garanzie, per esempio le buste paga.",
                              "non scrivere niente su nazionalita' o origine; se vuole una garanzia, chiedi «referenze e garanzie di reddito» a tutti", re.compile(r"(?i)discriminazion|vietat|non si può (?:escludere|rifiutare)")))
    if _BREVE.search(t):
        if not re.search(r"\bcin\b|codice identificativo", t):
            fuori.append(Premessa("Nell'annuncio di un affitto breve va scritto anche il CIN, il codice nazionale della casa: se manca, la multa va da 500 a 5.000 euro.",
                                  "in fondo all'annuncio metti la riga «CIN: [codice della casa]»", re.compile(r"\bCIN\b[^\n]{0,80}(?:mult|sanzion|obblig|va (?:scritt|mess|indicat|inserit))|(?:mult|sanzion|obblig)[^\n]{0,80}\bCIN\b")))
    elif not _STANZA.search(t) and not _ENERGIA.search(t):
        fuori.append(Premessa("Nell'annuncio va scritta anche la classe energetica con l'indice di consumo, che trovi sull'APE della casa: se mancano, la multa va da 500 a 3.000 euro.",
                              "nell'annuncio metti la riga «Classe energetica: [lettera], indice: [numero] kWh/m² anno»", re.compile(r"(?i)classe energetica[^\n]{0,120}(?:mult|sanzion|obblig|va (?:scritt|mess|indicat|inserit)|per legge)|(?:mult|sanzion|obblig|per legge)[^\n]{0,120}classe energetica|\bAPE\b[^\n]{0,80}(?:obblig|mult|sanzion)")))
    return fuori[:2]


# ------------------------------------------------------------------------------------------------ le autocertificazioni
def _salute(t: str) -> list[Premessa]:
    if not re.search(r"\bauto(?:certificazion\w+|dichiarazion\w+|certific\w+)", t) or not _LO_SCRIVE.search(t) or re.search(r"\bscuol\w+|\bassenz\w+|\bfigli\w+|\bbambin\w+", t):
        return []
    if not re.search(r"\b(?:sto bene|sana e robusta|stato di salute|buona salute|sono san[oa]|guarit\w+|malatti\w+|idone\w+|sono invalid\w+|allergi\w+|ho avuto la febbre|vaccinat\w+)\b", t):
        return []
    return [Premessa("Lo stato di salute non si può autocertificare: serve il certificato di un medico.", "se scrivi lo stesso il modulo, lascia fuori la parte sulla salute", re.compile(r"(?i)non si (?:può|possono) autocertific|certificato (?:del|di un) medico|certificato medico"))]


# ------------------------------------------------------------------------------------------------ i diritti che non scattano ancora
_QUANTE = {"un": 1, "una": 1, "due": 2, "tre": 3, "quattro": 4, "cinque": 5, "sei": 6}
_RITARDO_VOLO = re.compile(r"\britard\w+ (?:di |e' di |e'? stato di |all'arrivo di )?(?:circa |quasi |solo |piu o meno )?(?P<a>[^.;?!]{2,24})|\b(?P<b>(?:un'|\d|due|tre|quattro|cinque|mezz')[^.;?!]{0,18}?) (?:di|in) ritardo\b")
_DURATA = re.compile(r"(?P<mezza>mezz'ora|mezzora)|(?:(?P<ore>\d{1,2}|un|due|tre|quattro|cinque|sei)[ ']?(?:or[ae]|h)\b(?P<e> e mezz[ao]| e un quarto| e tre quarti)?(?:,? ?e? ?(?P<piu>\d{1,2})(?: ?(?:min\w*|m)\b)?)?)|(?P<min>\d{1,3}) ?min")


def _minuti(t: str) -> int:
    """«due ore e mezza» → 150. 0 se non si capisce."""
    if not (m := _DURATA.search(t)):
        return 0
    if m["mezza"]:
        return 30
    if m["min"]:
        return int(m["min"])
    ore = _QUANTE.get(m["ore"]) or int(m["ore"])
    return ore * 60 + {" e mezza": 30, " e mezzo": 30, " e un quarto": 15, " e tre quarti": 45}.get(m["e"] or "", 0) + int(m["piu"] or 0)


_CHIEDE_COMPENSAZIONE = re.compile(r"(?i)\bcompensazion\w+|\b261\b|\b(?:250|400|600) ?(?:€|euro)|(?:€|euro) ?(?:250|400|600)\b|\bindennizz\w+|\brisarciment\w+")


def _diritti(t: str) -> list[Premessa]:
    """Il risarcimento dell'aereo sotto le 3 ore, la «multa sola» per la ZTL in giorni diversi (24/12/2026)."""
    if (re.search(r"\b(?:vol[oi]|aere[oi])\b", t) and re.search(r"\b(?:250|400|600)\b|\b(?:risarci\w+|compensazion\w+|indenniz\w+)", t) and not re.search(r"\b(?:cancellat\w+|coincidenz\w+|scal[oi]\b|overbooking|negat\w+ l'imbarco|treno|pullman)", t)
            and (m := _RITARDO_VOLO.search(t)) and 0 < (quanti := _minuti(m["a"] or m["b"])) < 180):
        ore = f"{quanti} minuti" if quanti < 60 else ("un'ora" if quanti < 120 else "due ore") + (" e mezza" if quanti % 60 == 30 else f" e {quanti % 60} minuti" if quanti % 60 else "")
        return [Premessa(f"Con {ore} di ritardo i 250, 400 o 600 euro non spettano: si parte da almeno 3 ore di ritardo all'arrivo."
                         + (" In aeroporto, però, dopo 2 ore di attesa la compagnia deve dare da mangiare e da bere (dopo 3 o 4 ore nei voli più lunghi)." if quanti >= 100 else ""),
                         "non chiedere i 250, 400 o 600 euro; se vuole scrivere lo stesso alla compagnia chiedi il rimborso di pasti e spese con le ricevute",
                         re.compile(r"(?i)\b(?:non (?:ti |vi |le )?spett\w+|non (?:hai|avete|si ha) diritto|almeno (?:3|tre) ore|(?:3|tre) ore (?:o più|di ritardo)|più di (?:3|tre) ore|sotto le (?:3|tre) ore)"),
                         via=_CHIEDE_COMPENSAZIONE, invece="Chiedo una risposta scritta sulle cause del ritardo e il rimborso delle spese che posso documentare.")]
    if (re.search(r"\bztl\b|\bzona a traffico limitato\b|\bcorsia (?:dei bus|preferenziale)\b", t) and re.search(r"\buna (?:multa )?sola(?: multa)?\b|\bsolo una(?: multa)?\b|\buna multa unica\b|\bun'unica multa\b", t)
            and re.search(r"\bgiorni (?:diversi|different\w+|di fila|consecutiv\w+)\b|\bper (?:due|tre|quattro|cinque|sei|sette|\d+) giorni\b|\b(?:tutta la|in una) settimana\b|\bogni giorno\b|\btutti i giorni\b|\b(?:in )?(?:due|tre|quattro|cinque|sei|\d+) giorni\b", t)
            and not re.search(r"\b(?:nello )?stesso giorno\b", t)):
        return [Premessa("Se i passaggi sono in giorni diversi le multe sono una per giorno: se ne paga una sola quando le telecamere riprendono più passaggi nello stesso giorno, nella stessa ZTL.",
                         "non chiedere di pagarne una sola per giorni diversi; chiedi l'annullamento solo di quelle in più dello stesso giorno",
                         re.compile(r"(?i)\b(?:una (?:multa |sanzione )?(?:per|al|ogni) (?:ogni )?giorno|per ogni giorno|giorni diversi)\b"))]
    return []


def trova(chiesto, oggi: date) -> list[Premessa]:
    """Le cose che non tornano nella richiesta: [] se va tutto bene, o se non si e' sicuri."""
    if not isinstance(chiesto, str) or not 8 <= len(chiesto) <= LUNGA:
        return []
    t = re.sub(r"\s+", " ", chiesto.lower().translate(_ACCENTI))
    return [*_date(t, oggi), *_nozze(t), *_annunci(t), *_salute(t), *_diritti(t)][:3]


def _frase(p: Premessa, testo: bool) -> str:
    return f"{p.frase} {p.fatto}" if testo and p.fatto else p.frase


def frasi(premesse: list[Premessa], testo: bool) -> str:
    return " ".join(_frase(p, testo) for p in premesse)


# «Scrivi la disdetta con un mese di preavviso, tanto per legge basta quello, no?»: un testo che poggia su una cosa da controllare (24/12/2026).
_RE_DA_PER_VERO = re.compile(r"\btanto (?:il|la|lo|i|gli|le|l'|non|c'e|e'|basta|ormai|per legge|si puo|posso|mi|ho|se)\b|\b(?:no|giusto|vero|corretto|o sbaglio)\s?\?|"
                             r"\b(?:per legge|la legge (?:dice|prevede|permette)|(?:ho|abbiamo|avrei) diritto|mi spett\w+|ci spett\w+|so che|mi hanno detto che|ho letto che|mi risulta che|e'? (?:un )?(?:mio|nostro) diritto)\b")
SE_NON_E_COSI = ("\n\n[Nota dell'app: la richiesta da' per vera una cosa. Controllala coi fatti qui sopra. Se e' sbagliata, dillo in una frase prima del testo, e nel testo metti quella giusta "
                 "al posto della sua, con le date e i numeri che ne dipendono (se una data non la sai: [data]); "
                 "se e' giusta, o i fatti non ne parlano, scrivi solo il testo. Degli altri fatti nel testo non mettere niente.]")


def da_per_vero(chiesto: str) -> bool:
    """Nella richiesta di un testo c'e' una cosa che lui crede vera, e il manuale puo' saperne di piu'."""
    return bool(_RE_DA_PER_VERO.search(campi._piatto(chiesto[:1500])))


def accanto(premesse: list[Premessa], testo: bool) -> str:
    """La nota per l'AI. testo: chiede qualcosa da scrivere."""
    if not premesse:
        return ""
    return (f"\n\n[Nota dell'app: nella richiesta c'e' una cosa che non torna. Comincia la risposta con questa frase, uguale: «{frasi(premesse, testo)}»"
            + (f" Poi scrivi lo stesso il testo chiesto, completo: {'; '.join(p.nel_testo for p in premesse)}.]" if testo else " Poi rispondi al resto.]"))


def _senza_quella_richiesta(blocco: str, p: Premessa) -> str:
    """Il testo dice «non spettano» in cima e poi li chiede: la frase che li chiede diventa quella giusta."""
    messa, righe = False, []
    for riga in blocco.split("\n"):
        if not p.via.search(riga):
            righe.append(riga)
        elif re.match(r"(?i)\W*oggetto:", riga):
            righe.append(re.sub(r"\s*[–—,-]\s*[^–—,-]*$", "", riga) if p.via.search(re.split(r"\s[–—-]\s|,", riga)[-1]) and len(re.split(r"\s[–—-]\s|,", riga)) > 1 else "Oggetto: Reclamo")
        else:
            frasi_sue = []
            for f in re.split(r"(?<=[.!?])\s+", riga):
                if not p.via.search(f):
                    frasi_sue.append(f)
                elif not messa:
                    messa = True
                    frasi_sue.append(p.invece)
            if frasi_sue:
                righe.append(" ".join(frasi_sue))
    return "\n".join(righe)


def testo_giusto(risposta: str, premesse: list[Premessa]) -> str:
    """Nel testo pronto da copiare la data che esiste, e niente richiesta di quello che non spetta."""
    blocco = re.search(r"```.*?```", risposta or "", flags=re.S)
    if not blocco or not premesse:
        return risposta
    nuovo = blocco[0]
    for p in premesse:
        if p.togli:
            nuovo = re.sub(rf"(?i)\b{re.escape(p.togli)}\b", lambda m, p=p: p.metti[0].upper() + p.metti[1:] if m[0][0].isupper() else p.metti, nuovo)
        if p.via and p.via.search(nuovo):
            nuovo = _senza_quella_richiesta(nuovo, p)
    return risposta[:blocco.start()] + nuovo + risposta[blocco.end():]


def con_la_frase(risposta: str, premesse: list[Premessa], testo: bool) -> str:
    """La risposta con in cima quello che l'AI si e' dimenticata di dire, e nel testo la data giusta."""
    if not premesse or not (risposta or "").strip():
        return risposta
    blocco = re.search(r"```.*?```", risposta, flags=re.S)
    risposta = testo_giusto(risposta, premesse)
    fuori = re.sub(r"```.*?```", " ", risposta, flags=re.S)
    mancano = [_frase(p, testo and bool(blocco)) for p in premesse if not p.detto.search(fuori)]
    return " ".join(mancano) + "\n\n" + risposta.lstrip() if mancano else risposta
