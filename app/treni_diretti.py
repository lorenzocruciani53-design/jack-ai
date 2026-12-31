"""«Treni Lecce Roma domani», «a che ora parte il primo treno per Bari?»: i treni diretti di quel giorno, tutti, dall'orario ufficiale.

Con un'AI vera, dai pezzi delle pagine: «8312 delle 9:35, circola il sabato (domani e' venerdì, ma l'orario invernale lo conferma feriale)», e fra i treni «certi» c'era anche quello (31/12/2026). Le note le legge il codice:
un treno che quel giorno non c'e' non arriva all'AI. L'indirizzo della pagina e' sempre lo stesso per ogni coppia di stazioni (e656.net); se la pagina non c'e', o non si capisce, si va avanti come prima. Sta sul server."""
from __future__ import annotations

import asyncio
import datetime
import html
import json
import re
from dataclasses import replace

from . import cerca_bene, conoscenti, conti_detti, in_che_citta, siti_lenti, solo_la_cosa, stazioni, tempo, webpage

DOVE = "https://www.e656.net/orario/collegamenti/{}/{}.html"
QUANTI = 24   # righe: di una giornata fra Roma e Milano ce ne sono piu' di cento
_I = re.IGNORECASE
_UN_TRENO = re.compile(r"\b(?:tren[oi]|trains?|frecc\w{4,9}|intercity|regionale|regionali)\b", _I)
_PRIMO, _ULTIMO = re.compile(rf"\b(?:prim[oi]|first|earliest)\b(?!\s(?:{'|'.join(tempo.MESI)})\b)", _I), re.compile(r"\b(?:ultim[oi]|last|latest)\b", _I)
_ANCHE_ALTRO = re.compile(r"\b(?:cambi[oa]?|interrail|notte|cuccett\w|scioper\w|abbonament\w|cane|cani|bici\w{0,8}|rimbors\w{1,4}|ritard\w{1,3}|modellin\w|giocattol\w|plastic[oi]|quadr[oi]|foto\w{0,6}|disegn\w{1,3}|libr[oi]|canzon[ei]|museo|"
                          r"wi-?fi|inquin\w{1,6}|emission[ei]|incident[ei]|deragli\w{1,6}|soppress\w|cancellat\w|sospes[oaie]|guast[oi]|ier[io]|pers[oaie]|dimenticat\w|smarrit\w|mult[ae]|bagagl\w{1,3}|passeggin[oi]|carrozzin[ae]|monopattin[oi]|gatt[oi])\b", _I)
_CHI_E = rf"(?:(?:(?:il|la|lo|i|le|gli)\s|l['’]\s?)?(?:{solo_la_cosa._MIO}\s)?(?:{solo_la_cosa._SUOI}|{solo_la_cosa._TITOLO})(?![\w'’])(?:\s{solo_la_cosa._GRANDE}){{0,2}}|{solo_la_cosa._CHI})"   # «mia zia Ines», «Fulvio Verdolini»
# «Treno regionale Lecce Brindisi», «regionale da Lecce a Brindisi»: che treno e', tolto dalla frase, se no la prima citta' sarebbe quella.
_CHE_TRENO = re.compile(r"\b(?:tren[oi]\s{1,3})?(?:(?:ad\s{1,3})?alta\s{1,3}velocit[aà]|(?<=[oi]\s)nott(?:e|urn[oi])|regional[ei](?:\s{1,3}veloc[ei])?|intercity|frecc\w{4,9})(?:\s{1,3}(?:notte|diret\w{2}))?(?!\w)", _I)
_DI_QUEL_TIPO = re.compile(r"\b(?:tren[oi]|intercity)\s{1,3}(nott)(?=e\b|urn)|\b(regional|intercity|frecciaross|frecciargent|frecciabianc|frecc)", _I)
_IN_INGLESE = {"rome": "roma", "milan": "milano", "naples": "napoli", "florence": "firenze", "venice": "venezia", "turin": "torino", "genoa": "genova"}
# La stazione di una citta', quando non si chiama come la citta' e basta.
_LA_SUA = {"roma": "roma_termini", "milano": "milano_centrale", "napoli": "napoli_centrale", "firenze": "firenze_santa_maria_novella", "venezia": "venezia_s_lucia", "mestre": "venezia_mestre", "rogoredo": "milano_rogoredo", "reggio_nell_emilia": "reggio_emilia", "reggio_di_calabria": "reggio_di_calabria_centrale", "torino": "torino_porta_nuova", "genova": "genova_piazza_principe",
           "verona": "verona_porta_nuova", "como": "como_s_giovanni", "massa": "massa_centro", "viterbo": "viterbo_porta_fiorentina", "biella": "biella_s_paolo", "reggio_calabria": "reggio_di_calabria_centrale", "vibo_valentia": "vibo_valentia_pizzo",
           **{c: f"{c}_centrale" for c in ("bari bologna potenza gorizia trieste la_spezia agrigento caltanissetta catania messina palermo livorno pisa prato treviso lamezia_terme").split()}}
_DELLE_PERSONE = (conoscenti.NOMI | conoscenti.COGNOMI | solo_la_cosa._NOMI) - {"alba"}   # «Paola», «Rosa», «Romano», «Costa» sono anche stazioni: nel dubbio e' qualcuno, e il suo nome non esce
# Le parole d'ogni giorno che sono anche stazioni, o ne sono l'inizio: «in centro», «prima», «lei», «paese». Valgono solo scritte con la maiuscola, e se il nome e' tutto li' (Noto, Crema, Fondi)
_ANCHE_PAROLE = frozenset("""prima ora nuovo piano guarda segno colonna passo meta corso celle caselle strada lei mostra chiusa classe citta barra centro bella finale tel paese piana acqua none fermata chiusi lavagna quarto piove stava tagliata termini lunghezza terzo piscina
 mele cancello punta noci tito scaletta rende noto viale salve chiari este tende fondi vada busca ala piane traccia santo santa dolce fiera mercato parco confine cerchio stia patti ridotti quero grado palazzo repubblica contrada crema lastra carrito muffa campagna bosco castagno castagna
 gemelli duomo salone sella bagni settimo sasso maglie arco osteria villetta piazzola pietra diamante cairo limone mattinata grotte fontane pino golfo tempio campus compre compro cliniche ponti toscano locate orte lama molino fornaci casale tenero calde crocetta magna porta porto torre villa
 monte ponte campo valle colle rocca castello badia borgo terme aeroporto stazione scalo spiaggia mare lago isola isole zona periferia provincia montagna collina riva lido marina""".split())
