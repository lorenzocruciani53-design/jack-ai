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
# «Rifare entro marzo i corsi gia' scaduti»: «entro» li' dice entro quando si fa, non quali scadenze contano, e la lettera giusta veniva fermata perche' ci mancavano i corsi di febbraio e di marzo (27/12/2026).
# E' il limite delle scadenze solo se sta attaccato alla loro parola («che scadono entro», «in scadenza entro», «scaduti o entro»), o se quella viene subito dopo il giorno («entro marzo scadono»).
# In tedesco, francese, spagnolo e portoghese («bis», «avant», «antes») resta com'era.
_DELLE_SCADENZE = re.compile(r"(?:\bscad(?:e|ono|ere|enza|enze|ranno|r[àa])(?:\s(?!(?:e|ed|ma|poi)\b)[^\W\d_]{1,12}){0,2}|\bexpir(?:e|es|ing|y)(?:\s(?!(?:and|but|then)\b)[^\W\d_]{1,12}){0,2}|\bscadut[oaie]\s(?:o|e|ed|oppure)(?:\s(?:quell[ie]|anche))?|\bexpired\s(?:or|and)(?:\s(?:those|the ones))?)\s{1,2}\(?\Z", _I)
# Il resto resta com'era: «gli scaduti e quelli da rinnovare entro marzo», «quelle da pagare entro il 15» sono scadenze. E' il tempo di un lavoro solo quando prima c'e' un verbo che lo comanda, senza «da»:
# «di rifare entro marzo i corsi…», «le devo pagare entro il 15», «la voglio entro marzo», «vanno rifatti entro marzo» (non «quelli che vanno rinnovati entro marzo»)
_UN_DA_FARE = re.compile(r"(?:\A|(?P<prima>[^\W\d_]{1,14})['’]?\s{1,2})(?:(?P<verbo>[^\W\d_]{2,14}r(?:e|l[aeio]|si|mi|ci|mel[aeio]))|voglio|vorrei|vogliamo|aspetto|(?P<va>va|vanno|vada|vadano|andrebbero|sia|siano)\s{1,2}[^\W\d_]{2,14}[st][oaie])(?:\s{1,2}(?:tutt[aeio]|subito|al pi[uù] presto|presto|comunque|pero|però)|,){0,4}\s{0,2}\Z", _I)


def _tempo_di_un_lavoro(prima: str) -> bool:
    m = _UN_DA_FARE.search(prima[-70:])
    if not m or re.match(r"scad", m["verbo"] or "", _I):
        return False
    return (m["prima"] or "").lower() not in (("che",) if m["va"] else ("da",))


_SCADE_DOPO = re.compile(r"[^.;:!?\n,]{0,40}?\s(?:scad(?:e|ono|ranno|r[àa])|expires?)\b", _I)   # «quali polizze entro marzo scadono»
_SCADUTI_ENTRO = re.compile(r"(?<!\bin )(?<!\bcartella )(?<!\bcartella «)\b(?:scadut[oaie]|expired)\s{1,2}\Z", _I)   # «i corsi scaduti entro gennaio»: da rifare entro allora, o quelli che per allora saranno scaduti? Non si sa
# «I corsi gia' scaduti e quelli che scadono prima di aprile», «scaduti o in scadenza»: oltre agli scaduti ne vuole altri. Se fino a quando non si sa leggere, non sono «solo gli scaduti»: e' un dubbio, e si tace.
# «Per ognuno scrivi che corso e' e quando scade» non e' un altro gruppo.
_E_QUELLI_CHE = re.compile(r"\b(?:e|ed|o|oppure|anche|pure|poi|più|piu['’]?|and|or|also|plus|then)\s(?:(?:poi|anche|pure|quell[ie]|qual[ie]|chi|i|gli|le|those|the ones|which)\s){0,2}(?:(?:che|that|which|who)\s)?"
                           r"(?:(?:sta|stanno|è|e['’]|sono)\s(?:per\sscadere|in\sscadenza)|scad(?:e|ono|ranno|r[àa])|in\sscadenza|expir(?:e|es|ing)|(?:is|are)\s(?:due|expiring|about\sto\sexpire)|due\s(?:by|on|before|within|in)|about\sto\sexpire)\b(?![^.;:!?\n]{0,50}\b(?:lasci|tien|non\s(?:tocc|spost)|leave)\w*)", _I)   # «e quelli che scadono a febbraio lasciali dove sono»: quelli non li vuole
