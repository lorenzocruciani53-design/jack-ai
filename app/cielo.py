"""Che tempo fara': le previsioni vere chieste prima dell'AI (24/12/2026).

«Domenica voglio fare la grigliata, si puo'?»: senza guardare, un'AI ha risposto «si', non e' prevista pioggia», e davano temporale. Quando la domanda parla del tempo, o di
una cosa da fare all'aperto in uno dei prossimi giorni, e il posto e' detto, il programma chiede le previsioni (strumenti.meteo) mentre si prepara il resto e le mette accanto
alla domanda, col giorno giusto gia' in cima. Al servizio meteo va solo il nome del posto. Se il posto non si sa, l'AI lo chiede: non lo indovina."""
from __future__ import annotations

import asyncio
import re
from datetime import date, datetime, timedelta
from typing import NamedTuple

from . import campi, conoscenti, manuale, strumenti, tempo

ASPETTA = 6.0   # secondi: il servizio risponde in mezzo secondo, ma se tace la risposta non lo aspetta
QUANTI = 7      # i giorni che si possono sapere, oggi compreso


class Cielo(NamedTuple):
    luogo: str            # "" se non si sa dove
    giorno: date | None   # il giorno di cui chiede, None se piu' d'uno («nei prossimi giorni»)
    ultimo: date          # fin dove servono le previsioni
    fuori: bool           # vuole fare qualcosa all'aperto


_DEL_TEMPO = re.compile(
    r"\bmeteo\b|\bche tempo (?:fa|fara|c'e|ci sara|mett(?:e|ono)|danno|hanno messo|e previsto|farebbe|trovo|troviamo)\b|\bprevisioni (?:del tempo|meteo|per (?:oggi|domani|il weekend|\w+di\b|sabato|domenica))|"
    r"\b(?:piove(?:ra)?|pioverebbe|piovera'|nevica|nevichera|grandina|grandinera|diluvia)\b|\b(?:c'e|ci sara|fa|fara|danno|mette|mettono|arriva|e previst[ao]|dan) (?:\w+ )?(?:pioggia|neve|sole|temporal[ei]|nebbia|brutto tempo|bel tempo|maltempo|grandine)\b|"
    r"\b(?:rischio|pericolo|probabilita) (?:di )?(?:pioggia|neve|temporal[ei]|grandine)\b|\b(?:fa|fara) (?:molto |tanto |piu |cosi )?(?:caldo|freddo|fresco|bello|brutto)\b|\bquant[ie] gradi (?:ci sono|fa|fara|ci saranno|c'e)\b|"
    r"\b(?:serve|prendo|porto|prendere|portare|metto) (?:\w+ )?(?:ombrello|l'ombrello|impermeabile|l'impermeabile)\b|\bl'ombrello\b")
_ALL_APERTO = re.compile(
    r"\b(?:grigliat\w+|barbecue|bbq|pic ?-?nic|scampagnat\w+|merenda al parco|all'apert\w+|in spiaggia|al mare|in piscina scoperta|al parco|al lago|in montagna|a sciare|sulla neve|trekking|escursion\w+|"
    r"camminata|passeggiata|a passeggio|giro in (?:bici\w*|moto|barca|vespa)|in bici(?:cletta)?|in moto|in barca|a pesca(?:re)?|a funghi|in campeggio|in tenda|a correre|"
    r"(?:stend\w+|lav\w+|asciug\w+) (?:\w+ ){0,3}?(?:bucato|panni|lenzuola|macchina|auto|moto|vetri|tappet\w+)|stendere|(?:tagli\w+|falci\w+) l'erba|falciare|(?:dipinger\w+|tinteggiar\w+|vernici\w+) (?:\w+ ){0,3}?(?:fuori|estern\w+|ringhier\w+|cancell\w+|persian\w+|facciat\w+|balcon\w+)|"
    r"festa in (?:giardino|terrazz\w+|cortile)|gita|mercatin[oi]|fuochi d'artificio)\b")
