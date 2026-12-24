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

from . import campi, conoscenti, da_cercare, manuale, regole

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
   se e' un saluto, uno sfogo, un testo da scrivere, correggere, riassumere o tradurre, un conto con i numeri gia' dati, un esercizio, un indovinello, un
   parere, un'idea, codice da scrivere, una spiegazione che si trova in ogni libro di scuola, o una cosa che sa solo chi scrive
Nelle parole da cercare solo l'argomento, in minuscolo (con la maiuscola solo marche, posti e sigle): mai nomi di persone o di ditte, indirizzi, numeri di
telefono, fatti privati. Per leggi, tasse, uffici e lavoro aggiungi «Italia {anno}»; per telefoni e programmi il nome del modello o del programma, se c'e'."""
# Con delle schede la domanda e' un'altra, e l'ordine conta: chiedendo prima se serve il web e poi se una scheda va bene ne sceglieva 44 giuste su 64, cosi' 29 su
# 31 (24/12/2026). «Niente» per primo, se no a chi racconta una giornata storta arrivava la scheda delle macchie di caffe'.
_CON_LE_SCHEDE = """Una persona in Italia scrive a un assistente. Che cosa serve per risponderle bene? Rispondi con una riga sola, senza spiegare: la prima di queste tre che va bene.
NO
   se non c'e' niente da sapere o da controllare: un saluto, una battuta, uno sfogo o un racconto che non chiede aiuto, un testo da scrivere, correggere, riassumere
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


# ------------------------------------------------------------------------------------------- le lettere che hanno delle regole
# «Scrivimi la disdetta della RC auto»: la lettera arrivava, e la RC auto finisce da sola (24/12/2026). Per una disdetta, un reclamo, una richiesta a un ufficio le
# schede servono come per una domanda; per gli auguri, un annuncio o due righe alla maestra no.
_CHI_SCRIVE = re.compile(r"\b(?:mi )?(?:scriv(?:i|imi|ilo|ila|ere|ermi|iamo|eresti)?|prepar(?:a|ami|i|are|armi)|fammi|fai|fa(?:re|rmi)|serv(?:e|irebbe)|butta(?:mi)? giu|impost(?:a|ami|i|are)|stendi|redig(?:i|ere)|compil(?:a|ami|i|are)|aiut(?:a|ami|i)(?: a)?|"
                         r"vorrei|voglio|devo|puoi|potresti|mi)\b|\b(?:una?|la|il|un|due righe di|il testo (?:di|della|per)|testo (?:di|della|per))? ?(?:letter(?:a|ina)|e-?mail|mail|pec|raccomandat[ao]|messaggi(?:o|no)|testo|modulo|bozza|modello|fac ?simile)\b(?: formale| semplice| breve| tipo)?")
_UN_TESTO = re.compile(r"\b(?:scriv\w+|prepar\w+|redig\w+|butta(?:mi)? giu|stendi|compil\w+|letter(?:a|ina)|e-?mail|mail|pec|raccomandat[ao]|modulo|bozza|modello|fac ?simile)\b|\b(?:fammi|mi fai|mi serve|fare)\b.{0,20}\b(?:disdett\w+|deleg\w+|diffid\w+|reclam\w+|ricors\w+|"
                      r"richiest\w+|domanda|autocertificaz\w+|autodichiaraz\w+|testo|messaggio)\b")
_HA_DELLE_REGOLE = re.compile(r"\b(?:disdett\w+|disdir\w*|disdic\w+|recess\w+|recede\w+|recedo|dimission\w+|dimetter\w*|diffid\w+|reclam\w+|ricors\w+|contest\w+|rimbors\w+|risarcim\w+|indennizz\w+|raccomandat\w+|pec|messa in mora|sollecit\w+|deleg\w+|"
                             r"autocertificaz\w+|autodichiaraz\w+|preavvis\w+|istanza|caparra|deposito cauzionale|cauzione|affitt\w+|inquilin\w+|padron\w+ di casa|proprietari\w+|condomini\w+|amministrator\w+|bollett\w+|assicurazion\w+|banca|inps|"
                             r"agenzia delle entrate|comune|questura|ferie|congedo|maternita|aspettativa|part ?-?time|stipendi\w+|busta paga|tfr|garanzia|multa|verbale|cartella (?:esattoriale|di pagamento)|rateizz\w+|rate|residenza|mantenimento|eredita|"
                             r"abbonament\w+|contratto|operatore|gestore|fornitore|volo|bagagli\w*|pacco|reso|difettos\w+)\b")
