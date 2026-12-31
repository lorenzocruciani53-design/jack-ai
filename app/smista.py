"""Prima di rispondere, conviene guardare sul web? O il manuale lo sa gia'? (23/12/2026)

Le regole scritte a mano (da_cercare.py, regole.py) prendono le domande piu' comuni, ma le persone chiedono in mille modi: «mi trasferisco in Belgio, a chi
lo devo dire?» non ha nessuna delle parole giuste. Nell'esame grande (scripts/qualita) le risposte con le pagine davanti erano giuste 9 volte su 11, quelle
a memoria 130 su 179. Qui lo decide un'AI svelta, mentre l'app prepara il resto; se non fa in tempo si va avanti come prima. Le si fanno vedere anche i
titoli delle voci del manuale (manuale.py) che forse c'entrano: «ho trovato delle palline nere dietro la cucina» sono i topi.

Al motore di ricerca vanno parole scelte dall'AI sull'argomento, mai la frase di chi scrive: e quello che somiglia a un nome, a una ditta, a un codice o a un
indirizzo si toglie qui, senza fidarsi di lei, guardando tutto quello che lei ha letto (pulisci). Chi usa un'altra AI per scegliere le parole passa di li'."""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime

from . import campi, cielo, conoscenti, da_cercare, manuale, regole, solo_il_viaggio, solo_la_cosa, tempo

LUNGA = 600          # una domanda vera e' corta: piu' lunga di cosi' e' quasi sempre un testo da lavorare
TEMPO = 2.5          # secondi, poi si risponde senza
TEMPO_CON_REGOLA = 1.5   # se cosa cercare si sa gia' (regole.py) si aspetta meno
TEMPO_CON_LE_SCHEDE = 3.5   # e se c'e' una voce del manuale da scegliere un po' di piu': vale piu' delle pagine. Risponde entro un secondo e mezzo 6 volte su 10, entro 3 e mezzo 95 su 100
PAROLE = 10
ACCESO = True        # le prove che contano le chiamate all'AI lo spengono

_SENZA_WEB = (campi.CHIACCHIERA, campi.TESTO, campi.TRADUZIONE, campi.RIASSUNTO, campi.CODICE)   # se l'app e' sicura che e' uno di questi, le pagine non servono

_ISTRUZIONI = """Una persona in Italia scrive a un assistente. Prima di risponderle, conviene controllare sul web? Rispondi con una riga sola, senza spiegare:
CERCA: <da 4 a 9 parole per un motore di ricerca>
   se la risposta giusta dipende da una regola, una legge, un ufficio, una scadenza, un importo, un prezzo, i passi per fare una cosa su un telefono, un
   programma o un sito, una dose, un rischio per la salute o la sicurezza, una compatibilita', un periodo o un posto, un fatto preciso che a memoria si sbaglia
NO
   se e' un saluto, uno sfogo, come comportarsi con qualcuno (una storia d'amore, un amico, un figlio che non parla), un testo da scrivere, correggere,
   riassumere o tradurre, un conto con i numeri gia' dati, un esercizio, un indovinello, un parere, un'idea, codice da scrivere, una spiegazione che si trova in ogni libro di scuola, o una cosa che sa solo chi scrive
Nelle parole da cercare solo l'argomento, in minuscolo (con la maiuscola solo marche, posti e sigle): mai nomi di persone o di ditte, indirizzi, numeri di
telefono, fatti privati. Per leggi, tasse, uffici e lavoro aggiungi «Italia {anno}»; per telefoni e programmi il nome del modello o del programma, se c'e'."""
# Con delle schede la domanda e' un'altra, e l'ordine conta: chiedendo prima se serve il web e poi se una scheda va bene ne sceglieva 44 giuste su 64, cosi' 29 su
# 31 (24/12/2026). «Niente» per primo, se no a chi racconta una giornata storta arrivava la scheda delle macchie di caffe'.
_CON_LE_SCHEDE = """Una persona in Italia scrive a un assistente. Che cosa serve per risponderle bene? Rispondi con una riga sola, senza spiegare: la prima di queste tre che va bene.
NO
   se non c'e' niente da sapere o da controllare: un saluto, una battuta, uno sfogo o un racconto che non chiede aiuto, come comportarsi con qualcuno
   (una storia d'amore, un amico, un figlio che non parla) se nessuna scheda ne parla, un testo da scrivere, correggere, riassumere
   o tradurre, un conto con i numeri gia' dati, un esercizio, un indovinello, un parere, un'idea, codice da scrivere, una spiegazione che si trova in ogni libro di
   scuola, o una cosa che sa solo chi scrive
SCHEDA: <numero, o due numeri se servono tutte e due>
   se una di queste schede, gia' pronte e controllate, risponde a quello che gli serve, anche se lui usa altre parole o racconta il suo caso. Se parla d'altro, anche
   con le stesse parole, no
{schede}
CERCA: <da 4 a 9 parole per un motore di ricerca>
   se nessuna scheda va bene e la risposta giusta dipende da una regola, una legge, un ufficio, una scadenza, un importo, un prezzo, i passi per fare una cosa su un
   telefono, un programma o un sito, una dose, un rischio per la salute o la sicurezza, una compatibilita', un periodo o un posto, un fatto preciso che a memoria si
   sbaglia
Nelle parole da cercare solo l'argomento, in minuscolo (con la maiuscola solo marche, posti e sigle): mai nomi di persone o di ditte, indirizzi, numeri di
telefono, fatti privati. Per leggi, tasse, uffici e lavoro aggiungi «Italia {anno}»; per telefoni e programmi il nome del modello o del programma, se c'e'."""


_CONTO = re.compile(r"\d\s*(?:[-+*/:x×÷^]|per|diviso|piu|meno)\s*\d")
_PAROLE_DI_UN_CONTO = re.compile(r"\b(?:quanto|quant|fa|fanno|calcola\w*|risultato|con|usa|usando|dimmi|dire|sai|per|diviso|piu|meno|della?|una?)\b")


def _solo_un_conto(testo: str) -> bool:
    """«Quanto fa 12 x 7? usa la calcolatrice»: sul web non c'e' niente da guardare."""
    return bool(_CONTO.search(testo)) and not re.search(r"[a-z]{3}", _PAROLE_DI_UN_CONTO.sub(" ", testo))