# Lo stesso a rovescio: «i corsi che scadono prima di aprile e quelli gia' scaduti». «Dimmi quando scade la polizza e butta i preventivi scaduti» no: li' gli scaduti sono un'altra cosa
_E_GLI_SCADUTI = re.compile(r"\b(?:scad(?:e|ono|ere|ranno|r[àa])|in\sscadenza|expir(?:e|es|ing))\b[^.;:!?\n]{0,60}?\b(?:e|ed|o|oppure|più|piu['’]?|oltre\sa|and|or|plus)\s(?:(?:anche|pure|di|a|quell[ie]|i|gli|le|che|sono|those|the\sones|that|have|are|already)\s){0,4}"
                            r"(?:gi[àa]['’]?\s)?(?:scadut[ie]|expired)\b", _I)
_PROSSIMO = re.compile(r"\b(?:prossim[oa]|next)\b", _I)   # «entro il prossimo mese» non e' la fine di questo mese
_MESE_O_ANNO = re.compile(r"(?:quest[oa]\s|quest['’]\s?|del\s|dell['’]\s?|this\s)?(?P<che>mese|month|anno|year)\b"   # «entro il mese prossimo», «entro questo mese o il prossimo», «entro l'anno che viene»
                          r"(?P<poi>(?:\s(?:o|e|od|ed|oppure|il|quello|anche)){0,3}\s(?:prossimo|venturo|seguente|entrante|successivo|dopo|che\s(?:viene|verra)))?")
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


# «Con tutti i preventivi, anche quelli scaduti», «scaduti e non»: sono tutti. Si leggeva «solo quelli scaduti», e dal foglio sarebbero uscite le righe di quelli validi (27/12/2026).
_ANCHE_SCADUTI = re.compile(r"\b(?:anche|pure|compres[oaie]|inclus[oaie]|sia|including|even|also|auch|aussi|incluso|incluidos)\s(?:(?:quell[ie]|i|gli|le|the|those|die|les|los)\s){0,2}(?:(?:già|gia['’]?|che sono|already)\s){0,2}scadut[ie]\b"
                            r"|\bscadut[ie]\s(?:e|o|oppure|or|and)\s(?:non?|no|validi|valide|meno|not)\b|\b(?:including|even|also) (?:the )?expired\b|\bexpired (?:or|and) not\b", _I)


def limite(chiesto, oggi: datetime.date | None = None) -> dict | None:
    """{"scaduti": vuole anche quelli gia' scaduti, "entro": il giorno, o None, "validi": quelli che non lo sono ancora}. None = di scadenze entro un giorno non parla, o c'e' un limite che qui non si sa leggere."""
    return _letto(chiesto, oggi)[0]


