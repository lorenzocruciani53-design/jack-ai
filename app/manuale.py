"""Il manuale di Jack: fatti controllati, messi accanto alla domanda solo quando servono (23/12/2026).

Dall'esame grande (scripts/qualita/grande.py): le AI gratuite scrivono bene ma ricordano male dosi, tempi, scadenze, leggi italiane, e
consigliano rimedi che non funzionano. Le voci (app/manuale_dati, regole nel suo LEGGIMI.md) le hanno scritte e ricontrollate sul web altri,
una volta sola: qui si trova quella giusta con le parole della domanda e, se c'e', col suo significato (lo stesso vettore che serve gia' a
capire il campo: niente attese in piu'). «Sento raschiare nel muro» trova i topi anche se la parola non c'e'.

- scelte(domanda, history, vettore): le voci da mettere accanto alla domanda, e quelle che forse c'entrano (lo decide smista.py);
- testo(voci): come si scrivono accanto alla domanda;
- trova(domanda, vettore): le voci che parlano della stessa cosa, coi punti.

I significati delle voci stanno in <argomento>.significati: li rifa' `python scripts/manuale.py significati`. A una voce cambiata dopo si arriva
con le parole, finche' non si rifanno."""
from __future__ import annotations

import hashlib
import heapq
import json
import math
import re
import struct
import sys
import unicodedata
from array import array
from collections import Counter
from datetime import date
from functools import lru_cache
from operator import mul
from pathlib import Path

from . import fine_sito, scritto_di_fretta, situazioni

DATI = Path(__file__).with_name("manuale_dati")
QUANTE = 3          # voci accanto a una domanda scritta
A_VOCE = 2          # a voce una, o due se non si sa quale: la risposta e' corta e deve partire subito
# Le soglie sono misurate su domande scritte da chi aveva visto solo i nomi delle voci, e su 320 frasi di tutti i giorni che usano spesso le stesse
# parole. «Forse»: puo' essere una di quelle, lo decide l'AI svelta (smista.py).
# Con le sole parole (a voce, o quando il servizio del significato non risponde), il 24/12/2026 su nove capitoli e 1.467 domande brevi:
ABBASTANZA = 0.42   # quanto una voce deve somigliare alla domanda (0-1, vedi _punti) se nessuno puo' decidere: 80 giuste su 100, 10 niente, 10 un'altra
SICURE_PAROLE = 0.5 # quando si puo' chiedere: 59 giuste su 100, 2 sbagliate...
FORSE_PAROLE = 0.1  # ...e per le altre quella giusta e' fra le prime otto: 95 su 100 in tutto, 97 coi racconti lunghi
VICINE = 0.72       # le altre voci si aggiungono solo se somigliano quasi quanto la prima
RITROVATA = 0.6     # quanto deve somigliare alle parole che un'AI manderebbe al web una voce a cui la domanda non somigliava; se somigliava gia' basta ABBASTANZA
DISTACCO = 0.1      # se la seconda e' cosi' vicina alla prima le parole non dicono quale: per iscritto sceglie l'AI svelta, a voce si danno tutte e due
# Con le parole e il significato (_insieme), il 23/12/2026 su 296 domande di casa:
PESO_PAROLE = 0.3
SICURA = 0.80       # 222 giuste, 3 sbagliate
FORSE = 0.62
DA_SOLA = 0.73      # se nessuno puo' decidere: 270 giuste, 5 sbagliate
SE_CHIEDE = 0.68    # ...e se la frase chiede qualcosa vanno accanto le prime due, come «forse»: la giusta arriva 69 volte su 100 invece di 58 (24/12/2026)
LE_PRECISE, LE_SUE = 0.05, 0.1   # quanto perde una voce del discorso gia' aperto se non ha le parole nuove (quelle precise, tutte)
IN_DISCORSO = 0.3    # la voce del discorso gia' aperto, quando la domanda dopo da sola non dice di cosa parla
ACCANTO = 0.05      # un'altra voce si aggiunge solo se somiglia quasi quanto la prima
UNA_SOLA = 0.7      # una parola sola in comune su tante dice poco: «vado a dormire che sono cotto» non e' «Dove non usare l'aceto» (marmo cotto)
COMUNE = 0.4        # quanto prova una parola di tutti i giorni («casa», «ore», «prendere») in confronto a una che dice di cosa si parla («caldaia»)
PROVE = 2.0         # con meno di due parole che dicono di cosa si parla i punti scendono: «che ore sono» prendeva la voce degli straordinari
TROPPE_VOCI = 8     # una parola sola che sta in piu' voci di cosi' («whatsapp», «affitto») non dice quale: come una di tutti i giorni («ho sonno»)
NEL_TITOLO = 0.08   # la domanda ha tutto il titolo di una voce: «ho la cistite» prendeva prima il gatto che non fa pipi' (23 sicure giuste in piu' su 3.200)
DA_CONTARE = 80     # le voci con piu' parole della domanda: solo di queste si fanno i punti...
DA_PESARE = 30      # ...e solo delle prime si confronta il significato: piu' capitoli non vogliono dire piu' attesa
IN_FORSE = 5
IN_FORSE_PAROLE = 8   # senza il significato quella giusta puo' stare un po' piu' giu'
AL_MASSIMO = 60     # oltre queste parole e' un testo incollato, non una domanda: si guarda solo l'inizio e la fine