def _senza_accenti(testo: str) -> str:
    if testo.isascii():   # quasi sempre: tre volte piu' svelto
        return testo.lower()
    return "".join(c for c in unicodedata.normalize("NFD", testo.lower().replace("’", "'")) if unicodedata.category(c) != "Mn")


def da_chiedere(chiesto, history=()) -> bool:
    """Vale la pena di chiederlo? Solo per una domanda corta, che non sia un saluto, un testo incollato ne' una cosa fra lui e chi conosce."""
    if not ACCESO or not isinstance(chiesto, str) or not 12 <= len(chiesto) <= LUNGA or len(chiesto.split()) < 3 or campi.e_un_saluto(chiesto):
        return False
    prima = [m["content"] for m in list(history or ()) if m.get("role") == "user" and isinstance(m.get("content"), str)][-6:]
    campo, sicuro = campi.campo(chiesto, prima)
    if campo in _SENZA_WEB and sicuro >= 2:
        return False
    if len(chiesto.strip().partition("\n")[2].strip()) > 120 or "```" in chiesto or "http" in chiesto:
        return False
    piano = _senza_accenti(chiesto)
    return not _solo_un_conto(piano) and not da_cercare.privata(chiesto, history) and not conoscenti.chiede_di_loro(piano)


def _il_filo(history) -> list[tuple[str, str]]:
    return [(m["role"], " ".join(m["content"].split())[:300]) for m in list(history or ())[-4:] if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)]


def ha_letto(chiesto: str, history) -> str:
    """Tutto quello che l'AI svelta legge di lui: serve a pulisci, perche' un nome detto due messaggi fa puo' tornare nelle parole da cercare."""
    return "\n".join([chiesto, *(testo for _, testo in _il_filo(history))])


def col_filo(chiesto: str, history) -> str:
    """La domanda con quello che si diceva prima: «e per mio figlio?» da sola non dice niente."""
    filo = "".join(f"{'PERSONA' if chi == 'user' else 'ASSISTENTE'}: {testo}\n" for chi, testo in _il_filo(history))
    return (f"PRIMA SI DICEVANO:\n{filo}\nADESSO " if filo else "") + f"LA PERSONA SCRIVE:\n{chiesto.strip()}"


def richiesta(chiesto: str, history, adesso: datetime, schede: list[str] | None = None) -> list[dict]:
    """schede: i titoli delle voci del manuale in forse."""
    elenco = "\n".join(f"{n}. {s}" for n, s in enumerate(schede or (), 1))
    return [{"role": "system", "content": (_CON_LE_SCHEDE if elenco else _ISTRUZIONI).format(anno=adesso.year, schede=elenco)},
            {"role": "user", "content": col_filo(chiesto, history)}]


def schede_scelte(detto: str, quante: int) -> list[int]:
    """«SCHEDA: 2» -> [1]. Al massimo due; i numeri che non esistono non contano."""
    m = re.match(r"^\W*SCHED[AE]\b\W*(\d[\d ,e]*)", (detto or "").strip())
    return list(dict.fromkeys(int(n) - 1 for n in re.findall(r"\d+", m[1]) if 1 <= int(n) <= quante))[:2] if m else []