def _letto(chiesto, oggi: datetime.date | None = None) -> tuple[dict | None, bool]:
    """(quello che torna limite(), c'e' un limite che non si sa leggere). «I corsi gia' scaduti e quelli che scadono entro il 31/03» diventava «solo gli scaduti»: la lettera giusta, con tre corsi, veniva fermata, e alla seconda
    l'app le toglieva due righe (27/12/2026). Col dubbio non si dice niente, e non si va a prendere la condizione da un'altra frase."""
    oggi, fuori, validi, chiesto, dubbio = oggi or datetime.date.today(), None, False, str(chiesto or "")[:6000], False
    tutti = bool(_ANCHE_SCADUTI.search(chiesto))
    if _VALIDI.search(chiesto):
        validi, chiesto = True, _VALIDI.sub(" ", chiesto)   # «non scaduti» non e' «scaduti»
    for frase in re.split(r"(?<=[.!?;])\s+|\n+", chiesto)[:80]:
        frase = frase[:700]
        if not _SCADE.search(frase):
            continue
        fuori = fuori or {"scaduti": False, "entro": None}
        fuori["scaduti"] = fuori["scaduti"] or bool(_GIA.search(frase))
        dubbio = dubbio or bool(_E_QUELLI_CHE.search(frase) or _E_GLI_SCADUTI.search(frase))
        for m in _ENTRO.finditer(frase):
            prima, inglese = frase[max(0, m.start() - 80):m.start()], m[0][:1] in "bBwW"
            if not re.match(r"(?:bis|avant|antes)\b", m[0], _I) and not _DELLE_SCADENZE.search(prima) and not (inglese and re.search(r"\bdue\s{1,2}\Z", prima, _I)):
                if _tempo_di_un_lavoro(prima):
                    continue
                if _SCADUTI_ENTRO.search(prima):
                    dubbio = True
                    continue
            q, giorno, dopo = liscio(m["q"]), None, bool(_PROSSIMO.search(m[0][:m.start("q") - m.start()]))
            if _date := numeri_in_ordine._date(m["q"][:40], oggi):
                giorno = _date[0][1] if _date[0][0] < 14 else None
            elif (t := _TEMPO.match(q)) and not re.match(r"(?:quest[oa]|this)\s(?:mese|anno|month|year)\b", q):   # «questo mese» non e' un numero di mesi: e' il mese di adesso, piu' sotto
                n = int(t["n"]) if t["n"].isdigit() else _QUANTI.get(t["n"], 0)
                giorno = None if not n else oggi + datetime.timedelta(days=n * (7 if t["che"][0] in "sw" else 1)) if t["che"][0] in "gdsw" else _piu_mesi(oggi, n * (12 if t["che"][0] in "ay" else 1))
            elif mese := next((n for p in re.findall(r"[^\W\d_]+", re.sub(r"\A(?:il\s|the\s)?(?:mese|month)\s(?:di|of)\s", "", q))[:1] if (n := date_campo._che_mese(p))), 0):
                anno = re.search(r"\b20\d\d\b", q[:30])
                giorno = _fine_mese(int(anno[0]) if anno else oggi.year + (mese < oggi.month), mese)
            elif x := _MESE_O_ANNO.match(q):
                dopo, mesi = dopo or bool(x["poi"]), 12 if x["che"][0] in "ay" else 1
                if dopo and re.match(r"before\b", m[0], _I) or (x["poi"] or "").endswith("dopo"):   # «before next month»: prima che cominci, o entro la sua fine? «Entro il mese dopo»: dopo che cosa?
                    giorno = None
                elif dopo and re.match(r"within\b", m[0], _I):   # «within the next month»: un mese da oggi
                    giorno = _piu_mesi(oggi, mesi)
                else:
                    uno = _piu_mesi(oggi.replace(day=1), mesi * dopo)
                    giorno = _fine_mese(uno.year, uno.month if mesi == 1 else 12)
            if giorno:
                fuori["entro"] = giorno
                break
            if re.match(r"by\b", m[0], _I) and not re.search(r"\d|\b(?:end|day|week|month|year|quarter|today|tonight|tomorrow|then|now|spring|summer|autumn|winter|christmas|easter|\w{3,6}day)\b", q[:40]):   # «with price and expiry date, sorted by price»: non e' un giorno
                continue
            dubbio = True   # «che scadono entro il 15»: un limite c'e', e qui non si sa leggere
    solo_scaduti = re.search(r"\bscadut[ie]\b|\b(?:have|has|are|is) expired\b|\bexpired (?:ones|quotes|offers|certificates|contracts|policies|courses)\b", chiesto, _I)   # «la fattura scaduta» e' una, e la sa lui
    if fuori and dubbio and not fuori["entro"] and not validi and not tutti:   # con «validi» o «tutti» il dubbio non toglie niente: restano com'erano
        return None, True
    if fuori and (fuori["entro"] or fuori["scaduti"] and solo_scaduti) and not _DA_QUANTO.search(chiesto):
        return {**fuori, "validi": validi or tutti and not fuori["entro"]}, False
    return ({"scaduti": False, "entro": None, "validi": True} if validi else None), False


def in_tutto(chiesto, oggi: datetime.date | None = None) -> dict | None:
    """Come limite(), pezzo per pezzo: in «butta le offerte scadute e scrivi al tecnico che la caldaia la voglio entro marzo» marzo non e' una scadenza dei documenti."""
    tutte = [v for _g, t in di_quale_documento.pezzi(chiesto) if (v := limite(t, oggi))]
    return {"scaduti": any(v["scaduti"] for v in tutte), "entro": next((v["entro"] for v in tutte if v["entro"]), None), "validi": any(v["validi"] for v in tutte)} if tutte else None


def del_documento(chiesto, che: str, oggi: datetime.date | None = None) -> tuple[dict | None, bool]:
    """(quali ci vanno in quel documento, l'ha detto proprio li'). che: «foglio» o «lettera». None = non mette condizioni, o non si capisce. Se una condizione c'e' ma il limite non si sa leggere («e quelli che
    scadono entro il 31/03»): (tutti, False), cioe' «forse vale e forse no»: qui nessuno toglie o pretende niente, e chi conta le righe (una_riga_ognuno.py) non dice che li vuole tutti."""
    sue, prima = di_quale_documento.di(chiesto, che)
    v, dubbio = _letto(sue, oggi)
    if v or dubbio:
        return (v, True) if v else ({"scaduti": True, "entro": None, "validi": True}, False)
    if sue and _GLI_ALTRI.search(sue):   # «Quelli scaduti spostali. Con gli altri fammi un foglio»
        detta = next((v for _g, t in reversed(di_quale_documento.pezzi(chiesto)) if t not in sue and (v := limite(t, oggi))), None)
        return ({"scaduti": detta["validi"], "entro": None, "validi": not detta["validi"]}, True) if detta and not detta["entro"] and detta["scaduti"] != detta["validi"] else (None, False)
    for g, t in prima:
        v, dubbio = _letto(t, oggi)
        if (v or dubbio) and g in ("foglio", "lettera") and not di_quale_documento.rimanda(sue):
            return None, False
        if v or dubbio:
            return (v, di_quale_documento.rimanda(sue)) if v else ({"scaduti": True, "entro": None, "validi": True}, False)
    return None, False