_MESE = "|".join(tempo.MESI)
_UN_PERIODO = re.compile(rf"\bdal(?:l')?\s?(\d{{1,2}})[°º]? ({_MESE}) al(?:l')?\s?(\d{{1,2}})[°º]? ({_MESE})\b")
_DEI_GIORNI = re.compile(rf"\b(?:il |l'|i giorni |nei giorni )?(\d{{1,2}}(?:(?:, ?| e | ed )(?:il |l')?\d{{1,2}}){{0,30}}) ({_MESE})\b")
_DA_GIORNO_A_GIORNO = re.compile(r"\bdal(?:la)? (lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica) al(?:la)? (lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica)\b")
_SETTIMANA = {"lunedi": 0, "martedi": 1, "mercoledi": 2, "giovedi": 3, "venerdi": 4, "sabato": 5, "domenica": 6}
_FISSE = frozenset(((1, 1), (6, 1), (25, 4), (1, 5), (2, 6), (15, 8), (4, 10), (1, 11), (8, 12), (25, 12), (26, 12)))


def _piatto(testo: str) -> str:
    return " ".join(cerca_bene.pc_pagina.senza_accenti(testo).lower().replace("’", "'").split())


def festivo(g: datetime.date) -> bool:
    return g.weekday() == 6 or (g.day, g.month) in _FISSE or g == cerca_bene._pasqua(g.year) + datetime.timedelta(days=1)


_ESCLUSO = re.compile(r",? (?:esclus[oiae]|eccetto|tranne|salvo|ad eccezione d(?:i|el|ei|egli|ella|elle)|ad eccezione dell') ?")
_UNA_FILA = re.compile(r"(?:(?:il|l'|i|la|le|nei|nel) ?)?([spd])[01](?:(?:, ?| e | ed )(?:(?:il|l'|i|la|le|nei|nel) ?)?\1[01]){0,20}")


def circola(nota: str, g: datetime.date) -> bool | None:
    """«Non circola Sabato e nei giorni festivi, nonché dal 18 Gennaio al 22 Gennaio»: quel giorno il treno c'e'? None = scritta in un modo che qui non si sa leggere."""
    m = re.fullmatch(r"(non )?circola (?:solo |solamente |soltanto )?(.{3,600}?)[ .;]*", _piatto(nota))
    if not m:
        return None
    if re.fullmatch(r"(?:sempre|tutti i giorni|ogni giorno|giornalmente)", m[2]):
        return not m[1]
    oggi, mese = (g.month, g.day), lambda x: tempo.MESI.index(x) + 1

    def periodo(p: re.Match) -> str:
        da, a = (mese(p[2]), int(p[1])), (mese(p[4]), int(p[3]))
        return f"p{int(da <= oggi <= a if da <= a else oggi >= da or oggi <= a)}"

    detto = _UN_PERIODO.sub(periodo, m[2])
    detto = _DEI_GIORNI.sub(lambda x: f"d{int(g.month == mese(x[2]) and g.day in map(int, re.findall(r'[0-9]+', x[1])))}", detto)
    detto = _DA_GIORNO_A_GIORNO.sub(lambda x: f"s{int((g.weekday() - _SETTIMANA[x[1]]) % 7 <= (_SETTIMANA[x[2]] - _SETTIMANA[x[1]]) % 7)}", detto)
    detto = re.sub("|".join(_SETTIMANA), lambda x: f"s{int(g.weekday() == _SETTIMANA[x[0]])}", detto)
    detto = re.sub(r"(?:nei )?(?:giorni )?(prefestiv|festiv|ferial|lavorativ)i\b", lambda x: f"s{int(festivo(g) if x[1] == 'festiv' else not festivo(g) and festivo(g + datetime.timedelta(1)) if x[1] == 'prefestiv' else not festivo(g) and (x[1] == 'ferial' or g.weekday() < 5))}", detto)
    # «Sabato dal 18 al 24 Gennaio», «Venerdì e Sabato dal 23 Gennaio al 6 Febbraio e dal 19 al 27 Febbraio», «dal Lunedì al Venerdì, dal 13 Giugno all'11 Settembre»: di sabato, e in tutti i periodi che seguono. «Sabato e dal 18 Gennaio…» sono due cose.
    detto = re.sub(r"(s[01](?:(?:, ?| e | ed )s[01]){0,6})(?: |, ?)(p[01](?:(?:, ?| e | ed )p[01]){0,20})", lambda x: x[2] if "1" in x[1] else x[2].replace("1", "0"), detto)
    # «Tutti i giorni escluso il 25 Dicembre», «nei giorni feriali escluso il Sabato» (treni veri: sparivano, e il conto diceva «in tutto»): si legge se dopo «escluso» c'e' una fila di una cosa sola, se no a chi si riferisce non si sa
    detto, *tolti = _ESCLUSO.split(re.sub(r"^(?:tutti i giorni|ogni giorno|sempre|giornalmente)(?=,? (?:esclus|eccetto|tranne|salvo|ad eccezione))", "s1", detto))
    if len(tolti) > 1 or tolti and not _UNA_FILA.fullmatch(tolti[0]) or re.sub(r"[spd][01]|\b(?:e|ed|nonche|anche|giornalmente|e' previsto)\b|[,; ]", "", detto):
        return None
    return (bool(re.search(r"[spd]1", detto)) and not (tolti and "1" in tolti[0])) != bool(m[1])


def _stazione(nome: str) -> str:
    """Come si chiama negli indirizzi di quel sito. "" = li' non c'e', o e' il nome di una persona («vado in treno da Ines a Lecce»): fuori vanno solo stazioni vere."""
    sua = re.sub(r"[^a-z0-9]+", "_", _piatto(nome).replace("s. m. novella", "santa maria novella")).strip("_")
    sua = _IN_INGLESE.get(sua, sua)
    sua = _LA_SUA.get(sua, sua)
    corta = re.sub(r"(?<![a-z0-9])(?:san|santa|santo|sant)_", "s_", sua)
    if (_piatto(nome) in _DELLE_PERSONE or _piatto(nome) in _ANCHE_PAROLE and _piatto(nome) not in stazioni.NOMI) and not in_che_citta._posti(nome):
        return ""
    if trovata := next((s for s in (sua, corta, f"{corta}_centrale") if s in stazioni.NOMI), ""):
        return trovata
    simili = [s for s in stazioni.NOMI if s.startswith(f"{corta}_")] if len(corta) > 4 else []   # «Desenzano» -> desenzano_del_garda_sirmione
    return simili[0] if len(simili) == 1 else ""