_PAROLA = re.compile(r"[a-z]+|\d+(?:[.,]\d+)?")
_ACCENTI = re.compile(r"[\u0300-\u036f]+")
# Parole che dicono come si chiede, non che cosa.
_VUOTE = frozenset("""
a ad al allo alla ai agli alle anche ancora adesso allora appena avere aver ho hai ha abbiamo avete hanno avevo aveva avevano avuto bene be beh boh c ce che
chi ci ciao co col come con cosa cose cos così cosi cui d da dal dallo dalla dai dagli dalle dammi davvero de del dello della dei degli delle deve devo
devi dobbiamo devono di dimmi dice dico dire dove dovrei dovrebbe dopo due e ed e' era erano essere sei sono siamo siete sia stato stata stati state sta
sto stai stanno fa fai fare faccio facciamo fanno fatto far fammi forse fra già gia gli grazie i il in invece io l la le lei li lo loro lui ma mai
me meglio mi mia mie miei mio mica molto ne nel nello nella nei negli nelle nessun nessuno niente no noi non nostro nostra nulla o oggi ogni oppure ora
per pero però perché perche più piu poco po poi posso può puo puoi possiamo possono potrei potrebbe prima proprio provo quale quali qual qualche qualcosa
qualcuno quando quanta quante quanti quanto quasi quella quelle quelli quello quel quei questa queste questi questo qui rispetto sa so sai sapere se
secondo sempre senza serve servono si sì solo sopra sotto sta su sua sue sul sullo sulla sui sugli sulle suo suoi suppongo te ti tipo tra troppo tu tua
tue tuo tuoi tutta tutte tutti tutto un una uno va vai vado vanno vero verso vi voglio vorrei vuole vuoi voi x cmq nn xke ke vabbe scusa aiuto jack ecco
insomma magari comunque quindi cioe praticamente tanto tanta tanti tante stesso stessa altro altra altri altre buongiorno buonasera salve favore piacere
giusto normale conviene bisogna possibile new spiegami spiega spiegare consigli consiglio consigliami aiutami succede successo capita modo tempo cominciare
domani dopodomani ieri stasera stamattina stanotte periodo mille ah eh oh uh mah ok okay
caso casi capisco capisci capisce capire capito entro fino potere potuto poteva potevo potrò potrà potro potra potranno volere voluto vogliono vogliamo fosse fossero sarà sara sarò saro
sarebbe sarei avrò avro avrà avra avrei avrebbe farlo farla farli farle averlo averla esserci tramite presso proprie propri propria ognuno
all dell nell sull dall coll quest quell altr dov com anch quant tutt qualcos qualcun ciascun neanch nient quand perch senz agl degl dagl negl sugl davver
""".split())
# Parole di tutti i giorni: dicono poco di cosa si parla. Due insieme valgono quasi una parola precisa («lavorare in nero»), una da sola niente.
_COMUNI_SCRITTE = """
andare venire arrivare partire tornare uscire entrare restare rimanere mettere togliere prendere preso lasciare portare dare dato trovare cercare vedere visto guardare sentire ascoltare parlare chiedere
chiesto rispondere risposto chiamare scrivere scritto leggere letto mandare inviare ricevere pensare credere sperare sembrare ricordare dimenticare imparare usare provare prova iniziare continuare
finire smettere aspettare aprire aperto chiudere chiuso comprare vendere pagare costare spendere speso regalare perdere perso vincere vinto cambiare scegliere scelto decidere deciso aiutare funzionare sbagliare
controllare rompere rotto cadere correre camminare dormire svegliare sveglia mangiare bere cucinare lavare pulire giocare vivere morire morto nascere nato crescere amare piacere piaciuto odiare conoscere
incontrare seguire succedere passare salire scendere girare tenere alzare spostare preparare organizzare ripetere spegnere accendere toccare tagliare riuscire bastare mancare preferire permettere mostrare
contare creare disegnare calcolare arrabbiare preoccupare cantare ballare viaggiare studiare lavorare insegnare spedire copiare correggere tradurre riassumere spero penso credo sembra manca basta tocca rimane viene
casa giorno giornata ora ore minuto settimana mese anno volta mattina pomeriggio sera serata notte momento persona gente uomo donna ragazzo ragazza bambino figlio figlia padre madre mamma papà genitore
fratello sorella nonno nonna zio zia amico amica marito moglie famiglia parente capo collega vicino lavoro scuola classe ufficio negozio strada città paese posto mondo vita storia problema parola nome cognome
numero foto film serie libro musica canzone telefono telefonino macchina auto moto soldi euro prezzo acqua cibo pane cane gatto animale testa testo mano mani piede piedi occhio occhi corpo cuore faccia pancia
letto porta finestra tavolo sedia camera stanza cucina bagno giardino sole pioggia piove vento neve mare montagna spiaggia festa regalo gioco partita squadra idea messaggio mail email lettera lista elenco
esempio risposta domanda punto parte fine inizio colore misura pezzo metà lato fila gruppo coppia dottore signora signore ragione motivo fatto senso sogno voglia paura rabbia sonno fame sete noia risultato
notizia bello brutto buono cattivo grande piccolo nuovo vecchio giovane lungo corto alto basso largo stretto caldo freddo veloce lento facile difficile importante vero falso sicuro certo uguale diverso
semplice strano stanco triste felice arrabbiato preoccupato libero pieno vuoto pronto primo prima seconda terzo ultimo unico bianco nero rosso verde giallo blu male mal presto tardi subito spesso insieme
lontano dentro fuori davanti dietro gratis meglio peggio avanti indietro attorno intorno circa quasi assolutamente veramente purtroppo finalmente opzione opinione mezzo mezza
gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre lunedì martedì mercoledì giovedì venerdì sabato domenica
"""
# In una domanda che continua il discorso anche queste valgono poco: si possono chiedere di qualunque cosa («a cosa devo stare attento?», «cosa rischio?»).
_DI_OGNI_COSA = """
attento attenta attenti stare evitare rischio rischi rischiare rischia documento documenti foglio fogli sintomo sintomi costo costi spesa spese durare dura reclamare modulo moduli obbligo obbligatorio
obbligatoria pericolo pericoloso pericolosa garanzia rimborso rimborsano ridanno differenza scadenza scade forza peggiora migliora riprovare bruciare brucia tranquillo grave gravi
"""
# A tagliarle diventano uguali e non c'entrano niente: «testa», «testo» e «testamento», «ferie» e «ferite», «salute» e «sale».
_DIVERSE = {p: chi for riga in """
testament=testamento testamenti; testa=testa teste; testo=testo testi; letto=letto letti; letter=lettera lettere; lettier=lettiera; legge=legge leggi; leggero=leggero leggera leggeri; pasta=pasta;
pasto=pasto pasti; mutuo=mutuo mutui; marito=marito mariti; milano=milano; libia=libia; mora=mora; parete=parete pareti; presenz=presenza presenze; presa=presa prese; salute=salute; sale=sale sali;
salir=salire salita; sanita=sanità sanita; scala=scala scale; sedia=sedia sedie; tasso=tasso tassi; torta=torta torte; visita=visita visite; vite=vite viti; calcare=calcare; calcio=calcio;
cantier=cantiere cantieri; cerchio=cerchio cerchi; copert=coperto coperta coperti coperte; corsa=corsa corse; colpo=colpo colpi; colla=colla colle; collo=collo colli; colazion=colazione;
credit=credito crediti; data=data date; dati=dati; ester=estero estera esteri; estate=estate; estern=esterno esterna esterni esterne; ferie=ferie; ferit=ferita ferite ferito feriti; file=file;
foglio=foglio fogli; formazion=formazione; fornero=fornero; gelato=gelato gelati; granit=granito; influenz=influenza; intero=intero intera interi intere; intern=interno interna interni interne;
invit=invito inviti; linea=linea linee; malatt=malato malata malati malate; marcio=marcio marcia marce; mercat=mercato mercati; metano=metano; neonat=neonato neonata neonati; porta=porta porte;
porto=porto; posto=posto posti; potenz=potenza; premio=premio premi; presto=presto; prestazion=prestazione prestazioni; quartier=quartiere quartieri; rifiut=rifiuto rifiuti rifiuta rifiutare
rifiutato; residuo=residuo residui residua residue; ricevut=ricevuta ricevute; contare=conta contano contare contando; parto=parto parti; partita=partita partite; valut=valuta valute; pavia=pavia;
3=tre; 4=quattro; 5=cinque; 6=sei; 7=sette; 8=otto; 9=nove; 10=dieci; 12=dodici; 15=quindici; 20=venti; 30=trenta; 40=quaranta; 50=cinquanta; 60=sessanta; 100=cento
""".replace("\n", " ").split(";") for chi, elenco in [riga.strip().split("=")] for p in elenco.split()}
_FINALI = re.compile(r"(?:(?:ar|er|ir)(?:si|mi|ti|ci|vi|lo|la|li|le|ne|gli|melo|mela|telo|tela|selo|sela)?|(?:ar|er|ir)e|(?:at|ut|it)[oaie]|[aei]ndo|iamo|ate|ete|ite|ano|ono|"
                     r"av[oaie]|av?ano|ev[oaie]|er[oòaà]|isc[oaie]|iscono|issim[oaie]|enz[ae]|azion[ei]|ament[oi]|iment[oi])$")
# Quanto una domanda dice da sola di cosa parla (_dice): sotto APRE continua il discorso di prima («e se non pago?»), da CAMBIA in su parla d'altro. Su 45 coppie mai viste
# la voce giusta e' sicura 22 volte invece di 15 (altre 14 e' la prima fra le possibili, invece di 6), e una sbagliata 1 invece di 8 (24/12/2026).
APRE, CAMBIA = 2.0, 2.5
_UN_ALTRO = re.compile(r"^\W*(?:senti|un'?altra (?:cosa|domanda)|altra (?:cosa|domanda)|cambi\w+ (?:discorso|argomento)|tutt'altro)\b", re.I)
_NON_DANNI = re.compile(r"\b(?:mi|ti|ci|vi|gli|le|me l[oaie]|glie ?l[oaie]|non) danno\b|\bglie ?(?:l[oaie]|l'|ne)\b", re.I)   # «non mi danno il mutuo»
# «L'ho gia' pagato», «lo butto o lo tengo?»: non dice cosa.
_NON_DICE_COSA = re.compile(r"^\W*(?:(?:lo|la|li|le|ne|ci|me l[oaie]|glie ?l[oaie]|gliene) |l')(?:ho|hai|ha|abbiamo|hanno|devo|dobbiamo|deve|devono|posso|possiamo|pu[oò]'?|voglio|faccio|metto|prendo|butto|tengo|"
                            r"lascio|mando|porto|uso|compro|lavo|pago|mette|vuole|tolgo|chiudo|apro|firmo|spedisco)\b", re.I)
_SALUTA = re.compile(r"\b(?:grazie|perfett\w+|ottim\w+|capito|chiar\w+|va bene|a posto|ciao|notte|sei (?:un genio|grande|forte|brav\w+)|gentil\w+)\b", re.I)
# «e se è di marmo?», «ma quello vecchio?»: si capisce solo con la domanda di prima.
_CONTINUA = re.compile(r"^\W*(?:e|ed|ma|per[oò]|se|anche|pure|quindi|allora|invece|oppure|o|mentre)\b", re.I)
# «Apri whatsapp», «mi leggi le mail?», «ricordami di pagare il bollo»: vuole che Jack lo faccia, e un fatto del manuale accanto lo distrae soltanto.
# Solo l'ordine («blocca lo schermo», «puoi bloccare lo schermo?»): «bloccare un numero su whatsapp» e «mi chiama un call center» sono domande.
# Le voci di un modo di dire («detto»: true) escono solo a chi ne chiede il significato: «sto per gettare la spugna con l'universita'» parla di se',
# «come si cuociono le castagne sul fuoco» delle castagne.
_CHIEDE_UN_DETTO = re.compile(
    r"\b(?:vuol(?:e)? dire|signific\w+|si dice|si usa|si risponde|dirlo|modo (?:di|per) dire|modi di dire|proverbi\w*|dett[oi]|espression\w*|frase|parola|origin\w+|(?:da )?dove (?:viene|vengono|nasce|arriva|si trova|sta scritto)|"
    r"da (?:cosa|che cosa|quale \w+) (?:viene|deriva|nasce)|nasce|deriva|storia|chi (?:era|erano|fu|l'ha|lo dice)|chi e'? (?!che\b)|(?:che )?cos'?e'?|cosa (?:e|era|sono|intend\w+|vole\w+ dire)|che cos\w*|c'? ?entr\w+|spieg\w+|tradu\w+|intend\w+|"
    r"(?:che|in che|quale) senso|differenz\w+|e'? vero che|un'? ?offesa|un complimento|esempi\w*|positivo o negativo|sinonim\w*|contrario di|in (?:inglese|francese|spagnolo|tedesco)|come si (?:traduce|dice|usa|risponde))\b")