_IN_CASA = re.compile(r"\b(?:caldo|freddo|fresco|gradi) (?:qui )?in (?:casa|camera|ufficio|cucina|bagno|macchina|auto|classe|garage|cantina|mansarda|negozio|salotto)\b")
_CHIEDE = re.compile(r"\?|\b(?:si puo|posso|possiamo|conviene|che (?:dici|dite|ne dici|ne pensi)|secondo te|com'e|come sara|va bene|rischio|meglio|dimmi|sai|volevo sapere|vorrei sapere|consigli\w*)\b")
_DAL_VIVO = re.compile(r"\b(?:adesso|ora|oggi|stamattina|stamani|stasera|stanotte|stavolta|pomeriggio)\b")
_PIU_GIORNI = re.compile(r"\b(?:prossimi giorni|questi giorni|in settimana|questa settimana|tutta la settimana|settimana prossima|prossima settimana|nei giorni)\b")
_FINE_SETTIMANA = re.compile(r"\b(?:week ?-?end|fine settimana|finesettimana)\b")
_IL_NUMERO = re.compile(r"\b(?:il|per il|al) (?P<n>[12]?\d|3[01])\b(?! (?:euro|km|metri|persone|%|per cento|gradi|anni|ore|minuti))(?![:.,]\d)")
# «Perché piove?», «che tempo faceva nel 1985», «montare a neve», «pioggia acida»: non si guarda fuori.
_NON_E_FUORI = re.compile(r"\b(?:perche (?:piove|nevica|grandina|fa|c'e)|faceva|pioveva|nevicava|ha (?:fatto|piovuto|nevicato)|a neve|pioggia acida|come si (?:forma|dice)|significa|vuol dire|tradu\w+|in inglese|proverbio|poesia|"
                          r"analisi|che tempo (?:verbale|e il verbo)|scrivi\w*|racconta\w*|storia|favola|serra|frase|soggetto|verbo|impersonale|sinonim\w+|modo di dire|grammatica\w*|avverbi\w*|complement\w+)\b")

_PREP = r"(?:a|ad|in|per|su|sul|sulla|sullo|verso|di|da|fino a|vicino a|dalle parti di|zona|provincia di)"
_CON_LA_MAIUSCOLA = re.compile(r"(?<![\w'’])(?i:" + _PREP + r") (?P<p>[A-ZÀ-Þ][\wà-ÿ'’-]*(?: (?:(?:di|del|della|dei|delle|sul|sulla|in|al|d['’]) ?)?[A-ZÀ-Þ][\wà-ÿ'’-]*){0,3})")
_SENZA_MAIUSCOLA = re.compile(r"\b(?:a|ad|in) (?P<p>[a-z'-]{3,}(?: (?:di|del|della|al|sul) [a-z'-]{3,})?)\b")
_NON_UN_POSTO = frozenset("""natale capodanno pasqua pasquetta ferragosto epifania befana carnevale halloween ognissanti immacolata vigilia lunedi martedi mercoledi giovedi venerdi sabato domenica
gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre jack whatsapp google instagram facebook amazon internet casa lavoro scuola ufficio""".split())
# I posti scritti in minuscolo: i capoluoghi e quelli dove si va di piu'. Gli altri si riconoscono se non sono una parola comune.
_POSTI = frozenset("""roma milano torino napoli palermo genova bologna firenze bari catania venezia verona messina padova trieste taranto brescia parma modena reggio perugia ravenna livorno cagliari foggia rimini
salerno ferrara sassari latina monza siracusa pescara bergamo forli cesena trento vicenza terni bolzano novara piacenza ancona andria arezzo udine pesaro lecce alessandria barletta pistoia pisa catanzaro lucca
brindisi treviso como varese caserta asti ragusa cremona cosenza pavia trapani massa carrara viterbo potenza crotone matera agrigento benevento campobasso isernia aosta savona imperia spezia cuneo biella vercelli
verbania lecco lodi mantova sondrio belluno rovigo gorizia pordenone siena grosseto prato macerata fermo ascoli rieti frosinone teramo chieti avellino enna caltanissetta nuoro oristano olbia sicilia sardegna
liguria toscana umbria calabria puglia abruzzo molise basilicata campania lazio marche veneto piemonte lombardia salento cilento versilia riccione jesolo cesenatico viareggio sorrento positano amalfi capri ischia
taormina cefalu gallipoli otranto vieste livigno cortina bormio madesimo courmayeur cervinia sestriere londra parigi madrid barcellona lisbona berlino vienna praga amsterdam bruxelles dublino atene budapest
varsavia cracovia istanbul marsiglia nizza valencia siviglia monaco zurigo ginevra lugano oslo stoccolma copenaghen helsinki reykjavik tenerife ibiza maiorca creta corfu santorini mykonos malta tokyo dubai miami""".split())