def _nome_qui(testo: str, vale=_stazione) -> str:
    """Il posto con cui comincia il testo, il piu' lungo che si conosce: «Polignano a Mare per due notti» -> «Polignano a Mare»."""
    parole = (m := re.match(r"(?:[^\W\d_][\w'’.-]*\s?){1,6}", testo[:90])) and m[0].split() or []
    return next((n for k in range(len(parole), 0, -1) if vale(n := " ".join(parole[:k]).rstrip(" .'’-"))), "")


# ---- che giorno, e in che direzione (31/12/2026: un giorno non capito diventava oggi, e «e il ritorno?» ridava l'andata)
_NUMERI = {n: str(i) for i, n in enumerate("uno due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove venti ventuno ventidue ventitre ventiquattro venticinque ventisei ventisette ventotto ventinove trenta trentuno".split(), 1)}
_UN_GIORNO = rf"(?:oggi|domani|dopodomani|stasera|{'|'.join(_SETTIMANA)}|natale|pasqua|pasquetta|epifania|befana|ferragosto|feste|\d{{1,2}} (?:{_MESE})|primo gennaio|\d{{1,2}}/\d{{1,2}})"
_ALTRO_GIORNO = re.compile(rf"\b(?!oggi|stasera){_UN_GIORNO}|\b(?:{_MESE})\b|\bil (?:giorno )?\d{{1,2}}\b")
_NON_SI_SA = re.compile(rf"\bcapodanno\b|\bogni (?:{'|'.join(_SETTIMANA)})\b|\bgiorn[oi] (?:dopo|prima|successiv\w|seguent\w)\b|\b(?:(?:dopo|prima d(?:i|el|ella)|entro|dal?|dalla|fino al?|fino alla|esclus\w|tranne) |d(?:all|ell)')(?:il |la |l'|le )?{_UN_GIORNO}\b|\b\d{{1,2}} (?:e|o|ed|oppure) (?:il |l')?\d{{1,2}} (?:{_MESE})\b")
_UN_SABATO = re.compile(rf"\b(?:un|una|di) (?:{'|'.join(_SETTIMANA)})\b")   # «un sabato di febbraio»: il giorno lo sceglie cerca_bene, e il titolo dice quale
_AL_RITORNO = re.compile(r"\b(?:(?:per\sil|il|al|di)\s(?:viaggio\sdi\s)?ritorno|viceversa|(?:in|nel)\ssenso\s(?:contrario|opposto|inverso)|al\scontrario|all'inverso|per\s(?:tornare|rientrare|ritornare|il\srientro)|ritorno(?=\W{0,3}$))\b", _I)
_E_POI_TORNA = re.compile(r"\b(?:e\s(?:poi\s)?(?:il\s|al\s|per\s(?:il\s)?)?(?:ritorn|torn|rientr)\w{1,5}|e\sviceversa|ritorno|(?:torn|rientr|ritorn)(?:o|iamo))\b", _I)


_MONTHS = "january february march april may june july august september october november december".split()
_ALL_INGLESE = re.compile(rf"\b(?:on\s|for\s)?(?:the\s)?(?:(\d{{1,2}})(?:st|nd|rd|th)?\s(?:of\s)?({'|'.join(_MONTHS)})|({'|'.join(_MONTHS)})\s(?:the\s)?(\d{{1,2}})(?:st|nd|rd|th)?)\b(?![\d:])", _I)   # «on January 2nd», «2 January»


def _il_tre(m: re.Match) -> str:
    """«E il 3?»: il 3 che viene, col suo mese."""
    oggi, n = cerca_bene.oggi_da_lui(), int(m[1])
    dopo = next((g for k in range(62) if (g := oggi + datetime.timedelta(k)).day == n), None)
    return f"il {n} {tempo.MESI[dopo.month - 1]}" if dopo else m[0]


# «Quanto si spende per andare in treno…», «quanto viene il treno…»: e' «quanto costa» (31/12/2026). E «costo biglietto treno Lecce Roma» comincia da «treno», se no i due posti non si vedono
_QUANTO_SPENDE = re.compile(r"^quanto (?:(?:mi |ci )?(?:viene|verrebbe|verra|verrà)(?: a costare)?|(?:si|mi|ci) (?:spende|paga|costa|costerebbe)|(?:pago|spendo|spenderei|pagherei|dovrei (?:spendere|pagare)))(?: di| per)? (?=(?:(?:andare|viaggiare) )?(?:in |il |un |del )?tren[oi]\b)|^(?:costo|prezzo) (?:del )?bigliett[oi] (?:per )?(?:il )?(?=tren[oi]\b)|^bigliett[oi] (?=tren[oi]\b)", _I)


def _in_chiaro(testo: str) -> str:
    """La stessa frase, coi giorni scritti come li legge cerca_bene: «5/1» e «il sei gennaio» li perdeva, e «a capodanno» per lui e' la sera prima."""
    t = tempo.giorni_in_chiaro(" ".join(testo.replace("’", "'").split()))
    t = _QUANTO_SPENDE.sub("quanto costa ", t)
    t = _ALL_INGLESE.sub(lambda m: f"il {m[1] or m[4]} {tempo.MESI[_MONTHS.index((m[2] or m[3]).lower())]}", t)
    t = re.sub(r"\b(?:a|(?:nel|il) giorno di) capodanno\b(?: (?:del )?20\d\d)?|\b(?:il )?primo (?:giorno )?dell'anno\b", "il primo gennaio", t, flags=_I)
    t = re.sub(r"\bl'ultimo (?:giorno )?dell'anno\b", "il 31 dicembre", t, flags=_I)
    if re.search(rf"\b(?:1|1°|primo) gennaio\b|(?<!\d)0?1/0?1(?!\d)", t, _I):   # «1 gennaio 2027, Capodanno»
        t = re.sub(r"[,(]?\s?\b(?:per |a )?capodanno\b\)?", " ", t, flags=_I)
    t = re.sub(rf"\b({'|'.join(_NUMERI)}) (?=(?:{_MESE})\b)", lambda m: _NUMERI[m[1].lower()] + " ", t, flags=_I)
    t = re.sub(r"(?<![\d/.:'-])(?<!\bil )(\d{1,2}/\d{1,2})(?![\d])", r"il \1", t)
    t = re.sub(rf"\bil (?:giorno )?(\d{{1,2}})(?![\d/.:°º-])(?!\s(?:{_MESE}|gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)\b)", _il_tre, t, flags=_I)
    return " ".join(re.sub(r"\b(?:solo )?andata(?: e ritorno)?\b|\ba/r\b", " ", t, flags=_I).split())


