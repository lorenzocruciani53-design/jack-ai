"""«Hotel a Rimini», «un bilocale a Bari sotto i 700 euro», «treni Lecce Roma domani»: le pagine coi dati veri si aprono subito, insieme alla ricerca.

Dal motore di ricerca arrivavano Booking, Idealista e Trenitalia, che dal server non si lasciano leggere, e la risposta era «apri Booking e guarda» (31/12/2026, con un'AI vera, quattro volte su quattro). Queste invece si leggono:
l'indirizzo lo fa il codice (la citta', il prezzo massimo, i locali: niente altro di quello che ha scritto l'utente), e la pagina diventa un elenco corto, una riga per ogni casa o albergo. Pagina chiusa, citta' che non c'e', una condizione
che li' non si puo' controllare («con la piscina», «vicino alla stazione»): non si aggiunge niente, e si va avanti come prima. Sta sul server."""
from __future__ import annotations

import asyncio
import contextvars
import datetime
import functools
import os
import re
from dataclasses import replace
from urllib.parse import quote

from . import cerca_bene, dove_andare, elenchi_letti, in_che_citta, siti_lenti, solo_il_viaggio, solo_la_cosa, stazioni, tempo, treni_diretti, webpage

ACCESE = os.environ.get("JACK_PAGINE_DIRETTE", "1") != "0"   # con 0 non se ne apre nessuna, nemmeno quelle dei film (film_in_chat.py): per spegnerle senza pubblicare, e per le prove
ATTESA, RIGHE = 5, 10   # secondi; quante case o quanti alberghi
_I = re.IGNORECASE
_NOTTE = re.compile(r"\b(?:hotels?|albergh?[oi]|b\s?(?:&|e|and)\s?b|bed\s+(?:and|&|e)\s+breakfast|ostell[oi]|dove\s+dormire|alloggi[oi]?)\b", _I)
_CASA = re.compile(r"\b(?:cas[ae]|appartament[oi]|monolocal[ei]|bilocal[ei]|trilocal[ei]|quadrilocal[ei]|stanz[ae]|affitt[oi])\b", _I)
_AFFITTO, _VENDITA = re.compile(r"\b(?:affitt\w+|in\s+locazione)\b", _I), re.compile(r"\b(?:in\s+vendita|da\s+comprare|compr(?:o|are|erei|iamo)|acquist(?:o|are|erei)|vendono)\b", _I)
_STANZA, _LOCALI = re.compile(r"(?<!due )(?<!tre )(?<!quattro )(?<!cinque )(?<!\d )\b(?:stanz[ae]|posto\s+letto|camer[ae]\s+(?:singol[ae]|doppi[ae]|in\s+affitto))\b", _I), (("monolocal", "monolocali"), ("bilocal", "bilocali"), ("trilocal", "trilocali"), ("quadrilocal", "quadrilocali"))
# Le parole che possono stare accanto alla casa o all'albergo che cerca. Se ne resta una che non e' qui («con la piscina», «omicidio in hotel», «chi paga la caldaia?», «di Ines»), la pagina non si apre e c'e' la ricerca normale:
# prima si vietavano quelle che non andavano bene, e ne mancava sempre una (31/12/2026).
_SI_DICE = frozenset("""hotel hotels albergo alberghi b bb bed breakfast ostello ostelli dormire alloggio alloggi alloggiare pernottare pernottamento soggiornare soggiorno camera camere stanza stanze posto posti letto letti singola singole doppia doppie matrimoniale matrimoniali
 casa case appartamento appartamenti monolocale monolocali bilocale bilocali trilocale trilocali quadrilocale quadrilocali locale locali vani affitto affitti affittare affittasi locazione vendita vendesi vendono comprare compro comprerei compriamo acquistare acquisto acquisterei annunci
 mq m2 metri quadri quadrati piccolo piccola piccoli piccole grande grandi buon buono buona buoni buone bel bell bello bella belli belle carino carina carini carine decente libero libera liberi libere disponibile disponibili
 trova trovami trovare trovarmi trovi trovate cerca cerco cercami cercare cercarmi cerchi cerchiamo dai dici indicami indicarmi segnalami proponimi serve servono servirebbe vorrei voglio vogliamo vorremmo puoi potresti riesci dimmi dirmi dammi darmi mostrami mostra fammi vedere guarda consigli consiglia consigliami consigliare consigliarmi suggerisci suggeriscimi
 fai fa fare fate facciamo dire devi dovresti hai avete conosci sapete vedi vediamo potete riuscite aiutami pensando pensavo penso pensiamo spendendo viene vengono verrebbe verrebbero sto stiamo cercando interessa interessano
 all dall foglio file nota tabella documento excel word pdf desktop scrivania link metti mettile mettili mettere salva salvale salvali scrivila scrivile scrivili scrivilo mandami mandamelo mandameli guidami guide trovamene trovane cercamene dammene uno esempio esempi anzi ponte
 tutti tutte tutto altri altre altro altra ultimi ultime recenti qualsiasi qualunque online internet web rete sito siti ricerca ricerche su sui sul sulla sulle sugli nei negli nelle nell sullo con col d ne ce vi eventuali vari varie proprio solo soltanto pure magari cioe quindi dunque insomma appunto gentilmente cortesemente finire prossimi prossime possibilmente
 cento duecento trecento quattrocento cinquecento seicento settecento ottocento novecento mille duemila centomila duecentomila trecentomila
 elenca elencami elenco lista sapere sai devo dobbiamo dovrei prendere prendo prenotare prenota prenotami
 sotto sopra oltre fino entro massimo max meno piu poco budget euro eur mila spendere spendo spendiamo costo costi costa costano costino costerebbe prezzo prezzi tariffa tariffe caro cara cari care economico economica economici economiche conveniente convenienti low cost mese mensile mensili offerta offerte
 circa intorno tra fra adesso ora subito urgente urgentemente oggi domani dopodomani stasera stanotte notte notti sera prossimo prossima lunedi martedi mercoledi giovedi venerdi sabato domenica gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre
 capodanno natale pasqua pasquetta epifania befana ferragosto immacolata primo due tre quattro cinque sei sette otto nove dieci a ad al alla alle ai agli in nel nella di del della dei delle degli da dal dalla per il lo la i gli le l un uno una e ed che qual quale quali quanto quanti quante dove mi ci noi io se
 qualche alcuni alcune anche poi ma pero comunque ciao jack grazie favore piacere cortesia scusa scusami senti ok allora buongiorno buonasera salve ehi hey
 find me an cheap cheapest the and for from to night nights tonight tomorrow today under below less than euros need want looking show some please room rooms how much does where stay january february march april may june july august september october november december
 ich suche such mir ein eine gunstig gunstige gunstiges billig billiges procura um uma procuro busca buscame busco en para por noche noches manana hoy barato baratos hasta menos trouve moi cherche pour demain soir nuit nuits prix suche ein morgen heute nacht unter""".split())