_FESTA = re.compile(r"(?:santo stefano|san silvestro|san valentino|san giovanni|san martino|santa lucia|san giuseppe|san lorenzo)$")


def _una_persona(nome: str) -> bool:
    prima = campi._piatto(nome).split()[0]
    return prima in conoscenti.NOMI and prima not in _POSTI


def dove(domanda: str) -> str:
    """Il posto che ha detto, com'e' scritto. "" se non c'e'. Una persona («da Marco») non e' un posto, e il suo nome non esce."""
    for m in _CON_LA_MAIUSCOLA.finditer(domanda):
        parole = campi._piatto(m["p"]).split()
        if parole and parole[0] not in _NON_UN_POSTO and not _FESTA.match(" ".join(parole)) and not _una_persona(m["p"]):
            return m["p"].strip(" '’-")
    t = campi._piatto(domanda)
    for m in _SENZA_MAIUSCOLA.finditer(t):
        parola = m["p"].split()[0]
        if parola in _POSTI:
            return m["p"] if len(m["p"].split()) > 1 and m["p"].split()[-1] not in manuale.vocabolario() else parola
    if _DEL_TEMPO.search(t):   # «che tempo fa a vallerosa?»: dopo aver chiesto del tempo, una parola che non e' di tutti i giorni e' un posto
        for m in _SENZA_MAIUSCOLA.finditer(t):
            parola = m["p"].split()[0]
            if len(parola) > 3 and parola not in _NON_UN_POSTO and parola not in manuale.vocabolario() and not _una_persona(parola) and parola not in conoscenti.COGNOMI:
                return parola
    return ""


def _giorni(t: str, domanda: str, oggi: date) -> tuple[date | None, date] | None:
    """(il giorno di cui chiede, l'ultimo che serve). None se non dice quando."""
    dette = [g for _, _, g, _ in tempo._date(domanda, oggi) if g >= oggi]
    if _FINE_SETTIMANA.search(t):
        domenica = oggi + timedelta(days=(6 - oggi.weekday()) % 7)
        return None, domenica
    if _PIU_GIORNI.search(t):
        return None, oggi + timedelta(days=QUANTI - 1)
    if dette:
        return (dette[0], dette[0]) if len(set(dette)) == 1 else (None, max(dette))
    if m := _IL_NUMERO.search(t):
        n = int(m["n"])
        for i in range(0, 32):
            if (oggi + timedelta(days=i)).day == n:
                return (oggi + timedelta(days=i),) * 2
    return (oggi, oggi) if _DAL_VIVO.search(t) else None


def cosa_guardare(domanda, adesso: datetime) -> Cielo | None:
    """Le previsioni da chiedere, o None se la domanda non parla del tempo che fara'."""
    if not isinstance(domanda, str) or not 8 <= len(domanda) <= 400:
        return None
    t = campi._piatto(domanda)
    del_tempo = bool(_DEL_TEMPO.search(t))
    fuori = bool(_ALL_APERTO.search(t))
    if not (del_tempo or fuori) or _NON_E_FUORI.search(t) or _IN_CASA.search(t):
        return None
    quando = _giorni(t, domanda, adesso.date())
    if not del_tempo and not (quando and _CHIEDE.search(t)):   # «mi piace andare al mare a Rimini»: non chiede niente
        return None
    luogo = dove(domanda)
    if not del_tempo and not luogo:   # «domani al mare che mi porto?»: senza posto non serve chiederglielo per forza
        return None
    giorno, ultimo = quando or (adesso.date(), adesso.date() + timedelta(days=2))
    return Cielo(luogo, giorno, ultimo, fuori)