def _giorno(testo: str, v=None, posti=()) -> datetime.date | bool | None:
    """Il giorno che dice, None se non ne dice nessuno, False se non si capisce o sono piu' d'uno: «dopo le feste», «a gennaio», «sabato e domenica», «la notte di capodanno». Mai oggi per sbaglio."""
    v = v or cerca_bene.capisci(testo := _in_chiaro(testo))
    if _NON_SI_SA.search(piatto := _piatto(testo)) or v.settimana and not _UN_SABATO.search(piatto) or v.mese and not v.giorni or len(set(v.giorni)) > 1:
        return False
    if v.giorni or not _ALTRO_GIORNO.search(piatto):
        return v.giorni[0] if v.giorni else None
    # Un giorno c'e', e cerca_bene l'ha lasciato nel racconto: «sabato porto Ines al mare a Bari: che treni partono da Lecce?». Vale se sta accanto a uno dei due posti; «un giorno qualsiasi di febbraio» no
    pezzi = re.split(r"[,.;:?!]+", testo)
    suoi = {x for p in [p for p in pezzi if any(y and y.lower() in p.lower() for y in posti)] or pezzi for x in cerca_bene.capisci(p).giorni}
    return suoi.pop() if len(suoi) == 1 else False


# Le parole di chi vuole orari e partenze. Se ne resta un'altra («c'e' il wifi?», «quanto inquina?», «dopo le feste», «passando per Foggia») l'elenco non si mette: prima si vietavano quelle che non andavano bene, e ne mancava sempre una.
_SI_DICE = frozenset("""treno treni train trains freccia frecce frecciarossa frecciargento frecciabianca intercity regionale regionali veloce veloci diretto diretti diretta orario orari partenza partenze arrivo arrivi corsa corse coincidenza coincidenze
 parte parta partono partire parto partiamo arriva arrivano arrivare arriviamo arrivarci prende prendo prendere prendiamo prendono va vado andare andarci andiamo vanno viaggio viaggiare viaggia viaggiamo portare porto accompagnare accompagno mandare torno tornare torniamo
 ritorno ritornare rientro rientrare devo dobbiamo deve devono dovrei vorrei vorremmo voglio vogliamo vuole posso possiamo puo puoi potresti riesci riesco essere trovarmi stare dire dimmi dirmi dici dammi darmi trova trovami trovare trovi cerca cerco cercami cercare cerchi mostra mostrami fammi vedere guarda guardami controlla controllami
 fai fare fa fate facciamo fanno faccio circola circolano passa passano sto stiamo cercando partendo arrivando volessi volessimo volevo volevamo potrei potremmo potete sapete riusciamo sarebbe sarebbero scrivimi suggerisci suggeriscimi aiutami interessa interessano scegliere vedi vediamo volendo dovessi pensavo penso
 tutti tutte tutto ogni qualche alcuni alcune altri altre altro eventuali vari varie cosa ce ne li vi col coi sui sulla sulle mio mia nostro nostra proprio solo soltanto pure magari cioe quindi dunque insomma appunto praticamente gentilmente cortesemente domattina intorno giorno giorni giornata giornaliero giornalieri giornaliere volte spesso frequenza frequenti rapido rapidi rapida tratta linea percorso tragitto
 sul com it foglio file nota tabella documento excel word pdf desktop scrivania link metti mettili mettimeli mettere salva salvali salvameli scrivili scriverli mandami mandameli guidami qualsiasi qualunque italia informazioni info ricerca online internet web sito siti giusto giusti adatto adatti tardissimo prestissimo possibilmente cinque sei sette otto nove dieci due tre quattro alba
 elenca elencami elenco lista serve servono servirebbe mi ci si ti c e ed sono esiste esistono ho hai ha abbiamo avrei bisogno so sai sapere consigli consiglia consigliami conviene meglio migliore comodo comodi utile utili disponibile disponibili possibile prenota prenotami prenotare compra comprami comprare
 primo primi prima ultimo ultimi ultima prossimo prossimi prossima successivo successivi dopo entro verso circa fino a ad al alla alle all ai dalle dal dall dalla da delle del della dell dei degli di tra fra nel nella in con per su il lo la i gli le l un uno una quello quelli questo questa questi che qual quale quali quanto quanti quanta quante quando come dove anche ancora poi ma pero se o oppure
 costa costano costo costi costerebbe costerebbero prezzo prezzi biglietto biglietti economico economici caro meno piu presto tardi dura durata durano lungo tempo mette mettono impiega ore ora oraria orarie minuti stazione stazioni centrale
 oggi domani dopodomani stasera stamani adesso subito mattina mattinata mattino pomeriggio sera serata mezzogiorno pranzo cena lunedi martedi mercoledi giovedi venerdi sabato domenica gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre
 natale pasqua pasquetta epifania befana ferragosto immacolata san santo stefano silvestro confronta confrontami confronto confrontare aereo aerei volo voli pullman bus autobus auto macchina persone persona adulti adulto ragazzi noi io lui lei loro siamo
 ciao jack grazie favore piacere cortesia scusa scusami senti ok allora buongiorno buonasera salve ehi hey bene perfetto trenitalia italo
 from to the an is are there any what which when how time does do leave leaves depart departs arrive arrives first last next earliest latest find me show please much cost ticket tickets tomorrow today tonight morning afternoon evening on at for and of get go going need want schedule timetable
 monday tuesday wednesday thursday friday saturday sunday january february march april may june july august september october november december""".split())