_LA_CHIAMA = {"reggio-emilia": "reggio-nellemilia", "reggio-di-calabria": "reggio-calabria"}   # come le scrive il sito degli alberghi
_IN_ITALIANO = {"rome": "Roma", "rom": "Roma", "milan": "Milano", "naples": "Napoli", "florence": "Firenze", "venice": "Venezia", "turin": "Torino", "genoa": "Genova"}


# «In questi giorni gli alberghi costano molto di piu'»: il prezzo «a partire da» non vale nemmeno se la festa l'ha detta con la data (31/12/2026)
_SALGONO = {(12, 24), (12, 25), (12, 26), (12, 30), (12, 31), (1, 1), (1, 6), (8, 14), (8, 15), (8, 16)}
_IN_DUE = re.compile(r"\b(?:(?:per|siamo|in|x)\s+)*(?:due|2)\s+(?:persone|adult[ei]|ospiti|person[ae]?)\b|\b(?:siamo|per)\s+(?:in\s+)?due\b(?!\s+\w*(?:nott|giorn|settiman))|\b(?:per\s+)?(?:una\s+)?coppia\b|\bfor\s+two(?:\s+people)?\b", _I)   # il prezzo della pagina e' quello di una camera per due
_ESTERO = re.compile(r"\b(?:francia|spagna|grecia|germania|inghilterra|regno unito|irlanda|scozia|olanda|belgio|austria|svizzera|portogallo|croazia|slovenia|albania|romania|polonia|ungheria|svezia|norvegia|danimarca|turchia|egitto|tunisia|marocco|america|stati uniti|usa|"
                     r"canada|brasile|argentina|messico|cina|giappone|india|thailandia|australia|dubai|londra|parigi|madrid|barcellona|berlino|vienna|praga|budapest|lisbona|atene|amsterdam|bruxelles|dublino|monaco(?: di baviera)?|francoforte|marsiglia|nizza|valencia|siviglia|porto|"
                     r"istanbul|tokyo|bangkok|miami|new york|california|canarie|tenerife|ibiza|maiorca|creta|corfu|santorini|mykonos|zara|spalato|dubrovnik|tirana|bucarest|varsavia|zurigo|ginevra|lugano|london|paris|berlin)\b", _I)
_A_DOVE = re.compile(r"(?<![\w'’])(a|ad|à|in|en|em|di|per|da|(?:sul|al)(?=\slago\b))\s(?=[^\W\d_])", _I)
_UN_LAGO = re.compile(r"lago (?:di (?:como|garda|iseo|orta|bolsena|bracciano|braies|molveno|ledro|levico|caldaro|carezza|scanno|vico|resia|lugano)|maggiore|trasimeno)")   # non sono paesi, ma si conoscono: «un hotel sul lago di Como»
_DOPO_LA_COSA = re.compile(r"\b(?:hotels?|albergh?[oi]|b\s?(?:&|e|and)\s?b|breakfast|ostell[oi]|dormire|alloggi[oi]?|cas[ae]|appartament[oi]|(?:mono|bi|tri|quadri)local[ei]|stanz[ae]|affitt\w+|vendita)\b[^,.;:?!]{0,40}$", _I)
_UNA_STAZIONE = re.compile(r"_(?:centrale|termini|tiburtina|aeroporto|scalo|citta|nord|sud|est|ovest|porta|piazza)(?:_|$)")   # «Milano Centrale» e' il treno, non la citta'


@functools.lru_cache(2000)
def _un_paese(nome: str) -> bool:
    """Tutto e solo un paese che si conosce: «San Benedetto del Tronto», «Porto Cesareo», «Lido di Jesolo». «Lecce di Ines Verdolini» no: il nome e il cognome finivano nell'indirizzo della pagina (31/12/2026). Nemmeno «Paola», che puo' essere lei, e «Reggio», che non dice quale."""
    n = re.sub(r"^(?:lido|marina)_(?:di|d)_", "", re.sub(r"[^a-z0-9]+", "_", solo_la_cosa._liscio(nome)).strip("_"))
    if not n or n == "reggio" or _UNA_STAZIONE.search(n) or n in treni_diretti._ANCHE_PAROLE and not nome[:1].isupper():   # «hotel in centro», «casa in paese»
        return False
    return n in in_che_citta._TUTTI or n.replace("_", " ") in _IN_ITALIANO or bool(_ESTERO.fullmatch(n.replace("_", " ")) or _UN_LAGO.fullmatch(n.replace("_", " "))) or re.sub(r"(?<![a-z0-9])(?:san|santa|santo|sant)_", "s_", n) in stazioni.SENZA_STAZIONE or bool(treni_diretti._stazione(n.replace("_", " ")))