# Posta, codici, numeri lunghi, date intere, targhe. Le vie le toglie solo_la_cosa.senza_vie: solo quella di casa sua, e «parcheggio in piazza Duomo», «la strada statale 16» si cercano (30/12/2026).
_CODICI = re.compile(r"\S*@\S*|\b(?=\w*\d)(?=\w*[A-Za-z])\w{9,}\b|\b\d{5,}\b|\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b|" + solo_la_cosa._TARGA)
# Le parole con la maiuscola che servono a cercare: posti, uffici, sigle, marche, programmi. Le altre che ha scritto l'utente possono essere persone o ditte.
_SI_PUO = frozenset("""
italia italiano italiana roma milano torino napoli palermo genova bologna firenze bari catania venezia verona messina padova trieste taranto brescia parma modena reggio calabria
emilia perugia ravenna livorno cagliari foggia rimini salerno ferrara sassari latina monza siracusa pescara bergamo forli cesena trento vicenza terni bolzano novara piacenza ancona
andria arezzo udine pesaro lecce alessandria barletta pistoia pisa catanzaro lucca brindisi treviso como varese caserta asti ragusa cremona cosenza pavia trapani massa carrara viterbo
potenza crotone matera agrigento benevento campobasso isernia aosta savona imperia spezia cuneo biella vercelli verbania lecco lodi mantova sondrio belluno rovigo gorizia pordenone
siena grosseto prato macerata fermo ascoli piceno rieti frosinone teramo chieti avellino vibo valentia enna caltanissetta nuoro oristano olbia lombardia piemonte veneto liguria
toscana umbria marche lazio abruzzo molise campania puglia basilicata sicilia sardegna friuli venezia giulia trentino alto adige valle
europa europeo europea ue svizzera turchia egitto londra inghilterra america usa parigi barcellona madrid berlino vienna praga budapest lisbona atene amsterdam bruxelles new york dublino
monaco francoforte marsiglia nizza valencia siviglia porto istanbul tokyo bangkok miami california canarie tenerife ibiza maiorca creta corfu santorini mykonos zara spalato dubrovnik
inps inail asl usl ats ausl caf aci pra isee dsu spid cie cns pec aire anpr cup nre fse ssn durc visura catasto ade agcom arera ivass consob covip mef miur mim invalsi inapp cnel cigs
divorzista matrimonialista familiarista penalista civilista tributarista giuslavorista amministrativista
stato comune regione provincia ministero agenzia entrate poste polizia carabinieri prefettura questura tribunale motorizzazione dogana ambasciata consolato farnesina guardia finanza
imu tari tasi irpef irap iva tfr tfm naspi dis coll rol ccnl rsu cud cu unico anf auu adi sfl ape ires ztl gpl rc abs esp adas usb hdmi ssd hdd ram cpu gpu vpn dns ip ssh pdf jpg png csv xml html css sql
json led lcd oled wifi bluetooth nfc sim esim sms mms gps qr pin puk imei otp atm pos iban bic swift sepa btp bot cct etf taeg tan tasso isin haccp scia cila ape epc pvc abs hiv hpv psa tsh ves pcr
tac rmn ecg dsa adhd bes pei pdp dop igp bio fans tso nhs esta eta etias ehic team ape iso din cee ce uni ice bmi imc
down asperger alzheimer parkinson crohn covid tourette basedow hashimoto erasmus
gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre lunedi martedi mercoledi giovedi venerdi sabato domenica natale pasqua pasquetta capodanno
ferragosto epifania befana carnevale halloween immacolata santo stefano quaresima avvento
january february march april june july august september october november december monday tuesday wednesday thursday friday saturday sunday easter christmas
salento cilento versilia gargano maremma chianti langhe monferrato dolomiti brianza garda trasimeno bolsena etna vesuvio stromboli gennargentu ogliastra gallura barbagia amalfitana sorrentina cadore valtellina valsugana valpolicella irpinia sannio ciociaria garfagnana lunigiana mugello casentino pollino sila aspromonte
madonie nebrodi egadi eolie pelagie pontine tremiti elba procida ponza pantelleria lampedusa favignana romagna adriatico tirreno ionio alpi appennini marmolada cervino santiago francigena camargue provenza andalusia baviera algarve cornovaglia
""".split()) | (_PRODOTTI := frozenset("""
iphone ipad ipod macbook imac airpods apple watch android samsung galaxy xiaomi redmi poco huawei honor motorola oppo realme oneplus nothing pixel google nokia sony xperia lg asus acer lenovo
dell hp msi toshiba microsoft surface windows mac macos ios linux ubuntu debian raspberry chromebook playstation xbox nintendo switch steam epson canon brother logitech kindle kobo garmin fitbit
excel word powerpoint outlook onenote onedrive access teams office gmail drive docs sheets fogli documenti foto maps meet calendar chrome safari firefox edge opera brave icloud dropbox notion
zoom skype canva photoshop gimp capcut vlc libreoffice openoffice acrobat adobe wordpress shopify wix python javascript typescript java kotlin php docker git github gitlab node npm react django
flask postgres postgresql mysql sqlite mongodb whatsapp telegram signal instagram facebook messenger tiktok youtube snapchat discord twitch linkedin pinterest reddit twitter threads alexa siri
netflix disney prime video spotify audible dazn sky raiplay rai mediaset now tv amazon ebay vinted subito wallapop zalando shein temu aliexpress mediaworld unieuro euronics ikea decathlon
leroy merlin esselunga coop conad lidl eurospin aldi carrefour paypal postepay bancoposta satispay klarna scalapay revolut hype bancomat visa mastercard nexi unicredit intesa sanpaolo fineco
tim vodafone windtre wind iliad fastweb tiscali postemobile ho kena eolo enel eni plenitude edison sorgenia iren hera acea octopus trenitalia trenord italo frecciarossa intercity flixbus itabus
ryanair easyjet wizz air ita airways volotea vueling lufthansa blablacar uber telepass unipolmove autostrade airbnb booking tripadvisor interrail
bosch whirlpool indesit ariston candy hoover electrolux rex siemens miele beko haier smeg dyson bimby folletto delonghi nespresso daikin mitsubishi vaillant immergas baxi beretta
fiat panda punto alfa romeo lancia jeep ford fiesta focus toyota yaris volkswagen golf polo audi bmw mercedes opel corsa peugeot renault clio citroen dacia sandero duster hyundai kia nissan mazda
honda suzuki skoda seat cupra volvo mini smart tesla byd piaggio vespa yamaha ducati kawasaki
tachipirina paracetamolo moment oki aspirina brufen ibuprofene voltaren diclofenac augmentin amoxicillina zitromax azitromicina gaviscon imodium enterogermina plasil buscopan spasmex toradol
novalgina efferalgan nurofen aulin xanax lexotan tavor eutirox cortisone bentelan ventolin vivin fluimucil bisolvon zerinol
""".split())) | frozenset(regole.PAESI.split())
# «Mia moglie vuole una borsa di Gucci», «uno zaino di Spiderman per mio figlio»: senza la marca non si trova niente (30/12/2026). Passano se non le ha dette come il nome di qualcuno («il mio capo Alessi»).
_MARCHE = frozenset("""
nike adidas puma reebok converse vans fila asics mizuno salomon timberland ugg crocs birkenstock geox skechers superga diadora lotto kappa ellesse lacoste levis wrangler guess gucci prada versace armani dior chanel fendi burberry hermes balenciaga moncler vuitton gabbana missoni
trussardi furla pinko kors klein hilfiger lauren supreme stussy carhartt napapijri woolrich patagonia columbia colmar benetton stradivarius bershka oviesse intimissimi calzedonia tezenis yamamay eastpak invicta swarovski pandora thun morellato rolex omega casio swatch citizen seiko
tissot longines rayban oakley persol sephora lush kiko nivea loreal maybelline clinique lancome lego barbie playmobil nerf funko pokemon pikachu spiderman batman superman hulk thor avengers marvel frozen minnie topolino paperino pluto patrol bluey bing peppa pig masha orso winx
gormiti bakugan beyblade transformers minecraft fortnite roblox sonic zelda fifa hogwarts grifondoro potter naruto goku dragonball dragon ball piece luffy monopoly cluedo risiko dixit clementoni ravensburger trudi inglesina cybex foppapedretti stitch kitty kuromi labubu squishmallow
thermomix roomba crayola juventus juve inter milan atalanta sampdoria genoa fiorentina barcelona manchester psg nba lakers lamborghini maserati mclaren guzzini alessi bialetti lavazza illy kimbo borbone nutella ferrero lindt perugina haribo kinder barilla poltronesofa natuzzi jysk scavolini lube stosa
calligaris kartell artemide eminflex dorelan thermos tupperware pyrex lagostina tefal moulinex rowenta philips braun kenwood kitchenaid girmi ariete imetec gillette panasonic sonos bose jbl marshall beats sennheiser jabra gopro dji polaroid instax fujifilm nikon leica
ebbasta maneskin geolier tedua coldplay pinguini subsonica negramaro
""".split())
_DI_CASA = frozenset("mamma papa nonna nonno zia zio babbo".split())                      # non dicono chi e'
_NON_E_UN_NOME = {"aurora": "boreal", "franco": "svizzer", "franchi": "svizzer", "rosa": ""}  # «aurora boreale», «cambio franco svizzero»
# Dopo una di queste viene spesso il nome di una persona o di una ditta.
_CHI_E = (r"dott?|dottor(?:e|essa|i)?|dottssa|prof|profssa|professor(?:e|essa|i)?|ing|ingegner[ei]?|avv|avvocat[oa]|geom|geometra|rag|ragionier[ea]|maestr[oa]|capo|"
          r"titolare|responsabile|direttor[ei]|direttrice|colleg(?:a|hi|he)|amic(?:o|a|i|he)|vicin[oaie]|padron[ea]|padrone di casa|inquilin[oaie]|coinquilin[oaie]|zi[oa]|cugin[oaie]|cognat[oaie]|nipot[ei]|"
          r"suocer[oaie]|figli[oa]|fratell[oi]|sorell[ae]|marito|moglie|compagn[oa]|fidanzat[oa]|ragazz[oa]|nonn[oa]|mamma|papa|madre|padre|famiglia|ditta|azienda|societa|impresa|studio|negozio|"
          r"ristorante|pizzeria|bar|officina|hotel|albergo|clinica|cooperativa|agenzia")