_CHI_VIAGGIA = re.compile(rf"\b(?:per|x|con|insieme\sa|for|with|port\w{{1,5}}|accompagn\w{{1,5}}|mand\w{{1,5}}|serve\sa|servono\sa)\s(?:(?:me|noi|lui|lei|loro)\b|{_CHI_E})(?:\s(?:e|ed)\s(?:(?:me|noi|lui|lei|loro)\b|{_CHI_E}))?|"
                          rf"(?:\bio\se\s)?{_CHI_E}(?=\s(?:va|vanno|andiamo|prende|prendono|prendiamo|deve|devono|dobbiamo|parte|partono|partiamo|vuole|vogliono|vorrebbe|viaggia|torna|arriva)(?![\w'’]))", _I)
_PER_COSA = re.compile(r"\bper\s(?:(?:il|la|lo|i|gli|le|un|una|uno)\s|l'\s?|un'\s?|(?=lavoro|studio|motivi|vacanza|affari|(?:andare|fare|vedere|visitare|accompagnare|portare|incontrare|trovare|assistere|partecipare|lavorare|studiare|festeggiare)\b))(?!\d|(?:prossim|prim|ultim|tren|frecc|regional|intercity|bigliett|viaggi)\w)[^,.;:?!]{1,80}", _I)   # «per il concerto di Ines», «per la chemio»: perche' ci va non cambia gli orari
# «... e un hotel a Rimini con la piscina», «un hotel a Rimini e un treno da Lecce»: e' un'altra richiesta, e gli orari restano quelli
_E_DORMIRE = re.compile(r"(?:\b(?:e|ed|poi|anche)\s){0,3}(?:\b(?:(?:trova|cerca|prenota|dimmi|mostra)(?:mi)?|(?:dormire|pernottare|stare)\sin)\s)?(?:\b(?:un|una|il|gli|degli|dei|qualche)\s|\bl['’]\s?)(?:hotels?|albergh?[oi]|b\s?(?:&|e)\s?b|bed|ostell[oi]|alloggi[oi]?|appartament[oi]|camer[ae]|posto\s(?:letto|per\sdormire|dove\sdormire))\b"
                        r"[^,.;:?!]{0,80}?(?=\s(?:e|ed|poi)\s(?:(?:un|il|i|dei|anche|poi)\s){0,2}tren|[,.;:?!]|$)", _I)
_NUMERI_CHIARI = re.compile(rf"\b(?:second|terz|quart|quint)[oa]\s(?=(?:{'|'.join(_SETTIMANA)}|luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì])\b)|\ba\scasa(?:\s(?:mia|sua|nostra))?\b|\b(?:il\sgiorno\s)?\d{{1,2}}[°º]?\s(?:{_MESE}|gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)\b\.?|\b20\d\d-\d\d-\d\d\b|\b\d{{1,2}}/\d{{1,2}}(?:/(?:20)?\d\d)?(?![\d/])|(?<=\bil\s)\d{{1,2}}-\d{{1,2}}(?![\d-])|\b202\d\b|\bil\s(?:giorno\s)?\d{{1,2}}(?![\d.:/-])|"
                            r"\b(?:alle|all'|dalle|delle|le|ore|at|after|before|by)\s?\d{1,2}(?:[:.,]\d\d)?(?:\se\s(?:mezz[ao]|un\squarto|\d{1,2}))?(?![\d:.]\d)|\be\sle\s\d{1,2}(?:[:.]\d\d)?|\b(?:tra|fra)\s(?:un|una|\d{1,3})\s(?:giorn[oi]|settiman[ae]|or[ae]|minuti)\b|\b(?:tra|fra)\sun'ora\b|\b(?:tra|fra)\s(?=le\s\d)|"
                            r"\b(?:in\s)?\d\s(?:person[ae]|adult[io]|passegger[io]|ragazzi|posti|bigliett[io])\b|\bin\s\d\b(?!\s?or)|\b(?:sotto|meno\sdi|entro|massimo)\s(?:i\s|gli\s)?\d{1,4}\s?(?:euro\b|€)", _I)
_UNA_DOMANDA = re.compile(r"^\W*(?:e\s|ma\s|poi\s)?(?:che|qual[ei]?|quant[oaie]|a\sche|da\sche|dove|quando|come|chi|cosa|perch[eé]|c'\s?[eè]|ci\ssono|mi\s|dimmi|trov|cerc|poss|puoi)|\?\W*$", _I)


_DI_QUALCUNO = re.compile(rf"\W{{0,3}}(?:(?:di|da|dei|dai|del|dal|della|dalla|presso|vicino\sa|e)\s)?{_CHI_E}\W{{0,3}}", _I)


def _di_altri(chiede: str, racconta: str) -> bool:
    """«Casa in affitto a Lecce, di mia zia Ines»: quello che aggiunge e' solo di chi e'. «Cerchiamo casa a Bari io e mia moglie» no."""
    return bool(_DI_QUALCUNO.fullmatch(racconta)) and not re.search(r"(?i)\bio(?:\s(?:e|con))?\W*$", chiede)


def _non_capite(testo: str, *posti: str) -> list[str]:
    """Di quello che chiede, le parole che non si sanno leggere, tolti i posti, chi viaggia e perche' ci va. «Siamo in 4», «parto presto»: quello che racconta e basta non conta, se non e' lui a dire del treno."""
    d = solo_la_cosa.divisa(testo)
    chiede, di_qui = d.domanda or testo, [x for x in posti if x]
    if _di_altri(chiede, d.racconto) or (di_chi := next((p for p in re.split(r"[,;:]\s", chiede)[1:] if re.match(r"(?:di|da|dei|dai|del|dal|della|dalla|presso|vicino)\s", p) and _DI_QUALCUNO.fullmatch(p)), "")):   # «..., di Ines Verdolini»
        return [d.racconto or di_chi]
    a_pezzi = lambda x: [p for p in re.split(r"(?<=[?!])\s|[,;.:!]+(?=\s|$)|\s-\s", x) if p and p.strip()]
    pezzi = a_pezzi(chiede)
    pezzi = [p for p in pezzi if _UN_TRENO.search(p) or _UNA_DOMANDA.search(p) or any(_piatto(x) in _piatto(p) for x in di_qui)] or pezzi
    fuori = []
    for p in pezzi + [p for p in a_pezzi(testo) if _UN_TRENO.search(p) and p not in chiede]:
        for x in sorted(di_qui, key=len, reverse=True):
            p = re.sub(rf"(?<!\w){re.escape(x)}(?!\w)", " ", p, flags=_I)
        p = _E_DORMIRE.sub(" ", p)
        p = _NUMERI_CHIARI.sub(" ", conti_detti.cifre(" ".join(_CHI_VIAGGIA.sub(" ", " ".join(p.split())).split())))
        fuori += [x for x in re.findall(r"[^\W_]+", _piatto(_PER_COSA.sub(" ", " ".join(p.split())))) if x not in _SI_DICE]
    return fuori