def _il_paese(domanda: str, dove: str) -> str:
    """Il paese, intero e da solo, com'e' scritto nella frase. Quello che gli sta intorno non ne fa parte, e se non si capisce ci pensa _non_capite. "" = non si sa."""
    visti = [(m, p) for m in _A_DOVE.finditer(domanda) if (p := treni_diretti._nome_qui(domanda[m.end():], _un_paese))]
    for m, p in visti:
        if m[1].lower() not in ("per", "da") and _DOPO_LA_COSA.search(domanda[max(0, m.start() - 60):m.start()]):   # «un hotel a Rimini, vengo da Lecce»: Rimini
            return p
    noti = list(dict.fromkeys(p for m, p in visti if m[1].lower() != "da"))
    return next((p for p in noti if solo_la_cosa._liscio(p) == solo_la_cosa._liscio(dove)), noti[0] if len(noti) == 1 else "")


_CHI_E = treni_diretti._CHI_E
# Per chi e', o a chi lo deve dire: non cambia che cosa si cerca. «Per mio padre Fulvio, che ha il diabete», «trova a Ines un hotel», «mia madre cerca casa». «A Lecce di Ines», «vicino a Ines» e «da Fulvio» restano, e non si capiscono.
_PER_LUI = re.compile(rf"\b(?:per|x|for|con|insieme\sa)\s(?:(?:me|noi|lui|lei|loro)\b|{_CHI_E})(?:\s(?:e|ed)\s(?:(?:me|noi|lui|lei|loro)\b|{_CHI_E}))?(?P<com_e>,?\sche\s(?:ha|hanno|è|e['’]|sono|fa|fanno|sta|stanno|soffre|deve|devono|viene|vengono|vive|studia|lavora)(?![\w'’])[^,.;:?!]{{0,60}}(?:,|(?=[.;:?!])|$))?|"
                      rf"\b(?:d[iì]['’]?|dillo|trov\w{{0,5}}|cerc\w{{0,5}}|consigli\w{{0,5}}|sugger\w{{0,5}}|(?<!in\s)affitt(?:o|a|are))\s(?:a|ad|al|alla)\s{_CHI_E}(?:\sche(?![\w'’]))?|(?:io\s(?:e|con)\s)?{_CHI_E}\s(?:cerca|cercano|cerchiamo|sta\scercando|stiamo\scercando|vuole|vogliamo|vorrebbe|vorremmo|ha\sbisogno\sdi|abbiamo\sbisogno\sdi)(?![\w'’])|\b(?:siamo\s)?io\s(?:e|con)\s{_CHI_E}(?=\W*$)|\b(?:sono|mi\schiamo)\s{_CHI_E}(?=[,.;:]|\s(?:e|ed)\s(?:cerco|vorrei|voglio|devo|ho|mi)\b)", _I)
_STA_LI = re.compile(r"\b(?:(?:mi|ci)\s)?(?:(?:abit|viv|studi|lavor|part|torn|arriv|pass|trasferisc)(?:o|iamo)|trasferiamo|sono|siamo|sto|stiamo|vengo|veniamo|vado|andiamo|andare|stare|tornare|tren[oi]|frecc\w{4,9}|intercity)\s(?:(?:oggi|domani|dopodomani|stasera|sabato|domenica)\s)?[§¤](?:\s{1,3}[§¤])?", _I)
_COSI_SI_DICE = re.compile(r"\b(?:non\s(?:(?:posso|voglio|vorrei|possiamo|vogliamo)\s)?(?:spend\w{1,5}|super\w{1,4}|cost\w{1,4}|pi[uù]\sdi|oltre)|(?:ci|quali|quanti|quante)\ssono|c['’]\s?(?:è|e['’]?)|(?:quanto|che\s(?:affitto|canone))\s(?:si\spaga(?:no)?|pago|paghiamo|pagherei|pagheremmo)|nuov[ei]\sannunci|(?:che\s)?non\s(?:(?:sia|siano|costi|costino)\s)?(?:troppo|tanto|molto)(?=\scar[oaie]|\W*$)|(?:ho|abbiamo|avrei|avremmo)\sbisogno|st(?:o|iamo)\scercando|si\s(?:affitt\w{1,4}|vend\w{1,4}|trovano)|what['’]?s|i['’]m|"
                          r"l['’]\s?ultimo\s(?:giorno\s)?dell['’]\s?anno|san(?:to)?\s(?:stefano|silvestro|valentino)|o\s(?=(?:un[ao]?\s|in\s)?(?:hotel|albergh?[oi]|b\s?(?:&|e)\s?b|bed|ostell|cas[ae]\b|appartament)))(?![\w'’])", _I)
_IL_TRENO = re.compile(r"[^,.;:?!]{0,120}\b(?:tren[oi]|frecc\w{4,9}|intercity|vol[oi]|aere[oi])\b[^,.;:?!]{0,120}", _I)   # «cerco un hotel a Rimini, che treni ci sono da Bologna?»: e' un'altra domanda
_LA_SUA_CASA = re.compile(r"\baffitt(?:o|are)\s(?:(?:la|il|le|i|gli)\s|l['’]\s?)(?:cas[ae]|appartament[oi]|(?:mono|bi|tri|quadri)local[ei]|stanz[ae])\b|\bmett\w{0,6}\s(?:[\w'’]{1,20}\s){0,3}in\s(?:vendita|affitto)\b", _I)   # «voglio affittare la casa a Lecce», «mettere in vendita»: e' la sua, non ne cerca una
_UNA_ZONA = re.compile(r"¤\s(?:due|tre|[23])\s?(?:$|[,.;:?!])", _I)   # «Milano due»