_PRIMA_DI_UN_NOME = re.compile(
    r"\b(?:signor[aei]?|sig|sigra|" + _CHI_E + r"|di nome|si chiama|mi chiamo|chiamat[oa]|cognome|(?:lavor\w+|assunt[oa]|stage|colloquio|licenziat[oa]|contratto) "
    r"(?:a|al|alla|da|dal|dalla|in|per|per la|presso|con))\W*$")
_UNA_PAROLA = re.compile(r"[^\W\d_]+")
_GRIDA = 0.6        # tante maiuscole cosi' in una riga: scrive tutto maiuscolo, e non vogliono dire niente


def _come_l_ha_scritte(letto: str) -> dict[str, tuple[bool, bool]]:
    """Ogni parola di quel testo: (con la maiuscola in mezzo a una frase, dopo «il signor», «la ditta», «si chiama»…)."""
    fuori: dict[str, tuple[bool, bool]] = {}
    for riga in letto[:20000].splitlines():
        lettere = sum(map(str.isalpha, riga))
        grida = lettere > 3 and sum(map(str.isupper, riga)) > _GRIDA * lettere
        for m in _UNA_PAROLA.finditer(riga):
            davanti = riga[max(0, m.start() - 40):m.start()]
            dentro = m[0][0].isupper() and not grida and re.search(r"[^\s«\"“(*#-]", davanti) is not None and re.search(r"[.!?:…][\s«\"“(*]*$", davanti) is None
            persona = _PRIMA_DI_UN_NOME.search(_senza_accenti(davanti).replace(".", "")) is not None
            n = _senza_accenti(m[0])
            gia = fuori.get(n, (False, False))
            fuori[n] = (gia[0] or dentro, gia[1] or persona)
    return fuori


def _conosciuta(n: str) -> bool:
    """Una parola italiana come le altre: sta nel manuale o fra quelle delle regole."""
    return manuale.radice(n) in manuale._carica().raro or regole._ESCE.fullmatch(n) is not None


# «Mia suocera ha perso la carta d'identità, come si rifà a Galatina?», «sto in campeggio a Vieste»: di un paese che non sta in nessun elenco restava la domanda senza il posto; e «ho visto Oppenheimer, chi è il regista?» senza il film (30/12/2026).
_UN_POSTO = re.compile(r"(?<![\w'’])(?P<prep>[Aa]d?|[Ii]n|[Dd]a|[Dd]i|[Pp]er|[Ee]n|[Nn]ach|[Nn]ear|[Aa]t)\s{1,3}(?P<p>[A-ZÀ-Þ][\w'’-]*(?:\s{1,3}(?:(?:di|del|della|delle|dei|sul|in|al)\s{1,3})?[A-ZÀ-Þ][\w'’-]*){0,3})")
_ANCHE_A_QUALCUNO = re.compile(r"\b(?:vend(?:o|ere|ut\w)|affitta(?:re|t\w)|pag(?:o|are|at\w)|lascia(?:re|t\w)|rubat\w|intestat\w|cointestat\w|denunciat\w|cedut\w|dato|dev[oe](?: \w+){0,2} (?:soldi|euro)|bene|vicin\w)(?: [\w']+){0,3}$")
_GRANDE = r"[A-ZÀ-Þ][\w'’.-]*"
_UN_TITOLO = re.compile(rf"\b(?:(?P<opera>[Ff]ilm|[Ss]erie(?:\s+[Tt][Vv])?|[Tt]elefilm|[Ff]iction|[Ll]ibr[oi]|[Rr]omanz[oi]|[Cc]anzon[ei]|[Aa]lbum|[Gg]ioc(?:o|hi)|[Vv]ideogioc(?:o|hi)|[Ss]pettacol[oi]|[Mm]usical|[Oo]pera|[Cc]ommedia|[Mm]ostra|[Aa]pp|[Pp]rogramma|[Ss]quadra|[Pp]odcast|[Aa]nime|[Mm]anga|[Ff]umett[oi]|"
                         rf"[Cc]artone(?:\s+animato)?|[Dd]ocumentari[oi]|[Rr]ivista|[Gg]iornale)(?P<di>\s+(?:di|del|dei|della|su|sul|sulla))?|(?P<letto>(?:letto|leggere|leggo|leggendo))|(?P<visto>(?:visto|vedere|guardato|guardare|guardando|finito|iniziato|cominciato)))\s+(?:(?:il|la|lo|i|gli|le)\s+|l['’])?[«\"“']?(?P<t>{_GRANDE}(?:\s+(?:(?:e|di|del|della|dell['’]|degli|dei|delle|a|al|alla|in|il|la|lo|i|gli|le|d|the|of|and)\s+){{0,2}}{_GRANDE}){{0,6}})")