_SENZA_REGOLE = re.compile(r"\b(?:d'amore|babbo natale|befana|augur\w+|di presentazione|motivazional\w+|candidatur\w+|curriculum|cv|annunci\w*|recension\w+|poesi\w+|discors\w+|tema|invit\w+|ringrazi\w+|condoglianz\w+|post|didascali\w+|slogan|storia|racconto|"
                          r"avviso (?:ai|per i) client\w+|cartello)\b")
_DA_MANDARE = re.compile(r"\b(?:manda(?:gli|le|lo|la|li|ci|mela|melo|glielo|gliela)?|mandate|invia(?:gli|le|lo|la|li|mela|melo)?|spedisci\w*|inoltra\w*|rispondi(?:gli|le)?)\b")   # e' un'azione: li' comanda l'azione
_PER_LA_LETTERA = """Una persona in Italia chiede di scrivere una lettera, una mail o un modulo. Queste sono schede gia' pronte e controllate. Ce n'e' una che dice una regola da sapere
prima di mandarlo: se quel testo serve davvero, a chi e come si manda, entro quando, che cosa gli spetta? Rispondi con una riga sola, senza spiegare:
SCHEDA: <numero, o due numeri se servono tutte e due>
   se parla proprio di quello che lui vuole ottenere con quel testo
NO
   se nessuna ne parla, anche se ci sono le stesse parole
{schede}"""
_NON_LO_CHIEDE = re.compile(r"^(?:ciao |scusa |jack )*(?:come|che|cosa|cos'e|quando|quanto|dove|perche|chi|quale?|si puo|posso|devo|e obbligatori\w+)\b|\b(?:ho ricevuto|mi (?:ha|hanno) (?:mandato|scritto|inviato)|mi e arrivat\w+|e arrivat\w+)\b(?!.*\b(?:scriv|prepar|rispond))")
ACCANTO_A_UN_TESTO = ("\n\n[Nota dell'app: chiede un testo da scrivere, e lo riceve. Ma se le schede qui sopra dicono che quel testo non serve, che non basta, o che la cosa si fa in un "
                      "altro modo (per esempio online) o entro un certo giorno, diglielo prima del testo, in una o due frasi. Nel testo metti solo quello che serve a chi lo riceve.]")


def lettera_con_regole(chiesto) -> bool:
    """Chiede di scrivere una disdetta, un reclamo, una richiesta: un testo che per la legge o per un ufficio va fatto in un certo modo."""
    if not isinstance(chiesto, str) or not 12 <= len(chiesto) <= LUNGA:
        return False
    piana = _senza_accenti(chiesto)
    return bool(_UN_TESTO.search(piana) and _HA_DELLE_REGOLE.search(piana)) and not any(r.search(piana) for r in (_SENZA_REGOLE, _NON_LO_CHIEDE, _DA_MANDARE))


def di_cosa_parla(chiesto: str) -> str:
    """La richiesta senza le parole che dicono solo di scriverla: «mi prepari la raccomandata per contestare la multa?» -> «per contestare la multa?»."""
    resto = " ".join(_CHI_SCRIVE.sub(" ", _senza_accenti(chiesto)).split())
    return resto if len(re.findall(r"[a-z]{4,}", resto)) >= 1 else chiesto


def per_la_lettera(chiesto: str, history, schede: list[str]) -> list[dict]:
    return [{"role": "system", "content": _PER_LA_LETTERA.format(schede="\n".join(f"{n}. {s}" for n, s in enumerate(schede, 1)))}, {"role": "user", "content": col_filo(chiesto, history)}]


def schede_scelte(detto: str, quante: int) -> list[int]:
    """«SCHEDA: 2» -> [1]. Al massimo due; i numeri che non esistono non contano."""
    m = re.match(r"^\W*SCHED[AE]\b\W*(\d[\d ,e]*)", (detto or "").strip())
    return list(dict.fromkeys(int(n) - 1 for n in re.findall(r"\d+", m[1]) if 1 <= int(n) <= quante))[:2] if m else []