def _non_capite(chiede: str, paese: str = "", racconta: str = "") -> list[str]:
    """Di quello che chiede, le parole che non si sanno leggere, tolti il posto, chi e' e dove sta: «casa in affitto a Lecce, chi paga la caldaia?» -> chi, paga, caldaia. «§» e' un altro paese: «hotel a Rimini o a Riccione»."""
    chiede, t, da = " ".join(_IL_TRENO.sub(lambda m: m[0] if _NOTTE.search(m[0]) or _CASA.search(m[0]) else " ", chiede).split()), "", 0
    for m in _A_DOVE.finditer(chiede):
        if m.start() >= da and (p := treni_diretti._nome_qui(chiede[m.end():], _un_paese)):
            t += chiede[da:m.start()] + ("¤" if not paese or solo_la_cosa._liscio(p) == solo_la_cosa._liscio(paese) else " " if p in racconta else "§")
            da = m.end() + len(p)
    t += chiede[da:]
    if _LA_SUA_CASA.search(t) or _UNA_ZONA.search(t) or any(_DI_SUO.search(m["com_e"] or "") for m in _PER_LUI.finditer(t)):   # «per mia madre, che ha un cane»
        return ["non e' quello"]
    t = _COSI_SI_DICE.sub(" ", _STA_LI.sub(" ", " ".join(_PER_LUI.sub(" ", t).split())))
    return [x for x in re.findall(r"[^\W_]+|§", solo_la_cosa._liscio(t)) if not re.fullmatch(r"\d+(?:mila|k|euro|mq)?", x) and x not in _SI_DICE]


def _citta(dove: str) -> str:
    """Come si scrive: «rome» -> Roma, «san vito lo capo» -> San Vito lo Capo."""
    if dove == dove.lower():
        dove = re.sub(r"(?<![\w'’])(?!(?:a|al|di|del|della|delle|dei|in|sul|sulla|nel|lo|la|le)\b|d['’])[^\W\d_]|(?<=['’])[^\W\d_]|^[^\W\d_]", lambda m: m[0].upper(), dove)
    return _IN_ITALIANO.get(dove.strip().lower(), dove.strip())


def _soldi(cifra: str) -> int:
    return int(re.sub(r"\D", "", cifra.split(",")[0]) or 0)


def _albergo(v) -> str:
    sua = cerca_bene._trattini(re.sub("['’]", "", _citta(v.dove)))
    return f"https://www.momondo.it/hotel/{_LA_CHIAMA.get(sua, sua)}"


def _alberghi(testo: str, v) -> list[str]:
    """«Hotel Britannia | voto 7,7 | da 34 €»: il nome, l'indirizzo che finisce con «Italia», il voto e il prezzo stanno ognuno sulla sua riga. A Capodanno il prezzo «a partire da» non dice niente, e non si scrive."""
    r, visti = [" ".join(x.split()) for x in testo.split("\n")], {}
    for i in range(3, len(r)):
        if (soldi := re.fullmatch(r"(\d{1,3}(?:\.\d{3})?) ?€", r[i])) and (voto := re.fullmatch(r"(\d{1,2}),(\d)", r[i - 1])) and r[i - 2].endswith("Italia") and 2 < len(r[i - 3]) <= 80:
            quanto, bello = _soldi(soldi[1]), int(voto[1]) * 10 + int(voto[2])
            if bello >= 70 and quanto >= max(10, v.minimo) and not (v.massimo and quanto > v.massimo):
                via = re.sub(rf"(?:(?:^|, ){re.escape(_citta(v.dove))}\b|, Provincia di [^,]+|, Italia).*$", "", r[i - 2], flags=_I)
                visti.setdefault(r[i - 3].lower(), (quanto, -bello, f"{r[i - 3]} | voto {voto[0]} su 10" + ("" if v.festa else f" | da {soldi[1]} € a notte") + (f" | {via}" if via else "")))
    return [riga for _q, _b, riga in sorted(visti.values())[:RIGHE]]


_QUANTI_LOCALI = {"1": 1, "2": 2, "3": 3, "4": 4, "un": 1, "due": 2, "tre": 3, "quattro": 4}


def _casa(v, domanda: str) -> str:
    affitto = bool(_AFFITTO.search(domanda))
    if affitto == bool(_VENDITA.search(domanda)):   # nessuno dei due, o tutti e due
        return ""
    trovati = {sua for parola, sua in _LOCALI if parola in domanda.lower()} | {_LOCALI[_QUANTI_LOCALI[m[1].lower()] - 1][1] for m in re.finditer(r"\b([1-4]|un|due|tre|quattro)\s+(?:local[ei]|stanze|vani|camere)\b", domanda, _I)}
    if len(trovati) > 1:   # «un trilocale o un quadrilocale»: una pagina sola non basta
        return ""
    locali = next(iter(trovati), "")
    if _STANZA.search(domanda):
        tipo = "affitto/stanze" if affitto else ""
    else:
        tipo = f"{'affitto' if affitto else 'vendita'}/residenziale" + (f"/{locali}" if locali else "")
    return cerca_bene._con(f"https://www.casa.it/{tipo}/{cerca_bene._trattini(_citta(v.dove))}/", priceMin=v.minimo, priceMax=v.massimo, sortType="price_asc" if v.meno_caro else "") if tipo else ""