_DI_UN_OPERA = re.compile(r"\b(?:regist|attor|attric|oscar|premi|cast\b|tram[ae]\b|final|episod|stagion|puntat|sequel|seguit|dura\b|streaming|danno\b|cinema|colonna sonora|tratt|stori[ae] ver|girat|ambientat|doppiat|scritt|autor|libr|film|serie\b|netflix|recension|critic|incass|personagg|protagonist|esce\b|escono\b|uscit|terzo\b|simili\b)")


# «Mi hanno consigliato il ristorante Mezzaluna di Lecce, a che ora apre?»: chiede di quel posto. «Lavoro al ristorante Mezzaluna» no.
_UN_LOCALE = re.compile(rf"\b(?:[Rr]istorante|[Pp]izzeria|[Tt]rattoria|[Oo]steria|[Hh]otel|[Aa]lbergo|[Aa]griturismo|[Pp]ub|[Ll]ocale|[Dd]iscoteca|[Ll]ido|[Cc]inema|[Tt]eatro|[Mm]useo|[Pp]alestra|[Pp]iscina|[Cc]ampeggio)\s+(?:(?:il|la|lo|al|alla|da|dal)\s+)?(?P<t>{_GRANDE}(?:\s+{_GRANDE}){{0,3}})")
_CHIEDE_DEL_LOCALE = re.compile(r"\b(?:apr[eo]|aprono|chiud\w+|apert[oi]|chius[oi]|orari[oi]?|recension\w*|menu|prenot\w+|telefono|numero|dov.? ?e|dove si trova|indirizzo|com.? ?e|si mangia|quanto costa|prezz[oi]|parcheggi\w*|a che ora)\b")
_CI_LAVORA = re.compile(r"\b(?:lavor|assunt|licenziat|colloqui|titolar|proprietari|gestisc|gestor|capo|collegh|contratt|stage)")


def _posti_e_titoli(letto: str) -> set[str]:
    """Le parole con la maiuscola che sono un paese («a Galatina») o un'opera («il film Dune», «ho letto Il Gattopardo»), e non qualcuno."""
    fuori: set[str] = set()
    for riga in letto[:20000].splitlines():
        lettere = sum(map(str.isalpha, riga))
        if lettere > 3 and sum(map(str.isupper, riga)) > _GRIDA * lettere:
            continue
        for m in _UN_POSTO.finditer(riga):
            parole, prep, prima = [_senza_accenti(p) for p in _UNA_PAROLA.findall(m["p"])], _senza_accenti(m["prep"]), campi._piatto(riga[max(0, m.start() - 60):m.start()])
            if parole[0] in conoscenti.NOMI and (len(parole) > 1 or prep not in ("a", "ad", "in") or cielo._A_QUALCUNO.search(prima)) and parole[:2] != ["martina", "franca"]:   # «la borsa di Ginevra Verdolini»
                continue
            if parole[:2] == ["martina", "franca"] or cielo._e_un_posto(parole, prep if prep in ("a", "ad", "da", "di", "per") else "in", prima) and not _ANCHE_A_QUALCUNO.search(prima):
                fuori.update(parole)
        if (piatta := _senza_accenti(riga)) and _CHIEDE_DEL_LOCALE.search(piatta) and not _CI_LAVORA.search(piatta):
            fuori.update(_senza_accenti(p) for m in _UN_LOCALE.finditer(riga) for p in _UNA_PAROLA.findall(m["t"]))
        for m in _UN_TITOLO.finditer(riga):
            parole = [_senza_accenti(p) for p in _UNA_PAROLA.findall(m["t"])]
            chiunque = m["opera"] and not m["di"] or m["letto"]
            if chiunque or (m["di"] or _DI_UN_OPERA.search(_senza_accenti(riga))) and not (parole[0] in conoscenti.NOMI or parole[0] in conoscenti.COGNOMI):
                fuori.update(parole)
    return fuori


def _puo_uscire(scritta: str, dopo: str, lette: dict[str, tuple[bool, bool]], si_sa: set[str] = frozenset()) -> bool:
    """Una parola scelta dall'AI: puo' andare al motore di ricerca? Le sue si'; quelle dell'utente solo se non possono essere il nome di qualcuno."""
    for parte in _UNA_PAROLA.findall(scritta):   # «D'Angelo», «Rossi-Bianchi»
        n = _senza_accenti(parte)
        if n in si_sa:
            continue
        if n in conoscenti.NOMI and n not in _DI_CASA and not (n in _NON_E_UN_NOME and _senza_accenti(dopo).startswith(_NON_E_UN_NOME[n])):
            return False
        if n not in lette or len(n) < 2:
            continue
        maiuscola, persona = lette[n]
        if n in conoscenti.COGNOMI and (persona or maiuscola and n not in _SI_PUO or parte[0].isupper() and n not in _SI_PUO):
            return False
        if n in _SI_PUO or n in _MARCHE and not persona:
            continue
        if maiuscola and persona or not _conosciuta(n) and (maiuscola or persona or parte[0].isupper()):
            return False
    return True


# «Come si tiene in piedi una storia a distanza?»: cercando arrivavano articoli e prezzi dei voli, e la risposta parlava di quelli (31/12/2026).
_FRA_PERSONE = re.compile(r"\b(?:relazion[ei]|rapport[oi]|stori[ae]|amore|coppia) (?:\w+ )?a distanza\b|\b(?:comunicare|parlare|dialogare|comportarsi) con\b|\b(?:autostima|gelosia|litig\w+|amicizi[ae]|innamorat\w*|innamorarsi|corteggia\w+|"
                          r"riconquista\w*|conquistare (?:una? )?(?:ragazz|donn|uom)\w+|timidezza|crisi di coppia|problemi di coppia|relazione di coppia|rapporto di coppia)\b")
_MA_SI_CERCA = re.compile(r"\b(?:legg[ei]|legal\w+|diritt[oi]|normativ\w+|reat[oi]|denuncia\w*|inps|permess[oi]|vist[oi]|cost[oi]|prezz[oi]|tariff\w+|psicolog\w+|terapeut\w+|terapi[ae]|consultori\w*|numer[oi]|centr[oi]|cors[oi]|libr[oi]|film|canzon\w+|app|"
                          r"client[ei]|operator[ei]|assistenza|ufficio|inquilin\w*|condomin\w*|banca|sordit\w+|sord[oi]|demenza|alzheimer|autis\w+|afasia|animali|cane|gatto|servizio|fratell\w+|neonat\w+|bambin\w+|lavor\w+|smart)\b")