_TRA_COLONNE = re.compile(r"\s{2,300}|\t|\s?\|\s?")
# «Consegna entro il 20/12/2026», «Il montaggio sara' eseguito entro il…»: e' quando arriva la porta, non fino a quando vale il preventivo
_UN_LAVORO = re.compile(r"\b(?:consegn[ae]|montaggio|posa|installazione|spedizione|fornitura|(?:fine|inizio|termine|ultimazione|esecuzione)\s(?:dei\s)?lavori)\b(?:\s(?!rinnov|scad|valid)[^\W\d_]{1,12}){0,3}[,:]?\s{0,2}\Z", _I)
# «Scadenza polizza», «Scade il», «Scadenza (gg/mm/aaaa)»: e' ancora il suo nome. «Scadenza trenta giorni», «Scadenza data fattura», «Scadenza non prevista» no: li' e' gia' scritto quando
_SOLO_NOME = re.compile(r"(?!.{0,40}\b(?:giorn[oi]|mes[ei]|settiman[ae]|ann[oi]|days?|weeks?|months?|years?|data|fine|vista|non|nessun[ao]|mai)\b)(?:[^\W\d_]{1,20}(?:\s[^\W\d_]{1,20}){0,2})?(?:\s(?:n[.°]?|nr\.?|num\.?)\s?\d{1,10})?\s?(?:\([^\d():;]{1,14}\))?|(?:il|nel|in)\s(?:giorno|data)", _I)
# «Scadenza: 30 gg   Data fattura: 20/12/2026»: la data c'e', ed e' quella della fattura
_UN_ALTRA_DATA = re.compile(r"\bdata\s(?:della\s|del\s)?(?:fattura|documento|emissione|ordine)|\bemess[oaie]\b|\bemissione\b|\bgg\b|\bgiorni\b|\bdays\b", _I)
_A_QUEL_PUNTO = re.compile(r"\b(?:alla|a|della|dalla|prima della|oltre la)\s{1,2}\Z", _I)   # «Pagamento alla scadenza», e sotto «Roma, 20/12/2026»


_E_LA_DATA_SOLA = re.compile(r"\d{1,2}[/.\s-]{1,2}[^\W_]{1,10}[/.\s-]{1,2}\d{2,4}").fullmatch


def _sotto(riga: str, m: re.Match, sotto: str, oggi: datetime.date) -> list[datetime.date]:
    """«Scadenza», e la data sta nella riga sotto. Prendeva la prima data di quella riga: con «Data fattura   Scadenza» e sotto «20/12/2026   20/01/2027» era il giorno della fattura, e due fatture che scadono a gennaio
    finivano fra quelle «gia' scadute, contate dal computer» (27/12/2026). Vale la data sotto alla sua colonna, o la sola di quella riga; e niente se accanto alla parola c'e' gia' scritto altro («Scadenza: 30 gg data
    fattura», «valida fino al termine dei lavori»), a meno che sia ancora il suo nome: finisce coi due punti («Scadenza della polizza:»), o sono poche parole e sotto c'e' la data e basta («Scadenza polizza»)."""
    prima, dopo = _TRA_COLONNE.split(riga[:m.start()].lstrip()), _TRA_COLONNE.split(riga[m.end():].rstrip())
    accanto = dopo[0].strip()
    senza_punti = bool(re.search(r"[^\W_]", accanto)) and not re.fullmatch(r"[^\d:.;]{1,40}:", accanto)
    if _A_QUEL_PUNTO.search(riga[:m.start()]):
        return []
    if senza_punti and not (re.match(r"scad|expir|due\b|ablauf|vencim", m[0], _I) and _SOLO_NOME.fullmatch(accanto)):
        return []
    sotto = sotto[:300].strip()
    colonne = _TRA_COLONNE.split(sotto)
    if len([x for x in (*prima, *dopo) if x.strip() and not numeri_in_ordine._date(x, oggi)]) > 1 and len(colonne) != len(prima) + len(dopo) - 1 and not (len(colonne) == 1 and _E_LA_DATA_SOLA(sotto) and not re.search(r"\b(?:data|emission\w{1,3}|emess\w)\b", " ".join((*prima, *dopo)), _I)):   # una casella vuota, o due attaccate: di quale colonna sia la data non si sa
        return []
    alla_pari = len(colonne) == len(prima) + len(dopo) - 1 > 1
    cella = colonne[len(prima) - 1] if alla_pari else sotto
    if re.search(r"\d\s?(?:gg|giorni)\b", sotto, _I) and not alla_pari:   # «Data fattura   Scadenza», e sotto «20/12/2026 30 gg»
        return []
    date = numeri_in_ordine._date(cella, oggi)
    if senza_punti and not (date and date[0][0] < 10 and len(cella.strip()) <= 24):
        return []
    return [date[0][1]] if len({g for _da, g, _f in date}) == 1 and (alla_pari or date[0][0] < 60) else []