def _case(testo: str, v) -> list[str]:
    """«Bilocale in Via Pola 16 | 420 € | 50 m² | 1 bagno | seminterrato»."""
    r, fuori = elenchi_letti._unite(testo.split("\n")), []
    for i in range(1, len(r)):
        if not (soldi := re.fullmatch(r"€ ([\d.]{2,11})", r[i])) or v.massimo and _soldi(soldi[1]) > v.massimo or _soldi(soldi[1]) < v.minimo:
            continue
        nome = next((k for k in (i - 1, i - 2) if k >= 0 and re.match(r"(?:mono|bi|tri|quadri)locale|appartament|stanza|posto letto|cas[ae]\b|vill(?:a|e|ett\w)\b|attico|loft|mansarda|plurilocale|porzione|rustico|palazz(?:o|ina)\b|nuova costruzione", r[k], _I)), None)
        if nome is None:
            continue
        com_e = []
        for x in r[i + 1:i + 6]:
            if not re.fullmatch(r"\d[\d.]* m²|\d{1,2}\+? local[ei]|\d{1,2}\+? bagn[oi]|\d{1,2}° piano|piano (?:terra|rialzato)|seminterrato|ultimo piano|su più livelli", x, _I):
                break
            com_e.append(x)
        if com_e:   # senza i metri ne' i locali e' una pubblicita', non un annuncio
            fuori.append(" | ".join([r[nome][:90] + (f" ({r[i - 1][:50]})" if nome == i - 2 else ""), f"{soldi[1]} €{' al mese' if '/affitto/' in v.url else ''}", *com_e]))
    return list(dict.fromkeys(fuori))[:RIGHE]


class _Voluto:
    """Quello che vuole (cerca_bene.Voluto), con l'indirizzo gia' fatto."""

    def __init__(self, v, url: str, festa: bool):
        self.dove, self.minimo, self.massimo, self.url, self.festa = v.dove, v.minimo, v.massimo, url, festa


def _titolo_alberghi(v, festa: bool) -> tuple[str, str]:
    qui = f"Le camere libere e il prezzo {'di quelle notti' if v.giorni else 'per una data precisa'} si vedono qui, con la citta'{' e le date gia messe' if v.giorni else ' gia messa'}: ".replace("gia ", "gia' ")
    pronta = cerca_bene._booking(v, "")
    come = "hotel e B&B con voto da 7 in su, i meno cari per primi" + (": in quei giorni i prezzi salgono molto, e quelli «a partire da» non valgono" if festa else ". Il prezzo e' «da», per una notte qualsiasi di questi giorni, preso da momondo: " + ("quello delle sue date puo' essere piu' alto, e se in quelle date hanno posto da qui non si vede: va detto" if v.giorni else "con una data precisa puo' cambiare, e va detto"))
    return f"Alberghi a {_citta(v.dove)}", f"{come}. {qui + pronta if pronta else ''}".strip()


def _titolo_case(v, domanda: str) -> tuple[str, str]:
    fino = f", fino a {v.massimo:,} €".replace(",", ".").replace(". fino", ", fino") if v.massimo else ""
    che = "Stanze" if _STANZA.search(domanda) else "Case"
    return f"{che} in {'affitto' if _AFFITTO.search(domanda) else 'vendita'} a {_citta(v.dove)}", f"annunci che ci sono adesso{fino}; gli altri, e le foto, sono in quella pagina"


# Dopo la domanda, o prima, una condizione detta raccontando: «trovami un hotel a Rimini, ho un cane», «siamo in quattro».
_DI_SUO = re.compile(r"\b(?:can[ei]|cagnolin\w|gatt\w|animal[ei]|bambin\w|bimb\w|figli\w*|neonat\w|passeggin\w|carrozzin\w|disabil\w*|parcheggi\w*|piscin\w|student\w*|(?:in|siamo)\s+(?:tre|quattro|cinque|sei|sette|otto|dieci|[3-9]|1\d))\b", _I)


def _chiede(domanda: str) -> tuple[str, str]:
    """(la domanda, quello che racconta): «sono a Milano per lavoro, trovami un hotel», e quel «lavoro» non e' una condizione. In due non e' una condizione nemmeno quella: le camere sono per due."""
    tutta = _IN_DUE.sub(" ", domanda)
    d = solo_la_cosa.divisa(tutta)
    return (d.domanda, d.racconto or tutta.replace(d.domanda, " ")) if d.domanda and (d.racconto or d.dove) else (tutta, "")


def _in_festa(domanda: str, giorni) -> bool:
    tra = [giorni[0] + datetime.timedelta(n) for n in range(min(15, (giorni[1] - giorni[0]).days) + 1)] if len(giorni) == 2 and giorni[0] < giorni[1] else list(giorni)
    pasqua = cerca_bene.di_festa("a pasqua")[0]
    return bool(cerca_bene.di_festa(domanda)[0]) or bool(re.search(r"(?i)ultimo (?:giorno )?dell['’]\s?anno|san silvestro|\bponte\b", domanda)) or any((g.month, g.day) in _SALGONO or any(abs((g - p).days) <= 1 for p in pasqua) for g in tra)