def _voluto(domanda: str, detto: str = ""):
    """(da dove, a dove, il giorno, da che ora) o None: non parla di un treno, manca un pezzo, o resta una parola che non si capisce. detto: la frase dell'utente com'e'; quella da cercare puo' dire meno, o venire da due messaggi: «treni da Lecce a Bari domani» e poi «e il ritorno?»."""
    if not isinstance(domanda, str) or not 8 < len(domanda) <= 300 or not _UN_TRENO.search(domanda) or _ANCHE_ALTRO.search(nuda := _CHE_TRENO.sub("treno", domanda)):
        return None
    t = _in_chiaro(re.sub(r"(?i)\b(reggio)\s{1,3}nell['’]\s?(?=emilia\b)", r"\1 ", nuda))
    letta = lambda x: cerca_bene.capisci(re.sub(r"\b([A-ZÀ-Þ][\w']{2,20})\sa\sMare\b", r"\1-a-Mare", x))
    v = letta(t)
    if (senza := _E_DORMIRE.sub(" ", t)) != t and (solo := letta(senza)).da and solo.dove:   # «... e un hotel a Rimini per due notti»: le notti non sono i giorni del treno
        t, v = senza, solo
    if not v.da or not v.dove:
        return None
    da, a = v.da.replace("-a-Mare", " a Mare"), v.dove.replace("-a-Mare", " a Mare")
    if any(not _stazione(x) and _nome_qui(x) for x in (da, a)):   # «da Lecce di Ines a Bari»
        return None
    detto = " ".join(detto.split()) if isinstance(detto, str) else ""
    sua, lunga = detto == " ".join(domanda.split()), len(detto) > 300
    detto = "" if sua or lunga else _E_DORMIRE.sub(" ", _in_chiaro(detto))
    suo = cerca_bene.capisci(detto) if detto else None
    fine = max(t.lower().find(x.lower()) + len(x) for x in (da, a))
    altra = re.compile(rf"\b(e\s)?da(?:l|lla|ll')?\s?{re.escape(a)}\s(?:a|per|verso)\s{re.escape(da)}(?!\w)", _I).search(t, fine)
    torna, poi = _AL_RITORNO.search(t, fine), _E_POI_TORNA.search(t, fine)
    if altra:   # «e da Bari a Lecce?» dopo «treni da Lecce a Bari»
        torna, poi = (None, altra) if altra[1] else (altra, None)
    elif torna and (sua or poi and poi.start() < torna.start() or re.match(rf"\s(?:a|per|verso)\s(?:casa|{re.escape(a)})(?!\w)", t[torna.end():], _I)):   # «domani e il ritorno domenica»: prima l'andata. «Da Bari a Lecce per tornare a casa»: i posti li ha detti nel verso giusto
        torna = None
    chiede = t
    if torna:   # il ritorno: i due posti si scambiano, e vale il giorno detto per ultimo
        prima, coda = t[:torna.start()], t[torna.end():].strip(" ?!.")
        if suo and not _dopo(t, detto):   # non e' la sua frase messa in fondo: l'ha scritta l'AI, e non si sa se i posti li ha gia' girati
            return None
        giorno, ora = (_giorno(coda), cerca_bene.capisci(coda).ora) if coda else (None, None)
        giorno, da, a, chiede = _giorno(prima) if giorno is None else giorno, a, da, prima if altra else f"{prima} {coda}"
    elif poi:   # «domani e ritorno il 6 gennaio»: l'andata. Se dice solo quando torna, quando parte non si sa
        chiede = t[:poi.start()]
        if (giorno := _giorno(chiede)) is None and (giorno := _giorno(t)) is not None and not altra:
            return None
        ora = cerca_bene.capisci(chiede).ora
    else:
        giorno, ora = _giorno(t, v, (da, a)), v.ora
    if suo:   # la frase dell'utente e' un'altra: il giorno e' quello che ha detto lui («domani vado a Bari, che treni ci sono?», e si cerca «treni Lecce Bari»)
        strane = _non_capite(_AL_RITORNO.sub(" ", detto), da, a, *(x for x in (suo.da, suo.dove) if x and _stazione(x)))   # «treno Ines Bari»: Ines non e' un posto
        quando, stessi = _giorno(detto, suo, (da, a)), {suo.da, suo.dove} == {v.da, v.dove}
        if (stessi or not all(x and _stazione(x) for x in (suo.da, suo.dove))) and _UN_TRENO.search(detto) and strane:   # «sto andando in treno..., che leggo?»: nelle parole da cercare non si vede piu'
            return None
        if stessi and quando is False and giorno in suo.giorni and not suo.settimana and not _NON_SI_SA.search(_piatto(detto)):   # «sabato e domenica», e si cerca prima sabato
            quando = giorno
        if (stessi or not (suo.da and suo.dove)) and quando is not None:
            giorno, ora = quando, suo.ora if suo.ora is not None else ora
        if giorno is None and (strane or not (_UN_TRENO.search(detto) or _dopo(t, detto) or any(_piatto(x) in _piatto(detto) for x in (da, a)))) or set(strane) & set(re.findall(r"[^\W_]+", _piatto(t))):   # «e dopo le feste?», «si', grazie»: che giorno, non si sa
            return None
    if giorno is False or giorno is None and (lunga or _PER_COSA.search(chiede)) or not suo and _non_capite(chiede, da, a):   # «per il concerto di Ines»: quand'e', non si sa
        return None
    oggi, adesso, detta = cerca_bene.oggi_da_lui(), cerca_bene.ADESSO.get(), giorno is not None
    giorno = giorno or oggi
    if not 0 <= (giorno - oggi).days <= 120:   # l'orario cambia a giugno e a dicembre
        return None
    if adesso and giorno == oggi:
        if ora is not None and ora < adesso.hour and not detta:   # «alle 9», e sono le 14: domani? stasera? Non si sa
            return None
        ora = max(ora or 0, adesso.hour)
    return da, a, giorno, ora