def di(testo, oggi: datetime.date | None = None) -> datetime.date | None:
    """Quando scade quel documento: la data accanto a «valido fino al», «scadenza». None = non c'e', o sono due diverse."""
    oggi, trovate = oggi or datetime.date.today(), set()
    righe = str(testo or "").splitlines()[:400]
    for i, riga in enumerate(righe):
        riga = riga[:300]
        if m := next((x for x in _SCRITTA.finditer(riga) if not (x[0][:5].lower() == "entro" and _UN_LAVORO.search(riga[:x.start()]))), None):
            date = [g for da, g, _f in numeri_in_ordine._date(riga, oggi) if da >= m.start() and not _UN_ALTRA_DATA.search(riga[m.end():da])]
            if not date and i + 1 < len(righe):   # «Scadenza» e sotto la data
                date = _sotto(riga, m, righe[i + 1], oggi)
                if date and i + 2 < len(righe) and len(righe[i + 2].strip()) <= 20 and righe[i + 2].strip()[:1].isdigit() and {g for _da, g, _f in numeri_in_ordine._date(righe[i + 2], oggi)} - set(date):
                    date = []   # «Data fattura», «Scadenza», e sotto due date, una per riga: quale delle due non si sa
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
    numeri = {n for r in righe for m in _VALORI.finditer(r[:400]) if len(n := re.sub(r",\d{1,2}\Z", "", m[0]).translate({46: None, 39: None, 32: None}).lstrip("0")) >= 2 and not (re.fullmatch(r"(?:19|20)\d\d", n) and m[0].isdigit())}   # «1.930,00» e' un prezzo, non l'anno 1930: la riga scaduta passava (27/12/2026)
    return numeri | {g for r in righe for _da, g, _f in numeri_in_ordine._date(r, oggi)}


# ---- «quelli scaduti spostali in Scaduti»: e fra gli scaduti finiscono anche quelli validi

_ANCHE_ALTRO = re.compile(r"\b(?:anche|pure|oltre|insieme|inoltre|tranne|eccetto|salvo|a parte|also|plus|too|as well|except|but not|auch|aussi|también|também)\b", _I)


def _come_dirlo(v: dict) -> str:
    if v["entro"]:
        return ("quelli gia' scaduti e " if v["scaduti"] else "") + f"quelli che scadono entro il {_bella(v['entro'])}"
    return "quelli gia' scaduti" if v["scaduti"] else "quelli ancora validi"


def nello_spostamento(stato: dict, chiesto, azione: str, a: dict, oggi: datetime.date | None = None) -> tuple[dict, str, str]:
    """(gli argomenti, la nota da mettere nell'esito, perche' non si fa). «Quelli scaduti spostali in una cartella Scaduti»: un'AI vera ci ha messo prima un preventivo valido, poi tutti gli altri validi, «prima c'erano solo
    quelli scaduti» (26/12/2026). Le scadenze le ha contate il computer: un documento che non e' fra quelli detti dall'utente li' non ci va. La prima volta si ferma, con l'elenco giusto; se insiste li toglie l'app, e sposta
    il resto. Tace se la richiesta ha due spostamenti (uno puo' essere per gli altri), se di quel file la scadenza non si sa, se li vuole tutti; con «e anche quello della moto» ferma una volta sola."""
    if azione not in ("sposta", "cestina") or not isinstance(a, dict):
        return a, "", ""
    oggi, sue = oggi or datetime.date.today(), stato.get("scadenze_lette") or {}
    mosse = [t for g, t in di_quale_documento.pezzi(chiesto) if g == "sposta"]
    v = limite(mosse[0], oggi) if len(mosse) == 1 and not _DA_QUANTO.search(mosse[0]) else None
    if v and len(sue) < 2 and azione == "sposta" and (no := _senza_leggere(stato, a, v)):
        return a, "", no
    if not v or len(sue) < 2:
        return a, "", ""
    giusti = [d for d, _g in voluti(sue, v, oggi)]
    if len(giusti) == len(sue):
        return a, "", ""
    per_nome: dict[str, list[str]] = {}
    for d in sue:
        per_nome.setdefault(_corto(d).lower(), []).append(d)
    f = a.get("file")
    file = [str(x).strip() for x in (f if isinstance(f, (list, tuple)) else [f] if f else []) if str(x).strip()][:400]
    suoi = {x: per_nome[_corto(x).lower()][0] for x in file if len(per_nome.get(_corto(x).lower(), ())) == 1}
    jolly, li = any(re.search(r"[*?]", x) for x in file), _corto(str(a.get("cartella") or "").rstrip("\\/")).lower()
    presi = [*suoi.values(), *((d for d in sue if d not in suoi.values() and (not li or li in [p.lower() for p in re.split(r"[\\/]", d)[:-1]])) if jolly else ())]
    storti = [d for d in dict.fromkeys(presi) if d not in giusti]
    if not storti:
        return a, "", ""
    come, fatto = _come_dirlo(v), "SPOSTATI" if azione == "sposta" else "BUTTATI"
    quali = ", ".join(f"«{_corto(d)}» ({'scaduto il' if sue[d] < oggi else 'scade il'} {_bella(sue[d])})" for d in storti[:12])
    volte = stato["fuori_scadenza_detti"] = stato.get("fuori_scadenza_detti", 0) + 1
    if volte == 1 or jolly:
        return a, "", (f"NON {fatto}: l'utente ha chiesto solo {come}, e questi non lo sono: {quali}. Le scadenze le ha contate il computer (oggi e' il {_bella(oggi)}). "
                       + (f"Quelli giusti sono: {', '.join(f'«{_corto(d)}»' for d in giusti[:20])}. Rifai la chiamata solo con questi, ognuno col suo nome." if giusti else "Di quelli che ha chiesto non ce n'e' nessuno: non spostare niente, e diglielo."))
    if _ANCHE_ALTRO.search(mosse[0]):   # ci ha ripensato, e l'utente ha detto anche altro: puo' avere ragione lei
        return a, "", ""
    via = [x for x, d in suoi.items() if d in storti]
    resto = [x for x in file if x not in via]
    if not resto:
        return a, "", f"NON {fatto}: nessuno di questi e' fra {come}, e restano dove sono: {quali}. Non riprovare: vai avanti col resto."
    return ({**a, "file": resto}, f" (Di quelli che avevi messo nella chiamata ho lasciato dov'{'era' if len(via) == 1 else 'erano'} {', '.join(f'«{_corto(x)}»' for x in via[:12])}: non {'e' + chr(39) if len(via) == 1 else 'sono'} fra {come}, "
            "e l'utente ha chiesto solo quelli.)", "")