def _quale(domanda: str):
    """(l'indirizzo, chi legge la pagina, che cosa c'e' dentro, quello che vuole) o None."""
    if not isinstance(domanda, str) or not 6 < len(domanda) <= 300 or not (_NOTTE.search(domanda) or _CASA.search(domanda)):
        return None
    domanda = re.sub(r"(?i)\balla\s(?=spezia\b)", "a La ", re.sub(r"(?i)\ball['’]\s?(?=aquila\b)", "a L'", " ".join(domanda.split())))
    chiede, racconta = _chiede(domanda)
    notte, casa = _NOTTE.search(chiede), _CASA.search(chiede)
    if not notte and not casa or _DI_SUO.search(racconta) or treni_diretti._di_altri(chiede, racconta):
        return None
    if notte and (_AFFITTO.search(chiede) or _VENDITA.search(chiede)):
        if not notte[0].lower().startswith("alloggi"):   # «hotel in vendita a Rimini»
            return None
        notte = None   # «un alloggio in affitto a Torino» e' una casa
    v = cerca_bene.capisci(domanda)
    if v.da and not (notte and treni_diretti._UN_TRENO.search(domanda)) or notte and (v.persone > 2 or v.bambini):   # «un treno da Lecce a Rimini e un hotel»: l'albergo e' dove arriva. Il prezzo e' quello di una camera per due
        return None
    if not (paese := _il_paese(domanda, v.dove)) or _ESTERO.fullmatch(paese) and not notte or _non_capite(chiede, paese, racconta):
        return None
    quale = re.fullmatch(r"reggio (?:nell['’ ]\s?|di )?(emilia|calabria)", paese, _I)
    v = replace(v, dove=f"Reggio {quale[1].title()}" if quale else _citta(paese))
    if notte:
        festa = _in_festa(domanda, v.giorni)
        return _albergo(v), _alberghi, _titolo_alberghi(v, festa), _Voluto(v, _albergo(v), festa)
    if url := _casa(v, chiede):
        return url, _case, _titolo_case(v, chiede), _Voluto(v, url, False)
    return None


async def _una(domanda: str, consentiti: list[str] | None = None) -> dict | None:
    if not (quale := _quale(domanda)) or not _si_puo(quale[0], consentiti) or not siti_lenti.si_aspetta(quale[0]):
        return None
    url, leggi, (titolo, come), v = quale
    try:
        testo = await siti_lenti.in_tempo(url, webpage.leggi_pagina(url, 60_000), ATTESA)
        righe = await asyncio.to_thread(leggi, testo[:60_000], v)   # fuori dal giro principale: gli altri non aspettano
    except Exception as exc:  # noqa: BLE001 - pagina chiusa, lenta o cambiata: restano le altre
        print(f"[dirette] pagina non letta: {type(exc).__name__}", flush=True)
        return None
    sue, sopra = ({p for p in cerca_bene._trattini(t).split("-")} for t in (_citta(v.dove), testo[:300]))
    if len(righe) < (1 if v.massimo else 3) or not sue - {"di", "del", "della", "dei", "nell", "l", "la", "a"} <= sopra | {p[1:] for p in sopra if p.startswith("l")}:   # un'altra citta', o quasi vuota. «Asti» non e' «Bastia»
        return None
    return {"titolo": titolo, "url": url, "testo": come, "elenco": "\n    ".join(righe)}


# ---- dove si mangia (31/12/2026). Per «ristorante sushi a Bari» i motori danno quasi solo TripAdvisor, TheFork e Yelp, che da qui non si leggono: all'AI non arrivava un nome, e li inventava. Si leggono in dove_andare.py: voto, prezzo, via, telefono e orari.
# Nell'indirizzo va una di queste parole, e il paese: niente altro di quello che ha scritto.
_TAVOLE = tuple((re.compile(rf"\b(?:{come})"), che) for come, che in (
    ("sushi|sashimi|giappon", "ristorante sushi"), ("cines", "ristorante cinese"), ("indian", "ristorante indiano"), ("messican", "ristorante messicano"), (r"grec[oaih]\b", "ristorante greco"), ("thai", "ristorante thailandese"),
    ("corean", "ristorante coreano"), ("vegan", "ristorante vegano"), ("vegetar", "ristorante vegetariano"), ("kebab", "kebab"), ("hamburger|burger", "hamburgeria"), ("panin", "paninoteca"), ("pizz", "pizzeria"), ("bracer", "braceria"),
    (r"pesce|di mare\b", "ristorante di pesce"), (r"carne|alla brace|grigli\w", "ristorante di carne"), ("agriturism", "agriturismo"), ("gelat", "gelateria"), ("pasticc", "pasticceria"), ("rosticc", "rosticceria"), ("friggitor", "friggitoria"),
    ("enotec", "enoteca"), (r"pubs?\b|birrer", "pub"), ("trattori", "trattoria"), ("osteri", "osteria")))
_SENZA_GLUTINE = re.compile(r"\b(?:senza glutine|celiac\w{1,2}|gluten free)\b")
_QUEL_GIORNO_LI = re.compile(r"\b(?:cenon\w|capodann\w|natal\w{1,3}|vigilia|san silvestro|san valentino|pasqu\w{1,4}|ferragost\w|vegli\w{2,3})\b")   # il menu del cenone sta nella pagina che ne parla, non in un elenco di ristoranti