def quanti_giorni(c: Cielo, oggi: date) -> int:
    return max(3, min(QUANTI, (c.ultimo - oggi).days + 1))


async def guarda(c: Cielo, oggi: date) -> str:
    """La nota pronta: chiede le previsioni, se si sa dove e se il giorno non e' troppo lontano."""
    trovato = ""
    if c.luogo and not _troppo_lontano(c, oggi):
        try:
            trovato = await asyncio.wait_for(strumenti.meteo(c.luogo, quanti_giorni(c, oggi)), ASPETTA)
        except Exception:  # noqa: BLE001 — se il servizio non risponde Jack lo dice, e non indovina
            trovato = ""
    return nota(c, trovato, oggi)


def guardato(detto: str) -> bool:
    """Vero se nella nota ci sono le previsioni vere."""
    return "[Previsioni vere" in detto


def _troppo_lontano(c: Cielo, oggi: date) -> bool:
    return bool(c.giorno) and c.giorno > oggi + timedelta(days=QUANTI - 1)


_RIGA = re.compile(r"(?m)^- \w+ (?P<g>\d{1,2}) (?P<m>\w+): (?P<cosa>.*)$")
_PIOGGIA = re.compile(r"pioggia (\d+)%")
_BRUTTO = re.compile(r"temporale|pioggia forte|pioggia gelata|rovesci|neve|grandine")


def nota(c: Cielo, trovato: str, oggi: date) -> str:
    """Da mettere accanto alla domanda. trovato: quello che ha detto strumenti.meteo, "" se non ha risposto."""
    if not c.luogo:
        return ("\n\n[Nota dell'app, da seguire senza citarla: chiede del tempo e non dice dove. Se sai in che città è, usa lo strumento meteo; se no chiedigliela in una frase. "
                "Non dire che tempo farà senza averlo guardato.]")
    if _troppo_lontano(c, oggi):
        return (f"\n\n[Nota dell'app, da seguire senza citarla: le previsioni arrivano a una settimana e {tempo.giorno_scritto(c.giorno)} è più in là: digli che è presto per saperlo e quando guardare, "
                "e se serve di' com'è di solito in quel periodo, dicendo che è solo una media.]")
    if "Meteo per" not in (trovato or ""):
        perche = f"il servizio meteo non trova «{c.luogo}»" if "Non trovo" in (trovato or "") else "adesso il servizio meteo non risponde"
        return f"\n\n[Nota dell'app, da seguire senza citarla: {perche}. Dillo in una frase, senza dire che tempo farà: non lo sai. Poi rispondi al resto di quello che chiede.]"
    righe = {m["g"]: m[0][2:] for m in _RIGA.finditer(trovato)}
    sua = righe.get(str(c.giorno.day)) if c.giorno else ""
    fuori = [f"\n\n[Previsioni vere, chieste adesso al servizio meteo.\n{trovato}"]
    if sua:
        fuori.append(f"Il giorno di cui chiede: {sua}.")
        pioggia = int(m[1]) if (m := _PIOGGIA.search(sua)) else 0
        if c.fuori and (pioggia >= 50 or _BRUTTO.search(sua)):
            meglio = [r for g, r in righe.items() if g != str(c.giorno.day) and not _BRUTTO.search(r) and (not (p := _PIOGGIA.search(r)) or int(p[1]) < 35)][:2]
            fuori.append("Per una cosa all'aperto quel giorno NON va bene: diglielo subito, con la percentuale" + (f", e proponi un giorno migliore ({'; '.join(meglio)})." if meglio else "."))
        elif c.fuori:
            fuori.append("Per una cosa all'aperto il tempo quel giorno va bene: diglielo, con la percentuale di pioggia." if pioggia < 35 else
                         "Per una cosa all'aperto è incerto: diglielo, con la percentuale, e consiglia di riguardare il giorno prima.")
    fuori.append("Rispondi con questi numeri, senza inventarne altri, e di' di che giorno parli.]")
    return "\n".join(fuori)