def _senza_leggere(stato: dict, a: dict, v: dict) -> str:
    """«Quelli scaduti spostali in Scaduti», e per prima cosa li sposta tutti, «*», senza averne letto uno: coi validi, e col foglio delle misure (AI vera, 28/12/2026). Al massimo due volte: se non si leggono non si resta fermi qui."""
    f = a.get("file")
    file = [str(x) for x in (f if isinstance(f, (list, tuple)) else [f] if f else [])]
    if stato.get("documenti_letti") or stato.get("mossi_alla_cieca", 0) >= 2 or file and not any(re.search(r"[*?]", x) for x in file):
        return ""
    stato["mossi_alla_cieca"] = stato.get("mossi_alla_cieca", 0) + 1
    return (f"NON SPOSTATI: l'utente ha chiesto solo {_come_dirlo(v)}, e qui ci sono tutti. Quali sono lo dice quello che c'e' scritto dentro: prima leggili (pc_file_leggi, azione «leggi», con la cartella e senza «file»: arrivano tutti insieme), "
            "poi sposta solo quelli, ognuno col suo nome.")


def da_spostare(stato: dict, chiesto, oggi: datetime.date | None = None) -> list[str]:
    """I nomi dei documenti che l'utente vuole spostati per la loro scadenza. [] = non l'ha chiesto cosi', non si sa, o sono gia' in una cartella diversa da quella degli altri."""
    oggi, sue = oggi or datetime.date.today(), stato.get("scadenze_lette") or {}
    mosse = [t for g, t in di_quale_documento.pezzi(chiesto) if g == "sposta"] if len(sue) >= 2 else []
    v = limite(mosse[0], oggi) if len(mosse) == 1 and not _DA_QUANTO.search(mosse[0]) else None
    giusti = [d for d, _g in voluti(sue, v, oggi)] if v else []
    cartella = lambda d: re.sub(r"[\\/]?[^\\/]*$", "", d).lower()  # noqa: E731
    altri = {cartella(d) for d in sue if d not in giusti}
    return [_corto(d) for d in giusti if cartella(d) in altri]


def _parla_di(stato: dict, testo: str, oggi: datetime.date) -> str:
    """Il documento di cui parla quel testo: il solo di cui ci sono almeno due valori che gli altri documenti non hanno (il numero del preventivo, il prezzo, la data). "" = non si sa."""
    sue = stato.get("scadenze_lette") or {}
    letti = {d: _suoi_valori(t, oggi) for d, t in (stato.get("documenti_letti") or {}).items() if d in sue}
    if len(letti) < 2:
        return ""
    scritti = _suoi_valori(testo, oggi)
    solo_suoi = {d: {x for x in suoi if not any(x in altri for e, altri in letti.items() if e != d)} & scritti for d, suoi in letti.items()}
    di_chi = [d for d, trovati in solo_suoi.items() if trovati]
    return di_chi[0] if len(di_chi) == 1 and len(solo_suoi[di_chi[0]]) >= 2 else ""