# Posta, codici, numeri lunghi, date intere, targhe, vie.
_CODICI = re.compile(r"\S*@\S*|\b(?=\w*\d)(?=\w*[A-Za-z])\w{9,}\b|\b\d{5,}\b|\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b|\b[A-Za-z]{2}[ -]?\d{3}[ -]?[A-Za-z]{2}\b|"
                     r"\b(?:[Vv]ia|[Vv]iale|[Cc]orso|[Pp]iazza|[Vv]icolo|[Ll]argo|[Ss]trada)\s+(?:(?:[a-z]{1,5}\s+)?[A-ZÀ-Þ][a-zà-ÿ]\w*(?:\s+[A-ZÀ-Þ][a-zà-ÿ]\w*)?(?:\s+\d+)?|\w+\s+\d+)")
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
stato comune regione provincia ministero agenzia entrate poste polizia carabinieri prefettura questura tribunale motorizzazione dogana ambasciata consolato farnesina guardia finanza
imu tari tasi irpef irap iva tfr tfm naspi dis coll rol ccnl rsu cud cu unico anf auu adi sfl ape ires ztl gpl rc abs esp adas usb hdmi ssd hdd ram cpu gpu vpn dns ip ssh pdf jpg png csv xml html css sql
json led lcd oled wifi bluetooth nfc sim esim sms mms gps qr pin puk imei otp atm pos iban bic swift sepa btp bot cct etf taeg tan tasso isin haccp scia cila ape epc pvc abs hiv hpv psa tsh ves pcr
tac rmn ecg dsa adhd bes pei pdp dop igp bio fans tso nhs esta eta etias ehic team ape iso din cee ce uni ice bmi imc
down asperger alzheimer parkinson crohn covid tourette basedow hashimoto erasmus
gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre lunedi martedi mercoledi giovedi venerdi sabato domenica natale pasqua pasquetta capodanno
ferragosto epifania befana carnevale halloween immacolata santo stefano quaresima avvento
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
""".split()) | frozenset(regole.PAESI.split())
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


def _puo_uscire(scritta: str, dopo: str, lette: dict[str, tuple[bool, bool]]) -> bool:
    """Una parola scelta dall'AI: puo' andare al motore di ricerca? Le sue si'; quelle dell'utente solo se non possono essere il nome di qualcuno."""
    for parte in _UNA_PAROLA.findall(scritta):   # «D'Angelo», «Rossi-Bianchi»
        n = _senza_accenti(parte)
        if n in conoscenti.NOMI and n not in _DI_CASA and not (n in _NON_E_UN_NOME and _senza_accenti(dopo).startswith(_NON_E_UN_NOME[n])):
            return False
        if n not in lette or len(n) < 2:
            continue
        maiuscola, persona = lette[n]
        if n in conoscenti.COGNOMI and (persona or maiuscola and n not in _SI_PUO or parte[0].isupper() and n not in _SI_PUO):
            return False
        if n in _SI_PUO:
            continue
        if maiuscola and persona or not _conosciuta(n) and (maiuscola or persona or parte[0].isupper()):
            return False
    return True


def pulisci(detto: str, letto: str) -> str:
    """Le parole da cercare, o "" se non serve cercare. Quello che puo' essere di una persona non esce. letto: tutto quello che l'AI che le ha scelte ha letto
    di lui (ha_letto): la domanda, i messaggi di prima, i ricordi."""
    m = re.match(r"^\W*CERCA\b\W*(.+)", (detto or "").strip())
    if not m:
        return ""
    parole = re.sub(r"\bNO\b\W*$", "", m[1][:400]).strip(" «»\"'*.;:<>")
    parole = re.sub(r"[«»\"“”*<>|()\[\]]", " ", _CODICI.sub(" ", parole)).split()
    lette = _come_l_ha_scritte(letto)
    tenute = [p for p, dopo in zip(parole, [*parole[1:], ""]) if _puo_uscire(p, dopo, lette)]
    parole = " ".join(tenute[:PAROLE])
    return parole if len(tenute) >= 2 and len(parole) >= 8 and not da_cercare._DATI_PERSONALI.search(parole) else ""


# L'app che cerca da sola, e a volte l'AI, mandavano al motore la frase dell'utente com'era («sono in malattia ma domani ho il dentista, posso uscire?»), o il nome
# di uno dei suoi (24/12/2026): di «mio cognato Gaspare Verdolini mi ha denunciato» basta la denuncia. Un nome detto senza dire che e' dei suoi si cerca.
_DEI_SUOI = re.compile(r"(?:\b(?:mi[oae]|miei|nostr[oaie]) (?:ex |nuov[oa] |vecchi[oa] |futur[oa] )?(?:ex|" + _CHI_E + r")(?: di (?:lavoro|casa|banco|classe|sopra|sotto))?(?: si chiama)?|"
                       r"\b(?:signor[aei]?|sig|sigra)|\bmi chiamo|\bmio nome e'?|\blavor(?:o|avo|iamo)(?: \w+){0,4}? (?:alla|da|dalla|presso|per|per la))\W*$")
_DI_SE = re.compile(r"\b(?:io|mi|me|mi[oae]|miei|ho|sto|avevo|ero|lavoro|abito|vivo|prendo|guadagno|noi|abbiamo|siamo|nostr[oaie])\b|(?:^|\b(?:e|ma|se|io|perche|siccome|non) )sono\b")
_DI_FILA = 5        # tante parole di seguito uguali alle sue: e' la sua frase
# Al posto dei risultati, quando tolte le cose sue non resta niente da cercare.
SOLO_L_ARGOMENTO = ("NON CERCATO: a un motore di ricerca non si mandano frasi dell'utente su di se' ne' nomi di chi conosce. Se serve ancora, richiama lo strumento con 4-9 "
                    "parole solo sull'argomento, senza fatti suoi; se no rispondi con quello che sai, senza dire di aver cercato sul web.")


def al_motore(ricerca, chiesto, history=()) -> str:
    """Quello che va al motore, chiunque cerchi (l'app da sola o l'AI): le parole com'erano, o solo quelle che contano se ripetono una frase in cui l'utente
    parla di se'. "" se non resta niente da cercare. Senza ricerca vale il messaggio dell'utente."""
    chiesto = chiesto if isinstance(chiesto, str) else ""
    ricerca = (ricerca if isinstance(ricerca, str) and ricerca.strip() else chiesto)[:2000]
    if da_cercare._CERCA_TU.search(_senza_accenti(chiesto[:2000])):   # «cercami su internet…»: lo vuole lui, con le sue parole
        return ricerca
    if _e_la_sua(ricerca, chiesto):
        parole = _PAROLA_INTERA.findall(da_cercare._pulita(ricerca))
        dicono = [p for i, p in enumerate(parole) if p.isdigit() or manuale.parole_piene(p) or _senza_accenti(p) in ("non", "senza") and _nega(parole[i + 1:i + 5])]
        return pulisci("CERCA " + " ".join(dicono), ha_letto(chiesto, history))
    if not (nomi := _nomi_dei_suoi("\n".join([chiesto, *(m["content"][:1500] for m in list(history or ())[-8:] if m.get("role") == "user" and isinstance(m.get("content"), str))]))):
        return ricerca
    resta = " ".join(p for p in ricerca.split() if not nomi & {_senza_accenti(x) for x in _UNA_PAROLA.findall(p)})
    return ricerca if resta == " ".join(ricerca.split()) else resta if len(resta.split()) > 1 else ""


_PAROLA_INTERA = re.compile(r"[^\W_]+")
_IN_MEZZO = frozenset("mi ti ci vi si lo la li le gli ne me te ce ve se l un una il i ho hai ha abbiamo hanno avevo aveva e sono era ero stato stata ancora".split())


def _nega(dopo: list[str]) -> bool:
    """«Non pagato», «non mi paga», «non ho ancora pagato»: il «non» resta se la prima parola che conta viene subito."""
    prima = next((p for p in dopo if _senza_accenti(p) not in _IN_MEZZO), "")
    return bool(prima) and bool(manuale.parole_piene(prima))


def _e_la_sua(ricerca: str, chiesto: str) -> bool:
    """Le parole da cercare sono una frase dell'utente, in cui parla di se'?"""
    q, sue = (_PAROLA_INTERA.findall(_senza_accenti(t)) for t in (ricerca, chiesto[:2000]))
    n = min(_DI_FILA, len(q))
    if n < 3 or not _DI_SE.search(" ".join(q)):
        return False
    pezzi = {tuple(sue[i:i + n]) for i in range(len(sue) - n + 1)}
    return any(tuple(q[i:i + n]) in pezzi for i in range(len(q) - n + 1))


_PARTICELLA = re.compile(r"\b(?:D|De|Di|Del|Della|Dello|Dal|Dalla|Lo|La|Li)['’ ]$")   # «la signora D'Angelo», «mio cognato De Verdolini»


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
            else:
                eccolo = False
            fine = m.end() if eccolo else -1
            if eccolo:
                fuori.add(n)
    return fuori