def fra_persone(parole: str) -> bool:
    """Le parole scelte chiedono come comportarsi con qualcuno: si risponde e basta, sul web non c'e' un fatto da controllare."""
    piane = _senza_accenti(parole or "")
    return bool(_FRA_PERSONE.search(piane)) and not _MA_SI_CERCA.search(piane)


def pulisci(detto: str, letto: str) -> str:
    """Le parole da cercare, o "" se non serve cercare. Quello che puo' essere di una persona non esce. letto: tutto quello che l'AI che le ha scelte ha letto
    di lui (ha_letto): la domanda, i messaggi di prima, i ricordi."""
    m = re.match(r"^\W*CERCA\b\W*(.+)", (detto or "").strip())
    if not m:
        return ""
    tenute = _senza_i_suoi(re.sub(r"\bNO\b\W*$", "", m[1][:400]), letto)
    parole = " ".join(tenute[:PAROLE])
    return parole if len(tenute) >= 2 and len(parole) >= 8 and not da_cercare._DATI_PERSONALI.search(parole) else ""


def _senza_i_suoi(parole: str, letto: str) -> list[str]:
    parole = re.sub(r"[«»\"“”*<>|()\[\]]", " ", _CODICI.sub(" ", solo_la_cosa.senza_vie(parole.strip(" «»\"'*.;:<>"), letto))).split()
    lette, si_sa = _come_l_ha_scritte(letto), _posti_e_titoli(letto)
    return [p for p, dopo in zip(parole, [*parole[1:], ""]) if _puo_uscire(p, dopo, lette, si_sa)]


def argomento(racconto: str, letto: str = "") -> str:
    """Di quello che l'utente racconta prima di chiedere, le parole che contano, anche una sola: «sono celiaco» -> «celiaco», «mia madre Carla Verdolini ha un tumore al seno» -> «madre tumore seno»."""
    parole = " ".join(_senza_i_suoi(" ".join(_che_contano(racconto)), letto or racconto)[:PAROLE])
    return "" if da_cercare._DATI_PERSONALI.search(parole) or not re.search(r"[^\W\d_]{3}", parole) else parole


def _che_contano(testo: str) -> list[str]:
    parole = _PAROLA_O_NUMERO.findall(da_cercare._pulita(_CODICI.sub(" ", solo_la_cosa.senza_vie(testo))))   # prima di dividere: di «mario@verdolini.it» restava «verdolini»
    return [p for i, p in enumerate(parole) if p[0].isdigit() or "&" in p or manuale.parole_piene(p) or _senza_accenti(p) in ("non", "senza") and _nega(parole[i + 1:i + 5])
            or _senza_accenti(p) in _QUANTI and (not i or parole[i - 1].lower() != "da") and _SI_CONTANO.match(_senza_accenti(" ".join(parole[i + 1:i + 2])))]


# L'app che cerca da sola, e a volte l'AI, mandavano al motore la frase dell'utente com'era («sono in malattia ma domani ho il dentista, posso uscire?»), o il nome
# di uno dei suoi (24/12/2026): di «mio cognato Gaspare Verdolini mi ha denunciato» basta la denuncia. Un nome detto senza dire che e' dei suoi si cerca.
_DEI_SUOI = re.compile(r"(?:\b(?:mi[oae]|miei|nostr[oaie]) (?:ex |nuov[oa] |vecchi[oa] |futur[oa] )?(?:ex|" + _CHI_E + r")(?: di (?:lavoro|casa|banco|classe|sopra|sotto))?(?: si chiama)?|"
                       r"\b(?:signor[aei]?|sig|sigra)|\bmi chiamo|\bmio nome e'?|\blavor(?:o|avo|iamo)(?: \w+){0,4}? (?:alla|da|dalla|presso|per|per la))\W*$")
_DI_SE = re.compile(r"\b(?:io|mi|me|mi[oae]|miei|ho|sto|avevo|ero|lavoro|abito|vivo|prendo|guadagno|noi|abbiamo|siamo|nostr[oaie])\b|(?:^|\b(?:e|ma|se|io|perche|siccome|non) )sono\b")
_DI_FILA = 5        # tante parole di seguito uguali alle sue: e' la sua frase
# Al posto dei risultati, quando tolte le cose sue non resta niente da cercare.
SOLO_L_ARGOMENTO = ("NON CERCATO: a un motore di ricerca non si mandano frasi dell'utente su di se' ne' nomi di chi conosce. Se serve ancora, richiama lo strumento con 4-9 "
                    "parole solo sull'argomento, senza fatti suoi; se no rispondi con quello che sai, senza dire di aver cercato sul web.")


DAL_SUO_TESTO = ("NON CERCATO: quelle parole vengono dal testo che l'utente ti ha dato, ed e' roba sua: a un motore di ricerca non si manda. Per correggerlo, riscriverlo, riassumerlo, tradurlo o rispondere non serve cercare: "
                 "fallo adesso con quello che sai. Se ti manca una regola generale cerca solo quella, senza parole del suo testo; se no rispondi, senza dire di aver cercato sul web.")
_LAVORA_SUL_TESTO = re.compile(r"\b(?:rend(?:i|imi|il[oa]|ere)|miglior\w+|sistem\w+|aggiust\w+|abbell\w+|corregg\w+|correzion\w+|error\w+|rilegg\w+|riscriv\w+|riformul\w+|accorci\w+|allung\w+|riassum\w+|riassunt\w+|sintetizz\w+|traduc\w+|tradurr?\w*|rispond\w*|"
                               r"scriv(?:i|imi|igli|ile)|va bene|(?:come|ti|mi|non) suona|suona (?:bene|male|meglio|stran\w+|naturale?|formale|troppo|un po|giust\w)|curriculum|cv|(?:gli|le) (?:dico|scrivo)|(?:cosa|che) (?:gli |le )?(?:dico|scrivo)|translate|correct|proofread|rewrite|summari[sz]e|reply|answer|shorten|improve)\b")