def _dopo(testo: str, detto: str) -> bool:
    """La frase dell'utente e' in fondo al testo da cercare: «treni da Lecce a Bari domani» + «e il ritorno?» -> «treni da Lecce a Bari domani il ritorno»."""
    sua = re.sub(r"^(?:(?:e|ed|ma|invece|and)[ ,]+)?", "", _piatto(detto)).rstrip("?!. ")
    return bool(sua) and _piatto(testo).rstrip("?!. ").endswith(sua)


def _minuti(ora: str) -> int:
    return int(ora[:2]) * 60 + int(ora[3:5])


def _blocchi(pagina: str):
    """I dati scritti nella pagina. Con una regola sola, trecentomila caratteri di «<script» aperti la fermavano venti secondi."""
    for pezzo in pagina.split("</script>")[:-1]:
        i = pezzo.rfind("<script")
        j = pezzo.find(">", i, i + 200) if i >= 0 else -1
        if j > 0 and "ld+json" in pezzo[i:j]:
            yield pezzo[j + 1:]


def leggi(pagina: str, giorno: datetime.date, fra: tuple[str, str] = ("", "")) -> list[tuple[str, str, str]]:
    """[(parte, arriva, che treno)] di quel giorno, in ordine. [] = la pagina non e' fatta cosi', o e' di altre due stazioni."""
    return _tutti(pagina, giorno, fra)[0]


def _tutti(pagina: str, giorno: datetime.date, fra: tuple[str, str]) -> tuple[list[tuple[str, str, str]], list[tuple[str, str, str]]]:
    """(quelli che quel giorno ci sono, quelli con una nota che non si sa leggere)."""
    treni, note_di, prima, poi, pagina = {}, {}, *(s.split("_")[0] for s in fra), pagina[:3_000_000]
    for blocco in _blocchi(pagina):
        try:
            dati = json.loads(blocco)
        except ValueError:
            continue
        for lista in (x for x in (dati.get("@graph") or [dati] if isinstance(dati, dict) else []) if isinstance(x, dict) and x.get("@type") == "ItemList"):
            for voce in lista.get("itemListElement") or ():
                t = voce.get("item") if isinstance(voce, dict) else None
                if isinstance(t, dict) and t.get("@type") == "TrainTrip" and re.fullmatch(r"\d\d:\d\d", str(t.get("departureTime"))) and re.fullmatch(r"\d\d:\d\d", str(t.get("arrivalTime"))):
                    nome = re.sub(r"^Treno | Alta Velocit\S+", "", html.unescape(str(t.get("name") or ""))).split(" → ")[0]
                    numero = str(t.get("trainNumber") or "")
                    treni[numero] = (t["departureTime"], t["arrivalTime"], (nome[:nome.find(numero) + len(numero)] if numero and numero in nome else nome)[:60], _piatto(str((t.get("departureStation") or {}).get("name"))), _piatto(str((t.get("arrivalStation") or {}).get("name"))))
    # Le note stanno nella tabella, una riga sotto al treno: «Da LECCE a CASERTA: Non circola dal 18 Gennaio al 2 Febbraio». Divisa coi pezzi fissi: con una regola, un milione e mezzo di «<tr » la fermava due secondi (31/12/2026)
    righe = pagina.split('id="treno-')
    for n, pezzo in enumerate(righe[1:], 1):
        riga, finita, _resto = pezzo[:20_000].partition("</table>")
        if "<tr" in righe[n - 1][-130:] and (finita or n < len(righe) - 1 and len(pezzo) <= 20_000):   # una riga tagliata a meta' puo' aver perso la sua nota
            note_di[riga[:13].split('"')[0]] = riga
    fuori, dubbi = [], []
    for numero, (parte, arriva, nome, da, a) in treni.items():
        if prima not in da or poi not in a:
            continue
        note = [(_piatto(html.unescape(tratta)), html.unescape(re.sub(r"<[^<>]{1,200}>", " ", nota))) for tratta, nota in re.findall(r"<strong>\s*(Da .{3,120}?):\s*</strong>(.{0,900}?)(?=<strong>|</div>|</td>)", note_di.get(numero, ""), re.S)]
        quel_giorno, sale_qui = bool(note) or None, f"da {da} a "   # senza una nota non si sa quando c'e': meglio non dirne niente, come di una che non si sa leggere
        ci_sale = any(tratta.startswith(sale_qui) for tratta, _nota in note)
        for tratta, nota in note:
            pezzi = re.fullmatch(r"da (.{2,60}?) a (.{2,60})", tratta)
            if pezzi and (pezzi[1] == a or pezzi[2] == da):   # il tratto dopo che e' sceso, o prima che salga
                continue
            c_e = circola(nota, giorno)
            if c_e is False and ci_sale and not tratta.startswith(sale_qui) and not (tratta.endswith(f" a {a}") and arriva > parte):   # passata la mezzanotte la nota e' quella del giorno dopo: l'Intercity Notte delle 22:15 di domenica, da Bari a Roma, «circola il Lunedì»
                c_e = circola(nota, giorno + datetime.timedelta(1))
            quel_giorno = False if c_e is False or quel_giorno is False else quel_giorno and c_e
        if quel_giorno is not False:
            (fuori if quel_giorno else dubbi).append((parte, arriva, nome))
    return sorted(set(fuori)), sorted(set(dubbi))


def _riga(t: tuple[str, str, str]) -> str:
    dura = (_minuti(t[1]) - _minuti(t[0])) % 1440
    return f"{t[0]} → {t[1]} | {dura // 60} h {dura % 60:02d} min | {t[2]}"