def _tavola(domanda) -> tuple[str, str] | None:
    """(il paese, che cosa cerca) per chi vuole mangiare fuori in un paese che si conosce."""
    if not isinstance(domanda, str) or not 6 < len(domanda) <= 300:
        return None
    if (tipo := elenchi_letti._tipo(domanda)) != "ristoranti":   # un paese piccolo quell'elenco non lo conosce: «una pizzeria a Surbo» (31/12/2026)
        piccolo = "" if tipo else cerca_bene.capisci(domanda).dove
        if not piccolo or len(piccolo) < 4 or not _un_paese(piccolo) or elenchi_letti._tipo(re.sub(rf"(?<!\w){re.escape(piccolo)}(?!\w)", "Lecce", domanda, flags=_I)) != "ristoranti":
            return None
    else:
        piccolo = ""
    d = " ".join(re.sub(r"['’]", " ", elenchi_letti._piatto(domanda)).split())
    paesi = {_citta(piccolo)} if piccolo else {_citta(p) for p in elenchi_letti._paesi_detti(d)}
    if len(paesi) != 1 or _QUEL_GIORNO_LI.search(d):
        return None
    dove = next(iter(paesi))
    if (intero := _il_paese(" ".join(domanda.split()), dove)) and solo_la_cosa._liscio(intero).startswith(solo_la_cosa._liscio(dove)):   # «San Vito» -> San Vito lo Capo
        dove = _citta(intero)
    dove = re.sub(r"^Spezia$", "La Spezia", re.sub(r"(?i)^reggio (?:nell['’ ]\s?|di )?(emilia|calabria)$", lambda m: f"Reggio {m[1].title()}", dove))
    if dove.lower() in elenchi_letti._INTORNO or dove.lower() in ("salento", "cilento", "versilia", "chianti", "gargano"):   # una zona intera: quell'indirizzo vuole un paese, e li' «Salento» e' un paese della Campania
        return None
    if not _un_paese(dove) or _ESTERO.fullmatch(dove.lower()) or _UN_LAGO.fullmatch(dove.lower()):
        return None
    che = next((nome for regola, nome in _TAVOLE if regola.search(d)), "ristorante") + (" senza glutine" if _SENZA_GLUTINE.search(d) else "")
    return dove, che


async def _una_tavola(domanda: str, consentiti: list[str] | None = None) -> dict | None:
    if not (quale := _tavola(domanda)) or not _si_puo(dove_andare.RISTORANTI, consentiti):
        return None
    detto = _detto()
    detto = detto if detto and len(detto) <= 300 and _tavola(detto) == quale else domanda   # le parole da cercare spesso non dicono piu' «stasera» o «spendendo poco»
    giorni = cerca_bene.capisci(tempo.giorni_in_chiaro(detto, cerca_bene.oggi_da_lui())).giorni or [cerca_bene.oggi_da_lui()]
    return await dove_andare.ristoranti(*quale, detto, giorni[0])


def _in_quale(frase: str) -> str:
    """La citta' di cui parla, se e' una sola e si conosce: nell'indirizzo un nome di persona non ci va mai."""
    if len(posti := in_che_citta._posti(frase)) == 1:   # prima di «dove»: «una mostra a Palazzo Reale a Milano»
        return _citta(next(iter(posti)))
    dove = cerca_bene.capisci(frase).dove
    if dove and (in_che_citta._posti(dove) or _un_paese(dove)) and not _ESTERO.fullmatch(dove.lower()):
        return _citta(dove)
    paesi = {_citta(p) for p in elenchi_letti._paesi_detti(" ".join(re.sub(r"['’]", " ", elenchi_letti._piatto(frase)).split()))}
    return next(iter(paesi)) if len(paesi) == 1 else ""


def _uscite(frase: str) -> str:
    """Di che cosa parla: "film" di un altro giorno, "mostre", o ""."""
    from . import film_altri_giorni   # qui: si appoggia a film_in_chat, che si appoggia a questo
    return "film" if film_altri_giorni.che_giorno(frase) else "mostre" if dove_andare.vuole_mostre(frase) else ""


async def _una_uscita(domanda: str, consentiti: list[str] | None = None) -> dict | None:
    """I film di un altro giorno, e le mostre."""
    detto = _detto()
    for frase in (detto, domanda) if detto and len(detto) <= 300 else (domanda,):   # la sua frase dice meglio il giorno, quella da cercare a volte la citta'
        che, dove = _uscite(frase), _in_quale(frase) or _in_quale(domanda)
        if not che or not dove or not _uscite(domanda) and not (_LE_USCITE.search(domanda) and _in_quale(domanda) == dove):
            continue
        if che == "film" and _si_puo("https://www.comingsoon.it", consentiti):
            from . import film_altri_giorni
            return await film_altri_giorni.trova(frase, dove, detto)
        if che == "mostre" and _si_puo(dove_andare.MOSTRE, consentiti):
            oggi = cerca_bene.oggi_da_lui()
            return await dove_andare.mostre(dove, frase, sorted(cerca_bene.capisci(tempo.giorni_in_chiaro(frase, oggi)).giorni or [oggi]))
    return None


_LE_USCITE = re.compile(r"\b(?:film|cinema|mostr[ae]|esposizion[ei])\b", _I)


# «I prezzi sono "da", la disponibilità si vede su Booking», e il link no: cinque risposte vere su dieci (31/12/2026). Quello pronto, con la citta' e le date gia' messe, l'AI l'aveva davanti.
_PRONTA = re.compile(r"- Alberghi a [^\n]{1,1500}?il prezzo (?P<che>di quelle notti|per una data precisa) si vedono qui[^\n:]{0,80}: (?P<va>https://www\.booking\.com/searchresults[^\s)]{5,400}+)[^\n]{0,2000}+\n(?P<righe>(?: {4}[^\n]*(?:\n|$)){1,14})")
_CODA = re.compile(r"\n\n(?=[^\n])(?:[^\n]{1,500}\?[^\S\n]{0,9})?(?:\n{0,2}```[^`]{1,1500}```){0,3}\s{0,9}\Z")   # la domanda in fondo, i pulsanti: il link va prima
COL_LINK = {"di quelle notti": "[Camere libere e prezzi per le tue date, su Booking]({})", "per una data precisa": "[Camere libere e prezzi su Booking, con la città già messa]({})"}