_IN_PRIMA_PERSONA = re.compile(r"\b(?:io|mi|me|mi[oae]|miei|ho|sono|abbiamo|siamo|noi|nostr[oaie]|cerco|scrivo|vorrei|chiedo|soffro|prendo|lavoro|abito|vivo|devo|posso|voglio|riesco|studio|sto|avevo|ero|avrei|i|my|am|we|our|have)\b")


def _radici(testo: str) -> set[str]:
    return {p[:5] for p in re.findall(r"[^\W_]{4,}", _senza_accenti(testo[:20_000]))}


def dal_suo_testo(ricerca, chiesto, history=()) -> bool:
    """«Correggi questa mail: … soffro di depressione…», e l'AI cerca «errori mail depressione farmaco»: le parole vengono da un testo in cui qualcuno parla di se'. Un avviso dell'INPS o un articolo si cercano."""
    if not isinstance(ricerca, str) or not isinstance(chiesto, str) or da_cercare.lo_chiede_lui(chiesto):
        return False
    coppie = [(c, t) for c, t, _staccato in campi._comando_e_testo(chiesto[:20_000].strip())]
    if len(chiesto) <= 120:   # «correggila», e la mail stava nel messaggio prima
        from . import testo_interno   # qui: importa mezzo Jack. Il quaderno e i controlli dell'app stanno fra i messaggi col ruolo dell'utente, ma non sono suoi: «quando suona Ultimo a Roma?» non si poteva piu' cercare (30/12/2026)
        prima = [m["content"] for m in list(history or ())[-6:] if isinstance(m, dict) and m.get("role") == "user" and isinstance(m.get("content"), str) and len(m["content"]) > 120 and not testo_interno.e_una_nota(m["content"])]
        coppie += [(chiesto, prima[-1])] if prima else []
    cercate = _radici(ricerca[:600])
    for comando, testo in coppie:
        comando = _senza_accenti(comando)
        if not _LAVORA_SUL_TESTO.search(comando):
            continue
        if len(_IN_PRIMA_PERSONA.findall(_senza_accenti(testo[:3000]))) < 2 and not re.search(r"\b(?:mi[oa]|nostr[oa]|my)\b", comando):
            continue
        proprie = cercate - _radici(comando)
        sue = proprie & _radici(testo)
        if len(sue) >= 3 or len(sue) == 2 and len(proprie) <= 4:
            return True
    return False


def al_motore(ricerca, chiesto, history=()) -> str:
    """Quello che va al motore, chiunque cerchi (l'app da sola o l'AI): le parole com'erano, o solo quelle che contano se ripetono una frase in cui l'utente
    parla di se'. "" se non resta niente da cercare. Senza ricerca vale il messaggio dell'utente."""
    chiesto = tempo.giorni_in_chiaro(chiesto) if isinstance(chiesto, str) else ""
    ricerca = solo_la_cosa.senza_recapiti(solo_la_cosa.senza_consegna(tempo.giorni_in_chiaro((ricerca if isinstance(ricerca, str) and ricerca.strip() else chiesto)[:2000])), chiesto)
    viaggio = solo_il_viaggio.nella_ricerca(prima := ricerca, chiesto)
    ricerca = solo_la_cosa.senza_i_fatti_suoi(viaggio, chiesto)
    ricerca = solo_il_viaggio.col_suo_giorno(viaggio, ricerca) if viaggio != prima or solo_il_viaggio.senza_il_perche(chiesto) != chiesto else ricerca   # di un viaggio: il posto e il giorno, non perche' ci va e con chi (31/12/2026)
    if da_cercare._CERCA_TU.search(_senza_accenti(chiesto[:2000])):   # «cercami su internet…»: lo vuole lui, con le sue parole
        return ricerca
    return solo_la_cosa.per_il_motore(_senza_di_lui(ricerca, chiesto, history), chiesto)   # targhe, PIN, codici e chi conosce non escono nemmeno da una domanda che non parla di lui (30/12/2026)


def _senza_di_lui(ricerca: str, chiesto: str, history) -> str:
    if _e_la_sua(ricerca, chiesto):
        corta = pulisci("CERCA " + " ".join(_che_contano(ricerca)), ha_letto(chiesto, history))
        if len(corta.split()) > 1 or _DI_SE.search(_CONSIGLIA_JACK.sub(" ", _senza_accenti(ricerca))):
            return corta   # «che lavatrice mi consigli?»: restava «lavatrice», una parola sola, e non si cercava. Qui «mi» e' Jack che consiglia (30/12/2026)
    if not (nomi := _nomi_dei_suoi("\n".join([chiesto, *(m["content"][:1500] for m in list(history or ())[-8:] if m.get("role") == "user" and isinstance(m.get("content"), str))]))):
        return ricerca
    resta = " ".join(p for p in ricerca.split() if not nomi & {_senza_accenti(x) for x in _UNA_PAROLA.findall(p)})
    return ricerca if resta == " ".join(ricerca.split()) else resta if len(resta.split()) > 1 else ""


_PAROLA_INTERA = re.compile(r"[^\W_]+")
_PAROLA_O_NUMERO = re.compile(r"(?<![\d.,])\d{1,3}[.,]\d{1,3}(?![\d.,]*\d)|[^\W\d_]{1,2}&[^\W\d_]{1,2}(?![^\W_])|[^\W_]+")   # «2.500 euro», «0,75»: «2 500» e' un'altra cosa
# «Mio figlio ha sei anni», «ho due figli»: chi detta i numeri li scrive a parole, e si perdevano (30/12/2026).
_QUANTI = frozenset("due tre quattro cinque sei sette otto nove dieci undici dodici tredici quattordici quindici sedici diciassette diciotto diciannove venti trenta quaranta cinquanta sessanta settanta ottanta novanta cento".split())
_SI_CONTANO = re.compile(r"(?:ann[oi]|mes[ei]|giorn[oi]|settiman[ae]|figl\w{1,2}|bambin\w|bimb\w|gemell\w|person[ae]|adult\w|ragazz\w|nott[ei]|camer[ae]|stanz[ae]|can[ei]|gatt\w|post[oi]|pian[oi]|euro|metr[oi]|litr[oi]|chil[oi])$")
_IN_MEZZO = frozenset("mi ti ci vi si lo la li le gli ne me te ce ve se l un una il i ho hai ha abbiamo hanno avevo aveva e sono era ero stato stata ancora".split())