def righe_di_troppo(stato: dict, chiesto, a: dict, oggi: datetime.date | None = None) -> tuple[dict, str, str]:
    """(gli argomenti, la nota per l'esito, perche' non si fa). «Con quelli ancora validi fammi un foglio»: il foglio era nato giusto, e dopo l'AI ci ha aggiunto la riga del preventivo scaduto (un'AI vera, 26/12/2026).
    Una riga che parla di un documento che in quel foglio non ci va si toglie, e le altre si aggiungono: di chi parla lo dicono i suoi numeri, come per la lettera. Tace se il foglio li vuole tutti, o se non si sa."""
    oggi, sue, righe = oggi or datetime.date.today(), stato.get("scadenze_lette") or {}, a.get("righe") if isinstance(a, dict) else None
    if not isinstance(righe, list) or not righe or a.get("che") != "aggiungi" or len(sue) < 2:
        return a, "", ""
    v, li = del_documento(chiesto, "foglio", oggi)
    giusti = {d for d, _g in voluti(sue, v, oggi)} if v and li else set(sue)
    if len(giusti) == len(sue):
        return a, "", ""
    via = {}
    for i, r in enumerate(righe[:400]):
        d = _parla_di(stato, "\n".join(str(x)[:300] for x in (r.values() if isinstance(r, dict) else r if isinstance(r, (list, tuple)) else [r])), oggi)
        if d and d not in giusti:
            via[i] = d
    if not via:
        return a, "", ""
    quali = ", ".join(f"«{_corto(d)}» ({'scaduto il' if sue[d] < oggi else 'scade il'} {_bella(sue[d])})" for d in dict.fromkeys(via.values()))
    resto = [r for i, r in enumerate(righe) if i not in via]
    if not resto:
        return a, "", f"NON AGGIUNTA: questa riga e' di {quali}, e in questo foglio l'utente vuole solo {_come_dirlo(v)}. Non riprovare: il foglio va bene com'e', vai avanti col resto."
    return {**a, "righe": resto}, f" (Fra le righe che avevi mandato {'ce n' + chr(39) + 'era una' if len(via) == 1 else 'ce n' + chr(39) + 'erano'} di {quali}: in questo foglio l'utente vuole solo {_come_dirlo(v)}, e non l'ho aggiunta.)", ""


_E_SCADUTO = re.compile(r"(?<!non )(?<!una )\bscadut[oa]\b|\bexpired\b", _I)
_IL_PREVENTIVO = r"(?:preventiv[oi]|offert[ae]|quotazion[ei]|quote|offer)"
_LO_RINNOVANO = re.compile(rf"\b{_IL_PREVENTIVO}\b(?:(?!\se\s|\sed\s)[^,.;:!?\n]){{0,25}}\s(?:me\s)?(?:lo|la|li|le|si)\s(?:\w{{1,12}}\s)?(?:rinnov|prorog)|\b(?:rinnov|prorog|renew|extend)\w{{0,8}}\s(?:il|la|l['’]|quell?[ao]?|the|their|loro|lo stesso)\s?(?:\w{{1,12}}\s)?{_IL_PREVENTIVO}\b", _I)   # «se il preventivo di ottobre lo rinnovano»
_NON_QUELLO = re.compile(r"\bnon\s(?:per|a|con|di|un[oa]?|quell[ao])\b[^.;:!?\n]{0,40}\bscadut[oa]\b|\bnot\b[^.;:!?\n]{0,40}\bexpired\b", _I)
_APPOSTA = re.compile(r"\brinnov\w{1,8}|\bprorog\w{1,8}|\bval(?:e|gono)\sancora\b|\brenew\w{0,5}|\bextend\w{0,5}", _I)


def _lo_vuole_lui(stato: dict, chiesto, suo: str) -> bool:
    """«Poi scrivi una lettera alla Belsole per chiedere se rinnova il preventivo scaduto alle stesse condizioni»: la lettera giusta veniva fermata, con l'ordine di rifarla per un'altra ditta (27/12/2026).
    Nelle parole della lettera c'e' il nome scritto in cima a quel documento, che gli altri non hanno, o dice apposta che e' scaduto, da rinnovare, da prorogare: e' quello che ha chiesto."""
    sue = _VALIDI.sub(" ", di_quale_documento.di(chiesto, "lettera")[0][:3000])   # «il preventivo non scaduto» non e' «scaduto»
    if _NON_QUELLO.search(sue):
        return False
    if _LO_RINNOVANO.search(sue) or (m := _APPOSTA.search(sue)) and (_E_SCADUTO.search(sue) or m[0].lower().startswith("val")):   # «chiedi se la garanzia si puo' prorogare» non parla del preventivo scaduto
        return True
    letti = stato.get("documenti_letti") or {}
    parole = lambda t: set(re.findall(r"[^\W\d_]{5,}", liscio(t)))  # noqa: E731
    nomi = parole(" ".join(re.findall(r"(?<![^\W\d_])[A-ZÀ-Ý][^\W\d_]{4,}", sue)))   # «alla Belsole», non «il preventivo dei portoncini»
    in_cima = parole("\n".join(str(letti.get(suo) or "")[:6000].splitlines()[:2]))
    return bool(in_cima & nomi - {p for d, t in letti.items() if d != suo for p in parole(str(t)[:6000])})