_ORDINI = ("apri riapri chiudi avvia riavvia lancia spegni accendi installa disinstalla ricorda sveglia avvisa avverti segna appunta aggiungi chiama telefona",
           "leggi manda invia inoltra elimina cancella svuota copia incolla sposta rinomina stampa scarica aggiorna salva collega scollega connetti pulisci blocca sblocca alza abbassa "
           "attiva disattiva metti togli mostra crea cerca")
_COSE_DEL_PC = (r"(?:e-?mail|mail|posta|messagg\w+|sms|chat|whatsapp|vocal\w+|notific\w+|file|foto|video|pdf|cartell\w+|document\w+|allegat\w+|pagin\w+|cestino|scherm\w+|desktop|"
                r"pc|computer|telefono|disco|cronologia|cache|app|applicazion\w+|programma|gioco|windows|stampante|cuffie|contatt\w+|event\w+|appuntament\w+|calendario|agenda|"
                r"promemoria|svegli[ae]|timer|not[ae]|wi-?fi|bluetooth|volume|audio|luminosita|microfono|webcam|hotspot|modalita|luc[ei]|riscaldamento|termosifon\w+|tv|tele|"
                r"musica|canzon\w+|brano|playlist|posizione)\b")


def _ordini(verbi: str, dopo: str) -> str:
    v = verbi.split()
    a_chi = r"(?:mi|ti|ci|gli|le|lo|la|li|melo|mela|glielo|gliela)?\b"
    return (rf"(?:(?:{'|'.join(v)}){a_chi}|(?:mi|me l[oa]|ce l[oa])\W+(?:{'|'.join(x[:-1] for x in v)})(?:h?i)?\b|"
            rf"(?:puoi|potresti|riesci a)\W+(?:{'|'.join(x[:-1] for x in v)})[aei]r(?:e|{a_chi})){dopo}")


_COMANDO = re.compile(
    r"^\W*(?:(?:ok|okay|ehi|hey|senti|ciao|jack|allora|adesso|ora|dai|poi|e|per favore|per piacere)\W+)*(?:"
    + _ordini(_ORDINI[0], r"(?! (?:sempre|ogni|spesso|un numero|(?:una |la |un |il )?(?:partita iva|conto|pratica)|(?:il |i |un'|l'|un )?(?:1|soccors|ambulanz|carabinier|polizia|pediatr)))") + "|"
    + _ordini(_ORDINI[1], r"(?! d(?:i|el\w*)\b)\W+(?:\w+\W+){0,3}?" + _COSE_DEL_PC) + "|"
    r"(?:mi )?fa(?:i|mmi)\W+(?:un[oa]? |lo )?(?:screen\w*|schermat\w+|vedere (?:lo schermo|il desktop|la schermata))|(?:guarda|vedi) (?:lo schermo|il desktop)|"
    r"(?:mi )?met(?:ti|timi) (?:in pausa|un po' di)\b|(?:vai|entra) (?:su|sul|sulla|sull'|in|nel|nella)\b)", re.I)
# ...ma non se intanto chiede qualcosa, o vuole un testo dove quei fatti servono («manda una mail al padrone di casa per disdire l'affitto»).
_NON_SOLO_FARE = re.compile(r"\b(?:come|perche|quant[oaie]|quando|quale|quali|conviene|devo|dovrei|posso|serve|servono|problema|non (?!lett)|disd\w+|reclam\w+|contest\w+|diffid\w+|"
                            r"reced\w+|recess\w+|rimbors\w+|dimission\w+|sollecit\w+|ricors\w+|licenzi\w+)", re.I)
_indice: "_Indice | None" = None
_in_lettura = False


def _senza_accenti(testo: str) -> str:
    return _ACCENTI.sub("", unicodedata.normalize("NFD", testo.lower()))


@lru_cache(maxsize=16384)  # leggere quindici capitoli vuol dire passare di qui centomila volte, quasi sempre con le stesse parole
def radice(parola: str) -> str:
    """«macchie», «macchiato», «macchia» -> la stessa cosa. Semplice apposta: basta che sia la stessa per la domanda e per le voci."""
    if parola in _DIVERSE:
        return sys.intern(_DIVERSE[parola])
    if len(parola) <= 3 or parola[0].isdigit():
        return sys.intern(parola)
    corta = _FINALI.sub("", parola)
    corta = corta if len(corta) >= 3 else parola
    senza = re.sub(r"[aeiou]{1,2}$", "", corta) or corta
    senza = senza[:-1] if len(senza) > 3 and senza[-1] == "h" else senza  # banche, larghe
    return sys.intern((senza if len(senza) >= 2 else corta)[:9])


def e_un_comando(domanda: str) -> bool:
    """Chiede solo di fare qualcosa col PC, col telefono o con l'agenda."""
    piatta = _senza_accenti(fine_sito.senza(domanda)).replace("’", "'")
    return len(piatta.split()) <= 14 and _COMANDO.match(piatta) is not None and not _NON_SOLO_FARE.search(piatta)


def parole(testo: str) -> list[str]:
    return [radice(p) for p in _PAROLA.findall(_senza_accenti(testo)) if p not in _VUOTE and (len(p) > 1 or p.isdigit())]


def _in_fila(testo: str) -> tuple[tuple[str, str], ...]:
    """Le parole piene nel loro ordine, ognuna con le sue prime lettere: «foto cancellate» non e' «cancellare foto», «forare» non e' «for»."""
    return tuple(dict.fromkeys((radice(p), p[:4]) for p in _PAROLA.findall(_senza_accenti(testo)) if p not in _VUOTE and (len(p) > 1 or p.isdigit())))


_COMUNI = frozenset(map(radice, _senza_accenti(_COMUNI_SCRITTE).split()))
_GENERICHE = _COMUNI | frozenset(map(radice, _DI_OGNI_COSA.split()))


def _prova(p: str, nelle_chiavi: bool) -> float:
    """Quanto una parola trovata dice che si parla proprio di questa voce. Un numero quasi niente, ma 730 e 104 sono nomi."""
    if p[0].isdigit():
        return 1.0 if len(p) >= 3 and p.isdigit() and not p.endswith(("00", "50")) and not p.startswith(("19", "20")) else 0.25
    return (COMUNE if p in _COMUNI else 1.0) * (1.0 if nelle_chiavi else 0.5)


# Un file .significati: per ogni voce la sua impronta (nome e modi di chiederla), la lunghezza del vettore e i suoi 1024 numeri fra -127 e 127.
_TESTA = struct.Struct("<8sf")
NUMERI = 1024


def impronta(voce: dict) -> bytes:
    return hashlib.sha1("\n".join((voce["nome"], *voce["chiede"])).encode("utf-8")).digest()[:8]


def scrivi_significati(f: Path, voci: dict[bytes, list[float]]) -> None:
    dati = bytearray()
    for chi, v in voci.items():
        massimo = max(map(abs, v)) or 1.0
        piccolo = array("b", (round(x / massimo * 127) for x in v))
        dati += _TESTA.pack(chi, math.sqrt(sum(x * x for x in piccolo)) or 1.0) + piccolo.tobytes()
    f.write_bytes(bytes(dati))


def leggi_significati(f: Path) -> dict[bytes, tuple[float, array]]:
    try:
        dati = f.read_bytes()
    except OSError:
        return {}
    fuori, passo = {}, _TESTA.size + NUMERI
    for i in range(0, len(dati) - passo + 1, passo):
        chi, lungo = _TESTA.unpack_from(dati, i)
        fuori[chi] = (lungo, array("b", dati[i + _TESTA.size:i + passo]))
    return fuori