def _nega(dopo: list[str]) -> bool:
    """«Non pagato», «non mi paga», «non ho ancora pagato»: il «non» resta se la prima parola che conta viene subito."""
    prima = next((p for p in dopo if _senza_accenti(p) not in _IN_MEZZO), "")
    return bool(prima) and bool(manuale.parole_piene(prima))


# «Mi dici quanto costa il parcheggio in piazza Duomo?», «mi serve sapere chi suona…»: parla a Jack, non di se' (30/12/2026).
_LO_CHIEDE_A_JACK = re.compile(r"^(?:(?:ciao|senti|scusa|scusami|allora|jack|ok|e|ma|per favore|per piacere|vorrei|volevo) ){0,3}(?:(?:mi|ci) (?:(?:sai|sapresti|puoi|potresti|riesci a|serve|servirebbe|interessa|piacerebbe) )?(?:dici|dire|dai|dare|trovi|trovare|cerchi|cercare|spieghi|spiegare|consigli|consigliare|mostri|mostrare|indichi|indicare|elenchi|elencare|controlli|"
                               r"controllare|sapere|capire|fai (?:sapere|vedere)|far (?:sapere|vedere)|aiuti a (?:trovare|cercare|capire))) ")


_CONSIGLIA_JACK = re.compile(r"\b(?:mi|ci) (?:consigli|consiglieresti|suggerisci|suggeriresti|proponi|trovi|cerchi|dici|indichi|mostri|elenchi|spieghi)\b")


def _e_la_sua(ricerca: str, chiesto: str) -> bool:
    """Le parole da cercare sono una frase dell'utente, in cui parla di se'?"""
    q, sue = (_PAROLA_INTERA.findall(_senza_accenti(t)) for t in (ricerca, chiesto[:2000]))
    n = min(_DI_FILA, len(q))
    if n < 3 or not _DI_SE.search(_LO_CHIEDE_A_JACK.sub("", " ".join(q))):
        return False
    pezzi = {tuple(sue[i:i + n]) for i in range(len(sue) - n + 1)}
    return any(tuple(q[i:i + n]) in pezzi for i in range(len(q) - n + 1))


_PARTICELLA = re.compile(r"\b(?:D|De|Di|Del|Della|Dello|Dal|Dalla|Lo|La|Li)['’ ]$")   # «la signora D'Angelo», «mio cognato De Verdolini»


_GLIELO_REGALA = re.compile(r"\b(?:regal|compr|prend|port|fa|don|cerc|trov)\w* (?:qualcosa )?(?:a|al|alla|per) (?:(?:mi|nostr|su)\w{1,2} )?(?:\w+ )?\w+ $")


_PREP_E_ARTICOLI = re.compile(r"(?:a|ad|al|allo|alla|ai|alle|da|dal|dalla|dai|di|del|dello|della|dei|delle|in|nel|nella|con|col|su|sul|sulla|per|tra|fra|e|ed|o|ma|che|chi|cosa|come|dove|quando|quanto|quale|quali|il|lo|la|i|gli|le|un|uno|una|non|mi|ci|si|ne|se|qui|anche|vicino|sotto|sopra|dopo|prima)")


def _anche_una_cosa(n: str, letto: str) -> bool:
    """«Mio figlio Leone vuole un peluche di un leone», «mia sorella Alba si trasferisce ad Alba»: la seconda volta non e' lui."""
    volte = [m for m in _UNA_PAROLA.finditer(letto[:4000]) if len(m[0]) == len(n) and _senza_accenti(m[0]) == n][:12] if _conosciuta(n) or n not in conoscenti.NOMI else []
    if len(volte) < 2:
        return False
    for m in volte:
        davanti = _senza_accenti(letto[max(0, m.start() - 60):m.start()])
        if re.search(r"\b(?:un|uno|una|dei|degli|delle) $", davanti) or _conosciuta(n) and m[0].islower() and any(x[0][0].isupper() for x in volte):
            return True
        if m[0][0].isupper() and (a := re.search(r"\bad? $", davanti)) and n not in conoscenti.NOMI and cielo._e_un_posto([n], "a", davanti[:a.start()].strip()):
            return True
    return False


def _nomi_dei_suoi(letto: str) -> set[str]:
    """Il nome suo e di chi conosce: «mi chiamo…», «il mio capo…», «mia sorella…», «la signora…», «lavoro alla…», col cognome che segue."""
    fuori: set[str] = set()
    for riga in letto[:20000].splitlines():
        lettere, fine = sum(map(str.isalpha, riga)), -1
        grida = lettere > 3 and sum(map(str.isupper, riga)) > _GRIDA * lettere
        for m in _UNA_PAROLA.finditer(riga):
            n, grande = _senza_accenti(m[0]), m[0][0].isupper() and not grida
            if len(n) < 3:   # la «D» di D'Angelo non stacca
                continue
            nome = n in conoscenti.NOMI and n not in _DI_CASA or n in conoscenti.COGNOMI
            if grande and fine >= 0 and not riga[fine:m.start()].strip(" '’-") and (nome or n not in _SI_PUO):
                eccolo = True   # il cognome, dopo il nome
            elif _DEI_SUOI.search(_senza_accenti(_PARTICELLA.sub("", riga[max(0, m.start() - 60):m.start()])).replace(".", "")):
                # In minuscolo solo se non e' una parola come le altre: «mio zio alcolizzato» no, «il mio capo verdolucci» si'.
                eccolo = nome or n not in _SI_PUO and (grande or n.endswith("i") and len(n) > 4 and not _conosciuta(n) and bool(manuale.parole_piene(n)))
                if n in _MARCHE and not nome and _GLIELO_REGALA.search(_senza_accenti(riga[max(0, m.start() - 60):m.start()])):   # «regalare a mio figlio Minecraft»
                    eccolo = False
            else:
                eccolo = False
            fine = m.end() if eccolo else -1
            if eccolo:
                fuori.add(n)
    return {n for n in fuori if not _anche_una_cosa(n, letto)}