def per_uno_scaduto(stato: dict, chiesto, argomenti: dict, oggi: datetime.date | None = None) -> str:
    """«Con quelli ancora validi… poi la lettera per la ditta che fra queste costa meno»: e la lettera accettava il preventivo piu' basso di tutti, scaduto da un mese e appena spostato fra gli scaduti
    (26/12/2026, con un'AI vera). Di chi parla una lettera lo dicono i suoi numeri: il numero del preventivo, il prezzo, il telefono, che stanno in un documento solo. Se parla di uno solo, e quello e'
    scaduto, non si crea: una volta. Tace se quella ditta l'ha detta l'utente (_lo_vuole_lui). "" = va bene, o non si sa."""
    oggi, sue = oggi or datetime.date.today(), stato.get("scadenze_lette") or {}
    from . import chi_costa_meno   # solo qui: serve soltanto adesso
    giusta, volte = chi_costa_meno.la_giusta(stato), int(stato.get("scaduto_detto") or 0)
    if volte >= (4 if giusta else 1) or len(sue) < 2 or str(argomenti.get("formato") or "").strip().lower().lstrip(".") not in _TESTO:
        return ""
    v, _li = del_documento(chiesto, "lettera", oggi)
    if not v or not v["validi"] or v["scaduti"] or v["entro"]:
        return ""
    letti = [d for d in (stato.get("documenti_letti") or {}) if d in sue]
    suo = _parla_di(stato, json.dumps([argomenti.get(k) for k in ("sezioni", "testo", "tabella")], ensure_ascii=False).replace("\\n", "\n").replace('"', "\n"), oggi)
    if not suo or sue[suo] >= oggi or not (buoni := [d for d, g in sue.items() if g >= oggi and d in letti]) or _lo_vuole_lui(stato, chiesto, suo):
        return ""
    stato["scaduto_detto"] = volte + 1   # quando si sa per chi e' la lettera, insistere non la fa passare: la seconda volta nasceva l'accettazione di un preventivo scaduto (AI vera, 27/12/2026)
    return (f"NON CREATA: questa lettera parla di «{_corto(suo)}», che e' scaduto il {_bella(sue[suo])}, e l'utente la vuole per uno di quelli ancora validi: {', '.join(f'«{_corto(d)}»' for d in buoni[:20])}. "
            + (giusta.strip() + " Rifai la lettera per quella ditta, col suo numero e il suo prezzo." if giusta else "Scegli fra questi quello che ha chiesto lui, e rifai la lettera coi dati di quel documento."))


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
    quante_giuste = stato.setdefault("lettere_giuste", set())
    if not troppe and not manca and not storte:
        quante_giuste.add(titolo)
        if titolo in stato.get("lettere_sbagliate", ()):   # rifatta giusta
            for note in ("righe_senza_posto", "righe_di_troppo"):
                (stato.get(note) or {}).pop(titolo, None)
        return ""
    nata = any(str(n).lower().startswith(titolo.lower()) for n in stato.get("messi_sul_pc") or ())   # giusta, e creata davvero: puo' averla fermata un altro controllo
    if nata and titolo in quante_giuste and titolo not in stato.setdefault("lettere_gia_dette", set()):   # la prima era giusta, e una tappa dopo l'AI ne ha rifatta una sbagliata, accanto (27/12/2026, con un'AI vera)
        stato["lettere_gia_dette"].add(titolo)
        return (f"NON CREATO: «{titolo}» l'hai gia' scritta in questa risposta, con le scadenze giuste, ed e' gia' al suo posto. Questa invece le ha sbagliate: non rifarla."
                + (f" Manca {', '.join(f'{_corto(d)}, {_bella(g)}' for d, g in manca[:6])}." if manca else "") + (f" Non ci va {', '.join(f'{_corto(d)}, {_bella(g)}' for d, g in troppe[:6])}." if troppe else "")
                + " Se hai finito, rispondi all'utente.")
    if stato.get("scadenze_dette"):
        if si_puo:
            elenco_nella_lettera.sistema(stato, titolo, giusto, manca, troppe)
            if giusto:
                quante_giuste.add(titolo)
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