def scritti(treni: list[tuple[str, str, str]], domanda: str, ora: int | None, altri: int = 0, partiti: bool = False) -> str:
    """Le righe per l'AI: quelli che servono a lui, e quanti ce ne sono. altri: quelli che non si sa se ci sono, e allora «in tutto» e «l'ultimo alle» non si scrivono. partiti: oggi qualcuno e' gia' andato, e qui non c'e'."""
    che, tutti = _DI_QUEL_TIPO.search(domanda), treni   # «i regionali da Lecce a Brindisi»
    treni = [t for t in treni if (che[1] or che[2]).lower() in t[2].lower()] or treni if che else treni
    tipo = lambda di: " di quel tipo" if len(di) < len(tutti) else ""   # «i regionali»: gli altri diretti non sono contati
    quanti = lambda di: f"questi sono {len(scelti)} dei {len(di)}{tipo(di)} di sicuro" if altri else f"oggi ne devono ancora partire {len(di)}{tipo(di)}" if partiti else f"quel giorno i diretti{tipo(di)} sono {len(di)} in tutto"
    entro = cerca_bene.capisci(domanda).entro   # «che arrivi entro le 18»: gli ultimi che ci riescono
    if entro and (in_tempo := [t for t in treni if t[0] < t[1] <= "%02d:%02d" % entro]):
        scelti = in_tempo[-5:]
        return "\n    ".join(map(_riga, scelti)) + (f"\n    (questi arrivano entro le {entro[0]}:{entro[1]:02d}; {quanti(tutti)})" if len(tutti) > len(scelti) else "")
    uno_solo = 5 if _PRIMO.search(domanda) or _ULTIMO.search(domanda) else 0
    scelti = treni[-uno_solo:] if uno_solo and _ULTIMO.search(domanda) else treni[:uno_solo] if uno_solo and not ora else [t for t in treni if _minuti(t[0]) >= (ora or 0) * 60][:uno_solo or QUANTI] or treni[-3:]
    il_primo = "" if altri else f": l'ultimo alle {treni[-1][0]}" if partiti else f": il primo alle {treni[0][0]}, l'ultimo alle {treni[-1][0]}"
    return "\n    ".join(map(_riga, scelti)) + (f"\n    ({quanti(treni)}{il_primo})" if len(treni) > len(scelti) else "")


async def _scarica(url: str) -> str:
    async with webpage._cliente(8) as c:
        r = await c.get(url, headers={"User-Agent": "Mozilla/5.0 (compatible; JackBot/1.0)"})
        return webpage._decodifica(r.content, r.headers.get("content-type", "")) if r.status_code == 200 and str(r.url).startswith("https://www.e656.net/") else ""


# Il prezzo (31/12/2026): e656.net non ce l'ha, trenitalia.com da qui non si apre. Trainline scrive nel titolo da quanto parte quella tratta: e' il biglietto piu' basso trovato prenotando prima, non quello di quel giorno, e si dice.
PREZZI = "https://www.thetrainline.com/it/orari-treni/{}-a-{}"


def _da_quanto(pagina: str, da: str, a: str) -> str:
    """«23,70 €». "" = la pagina e' di un'altra tratta, o non c'e' scritto."""
    titolo = re.search(r"<title[^>]{0,80}>([^<]{1,300})<", pagina)
    t = " ".join(titolo[1].split()) if titolo else ""
    m = re.search(r"\bda (\d{1,3}(?:[.,]\d{2})?)\s?€", t)
    return f"{m[1].replace('.', ',')} €" if m and all(p in _piatto(t) for x in (da, a) for p in _piatto(x).split()[:1]) else ""


async def _il_prezzo(da: str, a: str) -> str:
    from . import dove_andare   # qui: porta con se' cerca_bene
    url = PREZZI.format(*(cerca_bene._trattini(x) for x in (da, a)))
    if not siti_lenti.si_aspetta(url):
        return ""
    try:
        return _da_quanto(await siti_lenti.in_tempo(url, dove_andare.scarica(url, 60_000), 4), da, a)
    except Exception as exc:  # noqa: BLE001 - senza prezzo restano gli orari
        print(f"[treni] prezzo non letto: {type(exc).__name__}", flush=True)
        return ""


async def trova(domanda: str, detto: str = "") -> dict | None:
    """{"titolo", "url", "testo", "elenco"}, come una pagina trovata dal motore di ricerca. None = non e' un treno fra due citta', non si sa che giorno, o la pagina non c'e'. detto: vedi _voluto."""
    if not (voluto := _voluto(domanda, detto)):
        return None
    da, a, giorno, ora = voluto
    fra = _stazione(da), _stazione(a)
    if not all(fra) or fra[0] == fra[1] or not siti_lenti.si_aspetta(DOVE):
        return None
    url = DOVE.format(*fra)
    costa = asyncio.create_task(_il_prezzo(da, a))
    try:
        treni, dubbi = await asyncio.to_thread(_tutti, await siti_lenti.in_tempo(url, _scarica(url), 6), giorno, fra)
    except Exception as exc:  # noqa: BLE001 - sito lento o cambiato: restano le altre pagine
        print(f"[treni] orario non letto: {type(exc).__name__}", flush=True)
        costa.cancel()
        return None
    if not treni:
        costa.cancel()
        return None
    adesso, partiti = cerca_bene.ADESSO.get(), []
    if adesso and giorno == adesso.date():   # alle 21:22 l'ultimo treno era quello delle 20:45 (31/12/2026)
        adesso = adesso.strftime("%H:%M")
        partiti, treni, dubbi = [t for t in treni if t[0] < adesso], [t for t in treni if t[0] >= adesso], [t for t in dubbi if t[0] >= adesso]
    testo = f"solo quelli che circolano quel giorno{' e devono ancora partire' if partiti else ''}; con un cambio possono essercene altri"
    if dubbi:
        testo += "; altri" + (f" {len(dubbi)} diretti hanno" if len(dubbi) > 1 else " 1 diretto ha") + " una nota particolare da controllare sulla pagina: può darsi che quel giorno ci siano"
    link = PREZZI.format(*(cerca_bene._trattini(x) for x in (da, a)))
    costa = await costa
    testo += "" if costa else ". I prezzi qui non ci sono"
    elenco = scritti(treni, domanda, ora, len(dubbi), bool(partiti)) if treni else f"nessuno: per oggi l'ultimo {'di quelli sicuri' if dubbi else 'diretto'} è partito alle {partiti[-1][0]}"
    if costa:   # in fondo all'elenco, e chiaro: messo sopra, il minimo comprando prima diventava «il prezzo all'ultimo momento» (31/12/2026)
        elenco += f"\n    (PREZZO: comprando con anticipo questa tratta parte da {costa}. Per {tempo.giorno_scritto(giorno)} il prezzo di ogni treno qui NON c'è, e di solito è più alto: dillo così, e che si vede su {link})"
    return {"titolo": f"Treni diretti da {da} a {a}, {tempo.giorno_scritto(giorno)}", "url": url, "testo": testo, "elenco": elenco}