def col_link(stato: dict, risposta):
    """La risposta con gli alberghi letti qui, e sotto il link dove si vedono le camere libere. Se c'e' gia', se sono di due citta', o se parla d'altro, resta com'e'."""
    if not isinstance(risposta, str) or stato.get("vocale") or "booking.com" in risposta:
        return risposta
    pronte = {m["va"]: m for x in stato.get("messages") or () if x.get("role") == "tool" for m in _PRONTA.finditer(str(x.get("content") or ""))}
    if len(pronte) != 1:
        return risposta
    va, m = next(iter(pronte.items()))
    if sum(n.lower() in risposta.lower() for r in m["righe"].split("\n") if len(n := r.partition("|")[0].strip()) > 5) < 2:
        return risposta
    fine = m2.start() if (m2 := _CODA.search(risposta)) else len(risposta.rstrip())
    return f"{risposta[:fine].rstrip()}\n\n{COL_LINK[m['che']].format(va)}{risposta[fine:]}"


def _si_puo(url: str, consentiti: list[str] | None) -> bool:
    casa = re.sub(r"^https://(?:www\.)?|/.*$", "", url)
    return ACCESE and (not consentiti or any(casa == s or casa.endswith("." + s) for s in (re.sub(r"^(?:https?://)?(?:www\.)?|/.*$", "", str(x).strip().lower()) for x in consentiti)))


# Quello che ha scritto l'utente, tutto intero (lo mette ai_router): le parole da cercare spesso dicono meno, e «sabato vado a Bologna da Ines, che treni ci sono da Bari?» cercava «sabato Bologna che treni ci sono da Bari». Si legge qui
# e basta: fuori va solo l'indirizzo, con la citta' o le stazioni, i locali e il prezzo.
DETTO: contextvars.ContextVar[str] = contextvars.ContextVar("detto_dall_utente", default="")


def _detto() -> str:
    """La sua frase, coi giorni in chiaro: con «un hotel a Rimini dopo domani» gli alberghi non si aprivano (31/12/2026)."""
    return tempo.giorni_in_chiaro(DETTO.get(), cerca_bene.oggi_da_lui())


def _per_i_treni(domanda: str) -> str:
    """La sua frase; o, se col racconto non si capisce, quella senza: «domani vado a Bari da mia madre che è malata, che treni ci sono da Lecce?» non apriva l'orario (31/12/2026)."""
    detto = _detto()
    if not detto or len(detto) > 300 or treni_diretti._voluto(domanda, detto):
        return detto
    d = solo_la_cosa.divisa(detto)
    return detto if not d.racconto or not d.domanda or treni_diretti._di_altri(d.domanda, d.racconto) else solo_il_viaggio.da_cercare(detto) or detto


def _di_che(domanda: str) -> set[tuple]:
    """Che cosa vuole e dove: per sapere se due frasi vogliono la stessa cosa."""
    t, q = treni_diretti._voluto(domanda, domanda), _quale(domanda)
    return ({("treno", *map(solo_la_cosa._liscio, t[:2]))} if t else set()) | ({("albergo" if q[1] is _alberghi else "casa", solo_la_cosa._liscio(q[3].dove))} if q else set())


def _la_frase(domanda: str) -> str:
    """La frase da capire: quella intera dell'utente, se la ricerca parla della stessa cosa nello stesso posto. "" = lui ha messo una condizione che nella ricerca non c'e' piu' («un hotel per cani a Rimini», e l'AI cerca «hotel Rimini»)."""
    detto = _detto()
    if not detto or detto == domanda or len(detto) > 300:
        return domanda
    sua, questa, nuda = _di_che(detto), _di_che(domanda), solo_la_cosa._liscio(domanda)
    if questa & sua or not questa and any(regola.search(domanda) and all(p in nuda for p in s[1:]) for s in sua for che, regola in (("treno", treni_diretti._UN_TRENO), ("albergo", _NOTTE), ("casa", _CASA)) if che == s[0]):
        return detto
    if any(q[0] != "treno" for q in questa) and (_NOTTE.search(detto) or _CASA.search(detto)):
        chiede, racconta = _chiede(detto)
        if (q := _quale(domanda)) and q[3].dove:   # «hotel Rimini 2 gennaio»: senza «a» davanti il paese restava fra le parole non capite, e la pagina non si apriva piu' (31/12/2026)
            chiede = re.sub(rf"(?<![\w'’]){re.escape(q[3].dove)}(?![\w'’])", " ", chiede, count=1, flags=_I)
        if _DI_SUO.search(racconta) or treni_diretti._di_altri(chiede, racconta) or _non_capite(chiede):
            return ""
    return domanda


def serve(domanda: str) -> bool:
    """Per quello che vuole c'e' una pagina da aprire."""
    return bool(_quale(domanda) or treni_diretti._voluto(domanda, domanda))


async def trova(domanda: str, consentiti: list[str] | None = None) -> list[dict]:
    """[{"titolo", "url", "testo", "elenco"}], da mettere davanti alle pagine trovate dal motore di ricerca. [] = non serve, o la pagina non si e' letta."""
    try:
        chiesta, domanda = domanda, _la_frase(domanda)
        trovate = await asyncio.gather(_una(domanda, consentiti), _una_tavola(chiesta, consentiti), _una_uscita(chiesta, consentiti), *([treni_diretti.trova(domanda, _per_i_treni(domanda))] if _si_puo(treni_diretti.DOVE, consentiti) else []), return_exceptions=True)   # se una cade l'altra resta
    except Exception as exc:  # noqa: BLE001 - quello che si aggiunge non deve mai togliere la risposta
        print(f"[dirette] {type(exc).__name__}", flush=True)
        return []
    return [t for t in trovate if isinstance(t, dict) and t]