def _piatta(testo: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", _senza_accenti(testo)))


_SI_FA = re.compile(r"\bcome (?:si fanno|si fa|faccio(?: a fare)?|fai|fa|posso fare|si puo fare|devo fare|si prepara|preparo|preparare)\b")
_PRIMA_DI_CHIEDERE = re.compile(r"(?:(?:jack|ciao|ehi|ehy|hey|raga|ragazzi|senti|scusa|scusami|allora|buongiorno|buonasera|salve|una domanda|ti chiedo|volevo (?:sapere|chiederti)|vorrei sapere|mi (?:sapresti|sai|puoi) (?:dire|spiegare)|sai|dimmi|ma|per favore|aiuto|praticamente) )+(?=\w+ \w)")


def _tale(testo: str) -> str:
    """«Raga, come si fa la besciamella?» e «come fare la besciamella» sono la stessa domanda."""
    t = _PRIMA_DI_CHIEDERE.sub("", _piatta(testo) + " ", count=1) if testo else ""
    return " ".join(x for x in _SI_FA.sub("come fare", t).split() if x not in _ARTICOLI)


_ARTICOLI = frozenset("il lo la i gli le l un uno una".split())


class _Indice:
    """Le voci di tutti gli argomenti, pronte da cercare. Si legge una volta sola, alla prima domanda."""

    def __init__(self, cartella: Path = DATI):
        self.voci: list[tuple[str, dict]] = []
        self.chiavi: list[list[frozenset]] = []   # di ogni voce: il nome e ogni modo di chiederla
        self.testi: list[frozenset] = []
        self.significati: list[tuple[float, array] | None] = []
        self.tali_e_quali: dict[str, set[int]] = {}
        self.alla_lettera: dict[str, set[int]] = {}   # ogni modo di chiederla, parola per parola
        come: dict[frozenset, list[tuple[int, str]]] = {}
        self.conosciute: dict[str, int] = Counter()   # le parole dei titoli e dei modi di chiedere, per raddrizzare «ho la febre» (scritto_di_fretta.py)
        self.detti: set[str] = set()   # i modi di dire scritti e basta
        self.vuole: dict[int, frozenset] = {}   # voci che escono solo se la domanda ha almeno una di queste parole
        for f in sorted(cartella.glob("*.json")):
            try:
                voci = json.loads(f.read_text("utf-8"))
            except (OSError, ValueError) as exc:
                print(f"[manuale] {f.name} non si legge: {exc}", file=sys.stderr)
                continue
            significati = leggi_significati(f.with_suffix(".significati"))
            for v in voci:
                self.voci.append((f.stem, v))
                if vuole := v.pop("vuole", ()):
                    self.vuole[len(self.voci) - 1] = frozenset(r for x in vuole for r in parole(x))
                if v.get("detto"):
                    self.detti.update(_senza_accenti(x).strip(" ?!.") for x in (v["nome"], *v["chiede"]))
                self.significati.append(significati.get(impronta(v)))
                anche = v.pop("anche", ())
                self.chiavi.append(list(dict.fromkeys(k for t in (v["nome"], *v["chiede"], *anche) if (k := frozenset(parole(t))))))
                self.conosciute.update(x for t in (v["nome"], *v["chiede"], *anche) for x in re.findall(r"[a-z]{4,}", _senza_accenti(t)))
                if not v.get("detto"):
                    for t in (*v["chiede"], *anche):
                        self.alla_lettera.setdefault(_piatta(t), set()).add(len(self.voci) - 1)
                for t in (*v["chiede"], *anche):   # «come fare uno screenshot»: una parola piena sola, conta la frase tale e quale
                    if len(k := frozenset(parole(t))) > 1:
                        come.setdefault(k, []).append((len(self.voci) - 1, t))
                    elif k and (len(_piatta(t).split()) > 2 or _piatta(t).startswith(("come ", "perche "))):   # «come licenziarsi», «perché sogniamo»
                        self.tali_e_quali.setdefault(_tale(t), set()).add(len(self.voci) - 1)
                self.testi.append(frozenset(parole(v["sapere"] + " " + v.get("mai", ""))))
        self.senza_doppie = scritto_di_fretta.doppie(self.conosciute)
        self.dove: dict[str, list[int]] = {}
        conta: Counter = Counter()
        for n, chiavi in enumerate(self.chiavi):
            tutte = frozenset().union(*chiavi) if chiavi else frozenset()
            for p in tutte:
                self.dove.setdefault(p, []).append(n)
            conta.update(tutte | self.testi[n])
        quante = max(1, len(self.voci))
        self.raro = {p: math.log(1 + quante / c) for p, c in conta.items()}
        self.mai_vista = math.log(1 + quante)
        self.tutte = [frozenset().union(*chiavi) for chiavi in self.chiavi]
        self.pesi = [[sum(map(self.peso, sorted(k))) for k in chiavi] for chiavi in self.chiavi]
        self.titoli = [self._titolo(v["nome"]) for _, v in self.voci]
        self.capi: tuple[dict[tuple, set[int]], dict[tuple, set[int]]] = ({}, {})   # il titolo prima dei due punti; lo stesso senza l'ultima parola piena
        for n, (capitolo, v) in enumerate(self.voci):
            capo = re.split(r"[:(,;]", v["nome"])[0]
            if v.get("detto") or not (piene := _in_fila(capo)):
                continue
            self.capi[0].setdefault(piene, set()).add(n)
            # «ragù» e' quello alla bolognese; «stipendio» non e' quello in malattia: una parola sola non basta fuori dalla cucina
            if len(piene) > (1 if capitolo == "cucina" else 2) and not re.search(r"(?i)\b(?:non|senza|niente|dopo)\b", capo):
                self.capi[1].setdefault(piene[:-1], set()).add(n)
        self.uguali: dict[frozenset, set[int]] = {}   # un modo di chiederla, con almeno due parole → le voci che ce l'hanno scritto
        for n, chiavi in enumerate(self.chiavi):
            for k in chiavi:
                if len(k) > 1:
                    self.uguali.setdefault(k, set()).add(n)
        # «il coltello non taglia» e «mi sono tagliato col coltello»: le stesse parole piene, due cose diverse. Si tengono le frasi intere.
        self.come = {k: [(n, frozenset(_piatta(t).split())) for n, t in come.get(k, ())] for k, v in self.uguali.items() if len(v) > 1}

    def _titolo(self, nome: str) -> list[frozenset]:
        """Di cosa parla la voce secondo il suo titolo: «Scheggia o spina: come toglierla» parla di schegge e di spine. Una parola sola conta se non e' di tutti i giorni."""
        pezzi = (frozenset(parole(x)) for x in re.split(r",| o | e | oppure ", re.split(r"[:(]", nome)[0]))
        return [x for x in pezzi if len(x) > 1 or x and not x & _COMUNI and len(self.dove.get(next(iter(x)), ())) <= TROPPE_VOCI]

    def peso(self, p: str) -> float:
        return self.raro.get(p, self.mai_vista)


def _carica() -> _Indice:
    global _indice
    if _indice is None:
        _indice = _Indice()
    return _indice


def prepara() -> None:
    """All'avvio, in un thread: sul server leggere tutti i capitoli puo' prendere qualche secondo. Chi scrive intanto riceve la risposta senza
    manuale, invece di aspettare."""
    global _in_lettura
    _in_lettura = True
    try:
        _carica()
    finally:
        _in_lettura = False


def parole_piene(testo: str) -> list[str]:
    """Le radici delle parole che dicono di che cosa si parla (senza «come», «posso», «mio»…)."""
    return _da_guardare(testo)


def quanto_dicono(alcune: str, domanda: str) -> float:
    """Quanta parte di una domanda sta in queste parole, da 0 a 1: quelle rare contano di piu'. 1 se non si puo' dire."""
    if _in_lettura and _indice is None or not (sue := set(_da_guardare(domanda))):
        return 1.0
    ind, dette = _carica(), set(_da_guardare(alcune))
    return sum(ind.peso(p) for p in sue & dette) / (sum(ind.peso(p) for p in sue) or 1.0)


def _da_guardare(domanda: str) -> list[str]:
    tutte = parole(domanda)
    return tutte if len(tutte) <= AL_MASSIMO else tutte[:AL_MASSIMO // 2] + tutte[-AL_MASSIMO // 2:]


def _punti(ind: _Indice, n: int, chieste: dict[str, float], somma: float) -> float:
    """Da 0 a 1: quanta parte della domanda (le parole rare contano di piu') sta nella voce, e quanto somiglia a uno dei modi di chiederla."""
    tutte, testi = ind.tutte[n], ind.testi[n]
    nella_voce = sum(peso * (1.0 if p in tutte else 0.35 if p in testi else 0.0) for p, peso in chieste.items())
    trovate = [p for p in chieste if p in tutte or p in testi]
    vere = [p for p in trovate if _prova(p, True) > 0.25]   # «saremo in 12, quante uova compro?»: il 12 non e' una parola in comune (24/12/2026: usciva la scheda dei vaccini)
    quanto = UNA_SOLA if len(chieste) > 1 and len(vere) < 2 else 1.0
    migliore, presenti = 0.0, [(p, peso) for p, peso in chieste.items() if p in tutte]
    for chiave, sua in zip(ind.chiavi[n], ind.pesi[n]):
        comuni = sum(peso for p, peso in presenti if p in chiave)
        if comuni:
            migliore = max(migliore, comuni / (sua + 0.5 * (somma - comuni)))
    prove = sum(_prova(p, p in tutte) for p in trovate)
    if prove < PROVE and (len(presenti) < 2 or migliore < 0.75):  # chi l'ha detto quasi con le stesse parole non deve provare altro
        quanto = min(quanto, 0.4 + 0.5 * prove / PROVE)
    if len(trovate) == 1 and (trovate[0] in _COMUNI or len(ind.dove.get(trovate[0], ())) > TROPPE_VOCI):
        quanto = min(quanto, 0.4)
    nel_titolo = NEL_TITOLO if any(x <= chieste.keys() for x in ind.titoli[n]) else 0.0
    return min(1.0, quanto * (0.5 * nella_voce / somma + 0.5 * min(1.0, migliore)) + nel_titolo)


def _insieme(ind: _Indice, n: int, parole_uguali: float, vettore) -> float:
    """Il significato della domanda e della voce (coseno), piu' un po' delle parole uguali."""
    if not (suo := ind.significati[n]):
        return _solo_parole(parole_uguali)   # voce cambiata dopo l'ultima volta che si sono fatti i significati
    return sum(map(mul, vettore, suo[1])) / suo[0] + PESO_PAROLE * parole_uguali


def _pesa(domanda: str) -> list[tuple[float, int]]:
    """Le voci che hanno parole in comune con la domanda, coi punti delle sole parole, dalla piu' vicina."""
    return _conta(_da_guardare(domanda or ""), (), _un_detto(domanda or ""))


def _un_detto(domanda: str) -> bool:
    """Chiede di un modo di dire? O lo scrive e basta, com'e' nel titolo o in un modo di chiederla («carpe diem», «chiodo scaccia chiodo»)."""
    piatta = " ".join(_senza_accenti(domanda).split()).strip(" ?!.")
    return bool(_CHIEDE_UN_DETTO.search(piatta)) or piatta in _carica().detti


def _conta(sue, di_prima, detti: bool = True) -> list[tuple[float, int]]:
    ind = _carica()
    chieste: dict[str, float] = {p: ind.peso(p) for p in sue}
    for p in di_prima:
        chieste.setdefault(p, 0.4 * ind.peso(p))
    somma = sum(chieste.values())
    if not somma or not ind.voci:
        return []
    candidate: dict[int, float] = {}
    for p, peso in chieste.items():
        for n in ind.dove.get(p, ()):
            candidate[n] = candidate.get(n, 0.0) + peso
    oggi = date.today().isoformat()
    for n in [n for n in ind.vuole.keys() & candidate.keys() if not ind.vuole[n] & chieste.keys()]:
        del candidate[n]
    return sorted(((_punti(ind, n, chieste, somma), n) for n in heapq.nlargest(DA_CONTARE, candidate, key=candidate.get)
                   if ind.voci[n][1].get("fino", "9999") >= oggi and (detti or not ind.voci[n][1].get("detto"))), reverse=True)


def _col_significato(pesate: list[tuple[float, int]], vettore) -> list[tuple[float, int]]:
    ind = _carica()
    return sorted(((_insieme(ind, n, p, vettore), n) for p, n in pesate[:DA_PESARE]), reverse=True)


def _voci(pesate) -> list[tuple[float, str, dict]]:
    return [(p, *_carica().voci[n]) for p, n in pesate]


def _ne_parla(n: int, domanda: str) -> bool:
    """La voce ha almeno meta' delle parole di questa domanda: se no l'hanno trovata quelle del messaggio di prima."""
    ind = _carica()
    sue = {p: ind.peso(p) for p in _da_guardare(domanda)}
    return bool(sue) and sum(peso for p, peso in sue.items() if p in ind.tutte[n] or p in ind.testi[n]) >= 0.5 * sum(sue.values())


def _bastano(pesate: list[tuple[float, int]], domanda: str, quante: int) -> list[tuple[float, str, dict]]:
    """Con le sole parole: quelle abbastanza vicine."""
    return _voci(t for t in pesate[:quante] if t[0] >= max(ABBASTANZA, VICINE * pesate[0][0]) and _ne_parla(t[1], domanda))


def _sicure(pesate: list[tuple[float, int]], quante: int) -> list[tuple[float, str, dict]]:
    """Con le parole e il significato."""
    return _voci(t for t in pesate[:quante] if t[0] >= SICURA and t[0] >= pesate[0][0] - ACCANTO)


def trova(domanda: str, quante: int = QUANTE, tutte: bool = False, vettore=None) -> list[tuple[float, str, dict]]:
    """[(punti, argomento, voce)] dalla piu' vicina. tutte: anche quelle che non bastano (per guardarle a mano). vettore: il significato della domanda
    (memoria_semantica), se c'e'; i punti allora sono quelli di _insieme."""
    pesate = _pesa(domanda)
    if vettore is not None and len(vettore) == NUMERI:
        pesate = _col_significato(pesate, vettore)
        return _voci(pesate[:quante]) if tutte else _sicure(pesate, quante)
    return _voci(pesate[:quante]) if tutte else _bastano(pesate, domanda, quante)


def _solo_parole(punti: float) -> float:
    """I punti delle sole parole sulla scala di _insieme."""
    return 0.5 + 0.6 * punti


def _sue(domanda: str) -> list[str]:
    return list(dict.fromkeys(_da_guardare(_NON_DANNI.sub(" ", domanda))))


def _dice(domanda: str) -> tuple[float, list[tuple[float, int]], list[str]]:
    """Quanto dice da sola di cosa parla: 1 per ogni parola precisa, meno per quelle che si possono dire di tutto, uno in meno se comincia con «e», «ma», «lo»; di piu' se
    trova bene una voce, lontana dalle altre. Con le voci che trova da sola e le sue parole precise."""
    ind, sue = _carica(), _sue(domanda)
    continua = bool(_CONTINUA.match(domanda))
    precise = [p for p in sue if p not in _GENERICHE and not p[0].isdigit()]
    quanto = sum(0.25 if p[0].isdigit() else COMUNE if p in _GENERICHE else 1.0 for p in sue) - (1.0 if continua or _NON_DICE_COSA.match(domanda) else 0.0)
    da_sola = _conta(sue, (), _un_detto(domanda))
    if (precise or len(sue) > 3) and da_sola and da_sola[0][0] >= ABBASTANZA:
        quanto += 2 * max(0.0, da_sola[0][0] - 0.5) + 2 * (da_sola[0][0] - da_sola[1][0] if len(da_sola) > 1 else 0.5)
        if not continua and any(x <= set(sue) for x in ind.titoli[da_sola[0][1]]):
            quanto += 1.5
    return quanto, da_sola, precise


def _il_discorso(history) -> list[str]:
    """I messaggi dell'utente da quello che ha aperto il discorso: «e se non pago?» dopo «e quelli al piano terra?» parla ancora dell'ascensore."""
    suoi = [m["content"] for m in history or () if m.get("role") == "user" and isinstance(m.get("content"), str)][-4:]
    return next((suoi[i:] for i in range(len(suoi) - 1, 0, -1) if _dice(suoi[i])[0] >= APRE), suoi)


def _quanto_ne_dice(ind: _Indice, n: int, sue: list[str]) -> float:
    pesi = {p: ind.peso(p) for p in sue}
    return sum(peso for p, peso in pesi.items() if p in ind.tutte[n] or p in ind.testi[n]) / sum(pesi.values()) if pesi else 1.0


def _continuando(domanda: str, history, vocale: bool) -> tuple[list[dict], list[tuple[float, dict]]] | None:
    """Le voci per chi continua il discorso di prima. None se la domanda si capisce da sola: allora conta solo quella."""
    filo = [] if _UN_ALTRO.match(domanda) else _il_discorso(history)
    if not filo or not (_da_guardare(domanda) or "?" in domanda or _CONTINUA.match(domanda)):
        return None
    ind, sue = _carica(), _sue(domanda)
    quanto, da_sola, precise = _dice(domanda)
    if (precise or len(sue) > 3) and quanto >= CAMBIA:
        return None
    if _SALUTA.search(domanda) and "?" not in domanda:
        return [], []
    punti = lambda p, n: p - LE_PRECISE * (1 - _quanto_ne_dice(ind, n, precise)) - LE_SUE * (1 - _quanto_ne_dice(ind, n, sue))
    aperto = sorted(((punti(p, n), n) for p, n in _conta(_da_guardare(filo[0]), [p for f in filo[1:] for p in _da_guardare(f)], _un_detto(filo[0]))[:12]), reverse=True)
    if (successo := _per_nome(situazioni.schede(f"{filo[0]} {domanda}")[:1])):   # «e se me lo spediscono rotto?», dopo «lo posso rendere?»
        aperto = [(1.0, successo[0]), *(x for x in aperto if x[1] != successo[0])]
    prima = [x for x in aperto if x[0] >= IN_DISCORSO][:QUANTE]
    ora = [x for x in da_sola[:2] if x[0] >= ABBASTANZA and any(p in ind.tutte[x[1]] for p in precise)]
    if not prima:
        return None if quanto >= APRE else ([], [] if vocale else [(max(FORSE, SE_CHIEDE - 0.02 * i), v) for i, (_, _, v) in enumerate(_voci(da_sola[:IN_FORSE])) if da_sola[i][0] >= FORSE_PAROLE])
    davanti = quanto >= APRE
    due = [n for _, n in (ora[:1] + prima[:1] if davanti else prima[:1] + ora[:1])]
    netta = len(prima) < 2 or prima[0][0] - prima[1][0] >= DISTACCO
    ne_dice = _quanto_ne_dice(ind, prima[0][1], precise) >= 0.5   # o non c'e' niente di preciso: «quando mi devo preoccupare?»
    if vocale and sum(p not in ind.tutte[prima[0][1]] and p not in ind.testi[prima[0][1]] for p in precise) > 1:   # «e per rinnovare la patente?»
        due = [n for _, n in ora[:1]]
    if vocale or netta and prima[0][0] >= ABBASTANZA and ne_dice:
        return [ind.voci[n][1] for n in dict.fromkeys(due)], []
    forse = [n for _, n in (ora + prima if davanti else prima[:2] + ora + prima[2:])] + [n for p, n in da_sola[:3] if p >= FORSE_PAROLE]
    # Se nessuno puo' decidere, la voce di prima vale solo quando le parole nuove ci stanno: «ma chi ha vinto ieri il Lecce?» parla d'altro.
    return [], [(max(FORSE, (DA_SOLA if ne_dice or davanti and ora else SE_CHIEDE) - 0.02 * i), ind.voci[n][1]) for i, n in enumerate(dict.fromkeys(forse))][:IN_FORSE_PAROLE]


# «Il sollecito alla ditta Meccanica Brambilla, io sono Aldo Verdi»: i nomi non dicono di che cosa parla, e «meccanica» portava la scheda del meccanico (24/12/2026).
_NOME = r"[A-ZÀ-Ý][a-zà-ÿ][\w'’&-]{0,30}"
_DI_CHI = re.compile(rf"\b((?i:cliente|fornitore|ditta|impresa|societ[àa]|azienda|negozio|studio|signora?|sig\.(?:ra)?|dott\.(?:ssa)?|mi chiamo|nome|a nome di|firma(?:t[oa])?|destinatario|mittente|intestat[oa] a)):? "
                     rf"{_NOME}(?: (?:di |del |della |e |& )?{_NOME}){{0,3}}|\b((?i:sono)) {_NOME}(?: {_NOME}){{1,2}}")


def _alla_lettera(domanda: str, history) -> list[dict]:
    """La domanda e' scritta parola per parola in una scheda sola: e' quella, prima di ogni altra regola. «Sento poco» finiva nella solitudine e
    «mi sono scottato la lingua» nella pelle (2/1/2027). A discorso iniziato due parole corte possono parlare d'altro: li' non vale."""
    if len(domanda) > 200:
        return []
    ind = _carica()
    quali = ind.alla_lettera.get(_piatta(domanda), ())
    if len(quali) != 1 or history and len(frozenset(parole(domanda))) < 2:
        return []
    n = next(iter(quali))
    v = ind.voci[n][1]
    return [v] if v.get("fino", "9999") >= date.today().isoformat() else []


def _la_stessa(domanda: str) -> list[dict]:
    """La domanda ha proprio le parole di un modo di chiederla scritto in una voce sola, o in due gemelle: sono quelle. Restava fra le «forse» quando ne aveva una simile accanto (30/12/2026)."""
    ind, sue = _carica(), frozenset(parole(domanda))
    quali = len(sue) > 1 and ind.uguali.get(sue) or (ind.tali_e_quali.get(_tale(domanda), ()) if sue and len(domanda) <= 200 else ())
    if not 0 < len(quali) <= QUANTE:
        return []
    if len(quali) > 1 and (frasi := ind.come.get(sue)):
        dette = frozenset(_piatta(domanda).split())
        simili = [(len(dette & f) / len(dette | f), n) for n, f in frasi]
        quali = {n for p, n in simili if p >= max(simili)[0]}
    oggi, e_un_detto = date.today().isoformat(), _un_detto(domanda)
    buone = [v for n in sorted(quali) if _c_entra(n, domanda) and not (n in ind.vuole and not ind.vuole[n] & sue)
             and (v := ind.voci[n][1]).get("fino", "9999") >= oggi and (not v.get("detto") or e_un_detto)]
    return buone if len(buone) == len(quali) or len(quali) == 1 else []


_NIENT_ALTRO = frozenset("il lo la i gli le l un uno una di del della dei delle a al alla in casa come si fa fanno fare fatto fatta fatti fatte ricetta ricette riassunto "
                         "spiegazione spiegato spiegata semplice breve cos cosa che e sono".split())


# la parola di un titolo lungo che da sola non dice niente
_DA_SOLA_NO = frozenset("piatto piatti olio impasto insalata menu analisi crema brutto pane acqua carne pesce".split())


def _stessa_parola(dette: list[str], titolo: str) -> bool:
    """Una parola sola deve essere proprio quella, al piu' al plurale: «la peste» non e' il pesto (1/1/2027)."""
    del_titolo = _PAROLA.findall(_senza_accenti(titolo))
    for p in dette:
        if p not in _NIENT_ALTRO and p not in _DA_SOLA_NO and any(p == t or p[:-1] == t[:-1] and {p[-1], t[-1]} in ({"o", "i"}, {"a", "e"}, {"e", "i"}) for t in del_titolo):
            return True
    return False


def _il_titolo(domanda: str) -> list[dict]:
    """«pesto», «la cellula», «prima guerra mondiale riassunto»: poche parole, e sono proprio il titolo di una scheda sola. Restavano fra le «forse» perche'
    quelle parole stanno anche altrove (la cipolla del ragu' fa male al cane) (1/1/2027)."""
    dette = _PAROLA.findall(_senza_accenti(domanda))
    if not 0 < len(dette) <= 8:
        return []
    sue = _in_fila(" ".join(p for p in dette if p not in _NIENT_ALTRO))
    if not sue or _GENERICHE.issuperset(x[0] for x in sue) or sum(p not in _NIENT_ALTRO for p in dette) > len(sue):   # «quanto», «perche'», «con»: chiede una cosa precisa
        return []
    ind, oggi = _carica(), date.today().isoformat()
    for capi in ind.capi:
        # una parola sola basta per un piatto o per una materia; «whatsapp», «albero», «doccia» non dicono che cosa si vuole sapere
        buone = [n for n in capi.get(sue, ()) if ind.voci[n][1].get("fino", "9999") >= oggi]
        uguale = len(dette) > 1 and any(_PAROLA.findall(_senza_accenti(re.split("[:(,;]", ind.voci[n][1]["nome"])[0])) == dette for n in buone)   # «sono stressato»
        if buone and len(sue) == 1 and not uguale and any(ind.voci[n][0] not in ("cucina", "scuola", "cultura") or not _stessa_parola(dette, ind.voci[n][1]["nome"]) for n in buone):
            return []
        if buone:
            return [ind.voci[buone[0]][1]] if len(buone) == 1 and not (buone[0] in ind.vuole and not ind.vuole[buone[0]] & {x[0] for x in sue}) else []
    return []


# «Programmami 3 giorni a Lisbona a fine aprile, budget basso»: il mese e il budget facevano restare la scheda fra le «forse», e l'AI mandava su un ascensore fermo (1/1/2027).
_UN_GIRO = re.compile(r"(?=.*\b(?:programm\w*|organizz\w+|pianific\w+|itinerari\w*|prepar\w+|piano|giro|tour|cosa (?:vedere|visitare|fare|vedo|visito|faccio)|vorrei visitare|consigli\w*)\b)(?=.*\b(?:giorn\w+|week ?-?end|fine settimana|ponte|nott[ei])\b)")
_ALTRO_CHE_UN_GIRO = re.compile(r"\b(?:vol[oi]|tren[oi]|hotel|albergh?[oi]|affitt\w+|lavor\w+|ospedal\w*|mult\w+|traslo\w+|concors\w+|mete[o]|che tempo|congress\w*|riunion\w*|matrimoni\w*|univers\w+|e poi|valigia|storia)\b")


def _il_viaggio(domanda: str) -> list[dict]:
    t = _senza_accenti(domanda)
    if len(t) > 300 or not _UN_GIRO.search(t) or _ALTRO_CHE_UN_GIRO.search(t):
        return []
    oggi = date.today().isoformat()
    trovate = [v for _, v in _carica().voci if v["nome"].endswith("giorni: itinerario") or v["nome"].endswith("giorno: itinerario") if v.get("fino", "9999") >= oggi
               if re.search(rf"\b(?:a|ad|in|per|di|su) {re.escape(_senza_accenti(re.split(' in (?:un|due|tre|cinque)', v['nome'])[0]))}\b", t)]
    return trovate if len(trovate) == 1 else []


def _senza_nomi(domanda: str) -> str:
    return _DI_CHI.sub(lambda m: m[1] or m[2], domanda)


# «Si scrive qual è o qual'è?»: sono tutte parole vuote, e restava «domani ha il dettato». La scheda si prende per nome (24/12/2026).
_SI_SCRIVE = re.compile(r"(?i)\b(?:si scriv\w+|si dice|scrivo|scrivere|giusto|corretto|sbagliato)\b")
_CHE_SEGNO = ((re.compile(r"(?i)\bqual ?['’]? ?(?:è|e['’])|\bun ?['’]? ?po['’ò]|\bun ?['’]? ?altr[oa]\b|\bbuon ?['’]? ?(?:anno|idea)\b"), "Apostrofo: un'amica, qual è, un po'"),
              (re.compile(r"(?i)\bperch[éè] o perch[éè]|\bs[éèe] stess[oaie]\b|\b(d|l|s|n|qu|f|st|t)[aàiìeéèoò]['’]? o \1[aàiìeéèoò](?!\w)"), "Accenti: parole che lo vogliono e parole che no"),
              (re.compile(r"(?i)\b(?:ho|o) o (?:ho|o)\b|\b(?:ha|a) o (?:ha|a)\b|\bh?anno o h?anno\b|\bh?ai o h?ai\b"), "Ho o o, ha o a, cu, qu e cqu: l'ortografia delle elementari"))


def _come_si_scrive(domanda: str) -> list[dict]:
    if not _SI_SCRIVE.search(domanda):
        return []
    return [v for cerca, nome in _CHE_SEGNO if cerca.search(domanda) and (v := voce(nome))][:2]


# Le schede per chi ha comprato una cosa o e' in affitto si prendono per nome (situazioni.py); se le parole ne hanno trovata una piu' precisa («Materasso comprato online: si può rendere?») va prima.
_DI_DIRITTI = re.compile(r"(?i)\brender|\breso\b|garanzia|rimbors|difett|\busat[oaie]\b|\bpacco\b|consegn|mai arrivat")


# Dove sbagliare fa danno (un volo perso, la disoccupazione persa, il conto svuotato) la scheda si prende per nome: a parole restava fra le «forse», o ne arrivava un'altra che
# parlava di licenziamenti o di viaggi e non diceva quello che serviva (30/12/2026).
_DA_NON_SBAGLIARE = tuple((re.compile(rf"(?is){cerca}"), nomi) for cerca, nomi in (
    (r"\b(?:carta|documento) (?:d[i ]?['’ ]?identit[àa]['’]?)[^.!?]{0,30}\b(?:di carta|cartace\w+)|\bidentit[àa]['’]? (?:di carta|cartace\w+)", ("Carta d'identità di carta: fino a quando vale",)),
    (r"(?=.*\b(?:naspi|disoccupazione)\b)(?=.*\b(?:entro (?:quando|che|quant\w+|il|quale)|quanti giorni|quanto tempo ho|che giorno|scadenza|ultimo giorno|al massimo|in ritardo)\b)(?=.*\b(?:domanda|chied\w+|richied\w+|far\w*|present\w+)\b)",
     ("NASpI: domanda entro 68 giorni e da quando parte",)),
    (r"(?=.*\bpassaggio di propriet[àa])(?=.*\b(?:quant[io] (?:tempo|giorni)|entro (?:quando|quanto|quanti|che)|ho (?:appena )?comprat\w+)\b)(?!.*\b(?:casa|terreno|vendut\w+|non (?:ha|hanno) fatto)\b)", ("Passaggio di proprietà dell'auto",)),
    (r"\bvisita fiscale\b|\bfasce (?:orarie )?di reperibilit|\b(?:a )?che ora passa (?:il medico|la visita)|(?=.*\b(?:in|la|sono) malattia\b)(?=.*\b(?:posso|si pu[òo]) uscire\b)", ("Visita fiscale: in che orari bisogna essere in casa",)),
    (r"(?=.*\b(?:ricetta|impegnativa|priorit[àa]['’]?|visita|esame)\b)(?=.*(?-i:(?:scritto|lettera|priorit[àa]['’]?|classe|c['’]è(?: la| una)?) (?:la )?[«\"“']?[UBDP]\b))", ("Lista d'attesa troppo lunga per visite ed esami",)),
    (r"(?=.*\bpassword\b)(?=.*\b(?:banca|sms|conto)\b)(?=.*\b(?:finto|finta|falso|falsa|mail|link|truff\w+|phishing)\b)(?=.*\b(?:ho (?:messo|scritto|dato|inserito|cliccato|confermato)|ci ho (?:scritto|messo)))",
     ("Password e codice della banca scritti in una mail o in un sito finto",)),
    # «Friggendo mi è schizzato l'olio sul polso»: arrivava la scheda su come si frigge.
    (r"(?=.*\b(?:olio|acqua|t[eè]|caff[eè]|pentola|padella|forno|vapore|ferro da stiro|piastra|brodo|sugo)\b)(?=.*(?:\b(?:mi (?:sono|son) (?:scottat|ustionat|bruciat)[oa]|(?:mi (?:è|e['’]?|sono) (?:schizzat|cadut|arrivat|finit|rovesciat)[oaie]|mi sono (?:versat|rovesciat)[oa])\b"
     r".{0,40}\b(?:man[oi]|dit[oa]|polso|braccio|braccia|gamb[ae]|pied[ei]|faccia|viso|occhio|pancia|collo|pelle|addosso)|ustione|scottatura (?!(?:solare|del sole|da sole)))))", ("Ustione da acqua bollente, olio o forno",)),
))
_CON_PRIMA = re.compile(r"(?i)\b(?:mail|email|link|sms|sito)\b.{0,80}\b(?:banca|conto)\b|\b(?:banca|conto)\b.{0,80}\b(?:mail|email|link|sms|sito)\b")
_NON_FASCE = re.compile(r"(?i)\b(?:esoner\w+|esent\w+|104|invalid\w+|infortunio)\b")
# «Se la ricetta vuole 3 uova quanto metto?»: i numeri sono i suoi, e le dosi di un'altra torta prendevano il posto del conto (30/12/2026).
_LA_SUA_RICETTA = re.compile(r"(?i)\b(?:(?:la|mia|una) ricetta|le dosi) (?:mia )?(?:vuole|dice|prevede|chiede|porta|[èe] per|sono per|indica)\b[^?\n]{0,80}\d|\b(?:la mia ricetta)\b[^?\n]{0,80}\d")


def _da_non_sbagliare(domanda: str, history=None) -> list[dict]:
    if len(domanda) > 500:
        return []
    prima = " ".join(str(m.get("content")) for m in (history or [])[-2:] if isinstance(m, dict) and isinstance(m.get("content"), str))[:600]
    if _CON_PRIMA.search(prima) and len(domanda) <= 160:   # «sì e ci ho scritto utente, password e codice», dopo «mi è arrivata una mail della banca»
        domanda = f"{domanda} (mail finta della banca)"
    for cerca, nomi in _DA_NON_SBAGLIARE:
        if cerca.search(domanda) and not (nomi[0].startswith("Visita") and _NON_FASCE.search(domanda)):
            return [v for n in nomi if (v := voce(n))]
    return []


def _per_nome(nomi: list[str]) -> list[int]:
    if not nomi:
        return []
    dove = {v["nome"]: n for n, (_, v) in enumerate(_carica().voci)}
    return [dove[nome] for nome in nomi if nome in dove]


def _che_e_successo(domanda: str) -> list[dict]:
    if not (sue := _per_nome(situazioni.schede(domanda))):
        return []
    trovate = [n for p, n in _pesa(domanda)[:2] if p >= SICURE_PAROLE and _DI_DIRITTI.search(_carica().voci[n][1]["nome"])]
    return [_carica().voci[n][1] for n in dict.fromkeys([*trovate[:1], *sue])][:A_VOCE]


def _con_le_possibili(domanda: str, forse: list[tuple[float, dict]]) -> list[tuple[float, dict]]:
    """Qualcosa di comprato non va, e non si e' capito che cosa: le sue schede si mettono fra quelle in forse, e sceglie l'AI svelta. Da sole non bastano mai."""
    gia = {v["nome"] for _, v in forse}
    nuove = [_carica().voci[n][1] for n in _per_nome([nome for nome in situazioni.possibili(domanda) if nome not in gia])]
    return sorted([*forse[:IN_FORSE_PAROLE - len(nuove)], *((SE_CHIEDE - 0.01, v) for v in nuove)], key=lambda x: -x[0]) if nuove else forse


# Una scheda che c'entra solo se nella domanda c'e' una di queste parole: «il letto ha una gamba rotta, rivoglio i soldi» portava il biglietto aereo di chi si e' rotto la gamba (24/12/2026).
_SOLO_SE = {"Non posso più partire: soldi del biglietto aereo":
            re.compile(r"(?i)\b(?:vol[oi]|volar\w+|aere[oi]\w*|bigliett\w*|part(?:ire|enza|o|iamo|ivo|ivamo|iva)|viagg\w+|imbarc\w+|decoll\w+|vacanz\w+|aeroport\w+|ryanair|easyjet|wizz\w*|compagnia|check-?in|ticket|low ?cost)\b")}


def _c_entra(n: int, domanda: str) -> bool:
    serve = _SOLO_SE.get(_carica().voci[n][1]["nome"])
    return serve is None or bool(serve.search(domanda))


def dritta(domanda) -> str:
    """La frase raddrizzata (scritto_di_fretta.py), o "" se andava bene cosi'."""
    if not isinstance(domanda, str) or _in_lettura and _indice is None:
        return ""
    ind = _carica()
    return scritto_di_fretta.raddrizza(domanda, ind.conosciute, ind.senza_doppie)


def scelte(domanda: str, history: list[dict] | None = None, vocale: bool = False, vettore=None) -> tuple[list[dict], list[tuple[float, dict]]]:
    """Come _scelte; se non trova niente di sicuro riprova con la frase raddrizzata: «lantibiotico», «febre», «nn» (1/1/2027)."""
    sicure, forse = _scelte(domanda, history, vocale, vettore)
    if sicure or vocale or not isinstance(domanda, str) or _in_lettura and _indice is None:
        return sicure, forse
    ind = _carica()
    if not (dritta := scritto_di_fretta.raddrizza(domanda, ind.conosciute, ind.senza_doppie)):
        return sicure, forse
    sue, magari = _scelte(dritta, history, vocale, vettore)
    return (sue, magari) if sue or magari else (sicure, forse)


def _scelte(domanda: str, history: list[dict] | None = None, vocale: bool = False, vettore=None) -> tuple[list[dict], list[tuple[float, dict]]]:
    """(le voci da mettere accanto alla domanda, quelle che forse c'entrano coi loro punti). A voce non c'e' il tempo di chiedere: quelle sicure o niente."""
    if not isinstance(domanda, str) or not domanda.strip() or _in_lettura and _indice is None or e_un_comando(domanda):
        return [], []
    if len(domanda) <= 200 and (ortografia := _come_si_scrive(domanda)):
        return ortografia, []
    if scritta := _alla_lettera(domanda, history):
        return scritta, []
    if sicura := _da_non_sbagliare(domanda, history):
        return sicura, []
    if len(domanda) <= 400 and _LA_SUA_RICETTA.search(domanda):
        return [], []
    if (successo := _che_e_successo(domanda)):
        return successo, []
    intera, domanda = domanda, _senza_nomi(domanda)
    if (continua := _continuando(domanda, history, vocale)) is not None:
        return continua
    if stessa := _la_stessa(domanda) or _il_titolo(domanda) or _il_viaggio(domanda):
        return stessa, []
    pesate = [x for x in _pesa(domanda) if _c_entra(x[1], domanda)]
    parole_e_basta = _bastano(pesate, domanda, QUANTE)
    if vocale:
        return [v for p, _, v in parole_e_basta[:A_VOCE] if p > parole_e_basta[0][0] - DISTACCO], []
    if vettore is not None and len(vettore) == NUMERI:
        pesate = _col_significato(pesate, vettore)
        sicure = _sicure(pesate, QUANTE)
        forse = [(p, v) for p, _, v in _voci(pesate[:IN_FORSE]) if p >= FORSE]
    else:
        netta = len(pesate) < 2 or pesate[0][0] - pesate[1][0] >= DISTACCO
        sicure = [t for t in parole_e_basta if netta and t[0] >= SICURE_PAROLE]
        forse = [(_solo_parole(p), v) for p, _, v in _voci(pesate[:IN_FORSE_PAROLE]) if p >= FORSE_PAROLE]
    return ([v for _, _, v in sicure], []) if sicure else ([], _con_le_possibili(intera, forse))


_ANNO = re.compile(r"(?i)\b(?:italia|20\d\d)\b")


def ritrovate(cercate: str, forse: list[tuple[float, dict]]) -> list[dict]:
    """Chi chiede racconta («mamma ha l'apparecchietto sul dito che dice 91»), l'AI che sceglie le parole per il motore di ricerca chiama la cosa col suo nome
    («saturimetro valori normali»): con quelle si ritrova la voce che con le parole di lui sembrava lontana. forse: quelle che c'erano gia' (scelte)."""
    gia = [v for _, v in forse]
    buone = [(p, v) for p, _, v in _voci(_pesa(_ANNO.sub(" ", cercate))[:4]) if p >= (ABBASTANZA if any(v is g for g in gia) else RITROVATA)]
    return [v for p, v in buone if p > buone[0][0] - DISTACCO][:A_VOCE]


def da_sole(forse: list[tuple[float, dict]]) -> list[dict]:
    """Quando nessuno puo' decidere se quelle in forse c'entrano: le piu' vicine, se bastano."""
    return [v for p, v in forse[:QUANTE] if p >= max(DA_SOLA, forse[0][0] - ACCANTO)]


def forse_anche(forse: list[tuple[float, dict]], gia: list[dict]) -> list[dict]:
    """Quelle da mettere accanto come «forse» a una domanda, quando nessuno puo' decidere: le prime due, meno quelle che ci sono gia'."""
    return [v for _, v in forse[:2] if v not in gia] if forse and forse[0][0] >= SE_CHIEDE else []


_FORSE_NO = "Forse queste non c'entrano, usale solo se parlano proprio di quello che chiede:"


def testo(voci: list[dict], in_forse: list[dict] = ()) -> str:
    """Da mettere in fondo al messaggio per l'AI (non all'utente). "" se non ce n'e' nessuna."""
    if not voci and not in_forse:
        return ""
    def riga(v: dict) -> str:
        return f"- {v['nome']}: {v['sapere']}" + (f" Attenzione: {v['mai']}" if v.get("mai") else "")   # non «Errore comune»: sono frasi vere
    righe = "\n".join([*map(riga, voci), *([_FORSE_NO] if in_forse else []), *map(riga, in_forse)])
    return ("\n\n[Dal manuale di Jack: fatti controllati per l'Italia. Se riguardano la domanda, la risposta dev'essere d'accordo con questi anche se tu "
            "ricordavi altro, e deve dire quello che qui e' importante (cosa fare per primo, i numeri, i pericoli). Dilli con parole tue, solo quelli "
            f"che servono, senza nominare il manuale. Se parlano d'altro, ignorali.\n{righe}]")


def voce(nome: str) -> dict | None:
    """La voce con questo titolo, se c'e' (e non e' scaduta)."""
    oggi = date.today().isoformat()
    return next((v for _, v in _carica().voci if v["nome"] == nome and v.get("fino", "9999") >= oggi), None)


@lru_cache(maxsize=1)
def vocabolario() -> frozenset[str]:
    """Le parole scritte giuste nelle schede, senza i nomi («Trenitalia») e senza le frasi di chi chiede, che hanno i loro errori: una correzione che ne porta
    una mai vista non si fa (bozze.py)."""
    return frozenset(p for _, v in _carica().voci for p in re.findall(r"(?<![\w./@-])[a-zàèéìòù]+(?![\w/@-]|\.\w)", f"{v['nome']} {v['sapere']} {v.get('mai') or ''}"))


_INIZI: tuple = ([], {})   # le voci con cui e' stato fatto, e l'inizio della loro riga -> le voci che cominciano cosi'
_QUANTO_INIZIO = 40


def _per_inizio() -> dict[str, list[tuple[str, dict]]]:
    global _INIZI
    voci = _carica().voci
    if _INIZI[0] is not voci:
        inizi: dict[str, list[tuple[str, dict]]] = {}
        for _, v in voci:
            riga = f"\n- {v['nome']}: {v['sapere']}"
            inizi.setdefault(riga[:_QUANTO_INIZIO], []).append((riga, v))
        _INIZI = (voci, inizi)
    return _INIZI[1]


def messe(nota: str) -> list[dict]:
    """Le voci che stanno in una nota (testo), nell'ordine in cui ci stanno. Si guardano solo le righe della nota: cercare uno a uno tutti i titoli
    costava un centesimo di secondo a domanda, e cresceva con il manuale (1/1/2027)."""
    if not nota or "\n- " not in nota:
        return []
    inizi, trovate = _per_inizio(), []
    for m in re.finditer(r"\n- ", nota):
        for riga, v in inizi.get(nota[m.start():m.start() + _QUANTO_INIZIO], ()):
            if nota.startswith(riga, m.start()) and not any(v is x for x in trovate):
                trovate.append(v)
    return trovate


_CHIEDE_LE_PAROLE = re.compile(r"\b(?:differenza (?:c'e |passa )?(?:tra|fra)|cosa (?:significa|vuol dire)|che (?:significa|vuol dire)|cos'e|cosa e) (?P<cosa>[^?.!]{3,80})")


def ne_parla(voce: dict, domanda: str) -> bool:
    """Chi chiede che cosa vuol dire una parola, o la differenza fra due, vuole quelle: la scheda deve nominarle. «Che differenza c'e' tra franchigia
    e scoperto?» riceveva quella sull'assicurazione di viaggio (25/12/2026): accanto a un'AI non fa danno, da sola e' una risposta fuori tema."""
    m = _CHIEDE_LE_PAROLE.search(_senza_accenti(domanda or ""))
    detto = _senza_accenti(f"{voce['nome']} {voce['sapere']}")
    return not m or all(p.rstrip("aeiou")[:6] in detto for p in re.findall(r"[a-z]{4,}", m["cosa"])[:3])


def per_lui(nota: str, vocale: bool = False, domanda: str = "") -> str:
    """Le voci di una nota (testo) scritte per chi ha chiesto: quando nessuna AI risponde, quello che Jack sa di sicuro e' meglio di «riprova tra qualche
    minuto». "" se non ce ne sono."""
    voci = [v for v in messe(nota.partition(_FORSE_NO)[0]) if ne_parla(v, domanda)]   # quelle in forse no: le dice «di sicuro»
    if not voci:
        return ""
    if vocale:
        return "Ti dico quello che so di sicuro. " + " ".join(" ".join(filter(None, (v["sapere"], v.get("mai")))) for v in voci)
    return ("Ti dico intanto quello che so di sicuro.\n\n" + "\n\n".join("\n\n".join(filter(None, (f"## {v['nome']}", v["sapere"], v.get("mai")))) for v in voci)
            + "\n\nSe mi riscrivi tra qualche minuto guardo meglio il tuo caso.")


def nota(domanda: str, history: list[dict] | None = None, vocale: bool = False, vettore=None) -> str:
    """Le voci gia' scritte, decise qui e basta. "" se nessuna c'entra."""
    sicure, forse = scelte(domanda, history, vocale, vettore)
    return testo(sicure or da_sole(forse))
