"""La classifica, le estrazioni, le partite della giornata, gli orari dei treni, gli annunci: la risposta e' un elenco, e nella pagina che Jack ha appena letto c'e' tutto intero.

All'AI ne arrivavano tre pezzetti per pagina (ricerca_profonda.passi): con la classifica completa letta su tre siti ha scritto «non ho i dettagli completi, apri la pagina ufficiale?», con le dieci partite della giornata «vanno
confermate sul calendario», coi numeri del Lotto «puoi aprirlo tu» (31/12/2026). Qui si prende il pezzo intero: le righe una sotto l'altra che hanno i dati che ha chiesto, col titoletto che ci sta sopra.
Solo per le domande che vogliono un elenco, e al massimo due pagine: le altre restano com'erano. Sta sul server."""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from datetime import date, timedelta

from .cielo import _FESTA, _INTORNO, _POSTI
from .stazioni import NOMI

QUANTO, QUANTE = 1500, 2   # caratteri di un elenco, e pagine da cui si prende. Una classifica, o un calendario di 24 gare, prende anche il posto dell'altra: meglio una intera che due a meta'
DILLO = ("Chi chiede vuole l'elenco, e nelle pagine qui sotto c'e': scrivilo nella risposta, riga per riga, solo le voci che rispondono (il posto, il giorno e la cifra che ha detto), coi numeri come li leggi. "
         "Non mandarlo a guardarselo sul sito, e sotto l'elenco niente commenti che qui non si leggono (primati, distacchi, chi e' al primo anno).\n")
VALE_ALMENO = 1.5   # sotto, e' un pezzo che c'entra poco: due voli di fine gennaio per chi chiede del 10, gli orari della biglietteria per chi chiede un treno
CONTINUA = "… (nella pagina l'elenco continua)"
_I = re.IGNORECASE
_MESI = {p: n for nomi in ("gen feb mar apr mag giu lug ago set ott nov dic", "jan feb mar apr may jun jul aug sep oct nov dec") for n, p in enumerate(nomi.split(), 1)}
_NOMI_DEI_MESI = ("gen(?:naio)?|feb(?:braio|ruary)?|mar(?:zo|ch)?|apr(?:ile|il)?|mag(?:gio)?|giu(?:gno)?|lug(?:lio)?|ago(?:sto)?|set(?:tembre|t)?|ott(?:obre)?|nov(?:embre|ember)?|dic(?:embre)?|"
                  "jan(?:uary)?|may|june?|july?|aug(?:ust)?|sep(?:tember|t)?|oct(?:ober)?|dec(?:ember)?")
_UN_ORA = re.compile(r"(?<![\d.,:])(?:[01]?\d|2[0-4])[:.][0-5]\d(?![\d.,]*\s?(?:€|euro|%))(?![\d:])")
_EURO = re.compile(r"€\s?\d|\d\s?(?:€|euro\b)", _I)
_NUMERO = re.compile(r"[+-]?\d{1,3}(?:[.,]\d{1,2})?")
_UN_RISULTATO = re.compile(rf"(?<![\d.,:/–-])\d{{1,3}}\s?[–-]\s?\d{{1,3}}(?![\d.,:/–-])(?!\s(?!set\b)(?:{_NOMI_DEI_MESI})\b)", _I)   # «13-15 marzo» no
_LETTERE = re.compile(r"[^\W\d_]{3}")
# «19 dicembre 2026», «19/12», «19-12-2026», «19.12.2026», «2026-12-19», «January 2, 2027». «2-1» e' un risultato, «7.12» un'ora, «3 set a 1» il tennis, «2 settimane fa» niente.
_UNA_DATA = re.compile(rf"(?<![\d/.:-])(?:(?P<b0>20\d\d)-(?P<m0>\d\d)-(?P<g0>\d\d)(?!\d)|(?P<g>\d{{1,2}})(?:/(?P<m>\d{{1,2}})(?:/(?P<a>\d{{4}}|\d{{2}}))?(?![\d/:€])|(?P<s>[.-])(?P<m1>\d{{1,2}})(?P=s)(?P<a1>\d{{4}}|\d{{2}})(?![\d/:€])))"
                       rf"|(?<![\d/.:])(?P<g2>\d{{1,2}})(?:[°º]|st|nd|rd|th)?\s(?P<n>{_NOMI_DEI_MESI})\b(?!\s(?:a\s\d|point|vint|pers))\.?(?:\s(?P<b>\d{{4}})\b)?"
                       r"|\b(?P<n3>jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:tember|t)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?\s(?P<g3>\d{1,2})(?:st|nd|rd|th)?\b(?![:.]\d)(?:,?\s(?P<b3>\d{4})\b)?", _I)
_SOLO_IL_MESE = re.compile(r"(gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre|january|february|march|april|may|june|july|august|september|october|november|december)(?: (\d{4}))?", _I)   # il calendario della squadra: «Agosto», e sotto «22», «1ª Giornata», «20:45»


def _piatto(testo: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", testo.lower()) if unicodedata.category(c) != "Mn")


# Che elenco vuole. Le parole sono gia' senza accenti.
_CLASSIFICA = re.compile(r"\b(?:classific\w{1,3}|graduatori[ae]|standings?|league table|quanti punti ha)\b")
_NUMERI = re.compile(r"\b(?:lotto(?! (?:di terr|edificabil|agricol))|super ?enalotto|(?:10|dieci) ?e ?lotto|eurojackpot|simbolotto|win for life|estrazion[ei](?! (?:di (?:un|dati)|del dent|dei dent|dent))|numeri (?:usciti|estratti|vincenti))\b")
_PARTITE = re.compile(r"\b(?:partit[ae](?! iva)|giornata|(?<!di )turno|calendario|incontri|match(?:es)?|gar[ae]|fixtures?|gioca(?:no)?|risultat[oi]|results?)\b")
# Il Lecce gioca, a Lecce si va: «calendario del Lecce» e' una squadra, «calendario della raccolta differenziata a Lecce» no.
_SPORT = re.compile(r"\b(?:serie [abcd]\d?|campionato|champions|europa league|conference|coppa|calcio|premier|liga|bundesliga|basket|pallavolo|volley|rugby|tennis|sinner|atp|wta|motogp|formula (?:1|uno)|f1|mondiali|europei|nazionale|squadr[ae]|juve\w*|inter|milan|"
                    r"(?<!\ba )(?<!\bdi )(?<!\bin )(?<!\bda )(?<!\bper )(?:napoli|roma|lazio|lecce|bari|torino|atalanta|fiorentina|bologna|genoa|parma|cagliari|udinese|venezia|como|monza|palermo|catania|foggia))\b")
_VIAGGI = re.compile(r"\b(?:tren[oi]|frecc\w{4,8}|intercity|regionali(?= (?:da|per|delle|tra|fra)\b)|autobus|bus|pullman|corrier[ae]|traghett[oi]|aliscaf[oi]|navett[ae]|trains?|ferr(?:y|ies)|coach(?:es)?)\b")
# Di un treno vuole gli orari. «Posso portare il cane in treno?», «c'e' sciopero dei treni domani?», «il rimborso per il ritardo» no.
_ALTRO_DEL_VIAGGIO = re.compile(r"\b(?:scioper\w|strike|can[ei]|gatt[oi]|animal\w|bagagl\w{1,2}|valigi\w|bici\w{0,8}|monopattin\w|rimbors\w{1,4}|ritard\w{1,3}|abbonament\w|scont\w{1,3}|carta freccia|disabil\w|carrozzin\w|funziona\w{0,3}|viaggian\w{1,3}|circolan\w|perso|perdut\w|multa|biglietteria|"
                                r"poss(?:o|iamo)(?! prendere| andare| arrivare)|si puo(?! andare| arrivare| prendere)|possono|refund\w?|dogs?|luggage|"
                                r"incident\w|deragli\w{1,6}|soppress\w|cancellat\w|dimenticat\w|smarrit\w|wi-?fi|inquin\w{1,6}|emission\w|co2|km ?/? ?h|legg(?:o|ere)|ieri)\b")
_ORARI_DEL_VIAGGIO = re.compile(r"\b(?:orar\w{1,2}|a che ora|che ore|quando|prim[oi]|ultim[oi]|prossim[oi]|part\w{2,5}|arriv\w{1,4}|oggi|domani|stasera|stamattina|mattina|sera|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|\d{1,2}(?:[:.]\d\d)?|quanto (?:ci )?(?:mette|dura)|times?|schedules?|"
                                r"next|last|first|tomorrow|today|da \w{3,}.{0,24} a(?:d|l|lla|ll)? ?\w{3,}|per (?:l |la |il |lo )?\w{4,}|\w{3,} \w{3,} tren[oi]|tren[oi] \w{3,} \w{3,})\b")
_ANNUNCI = re.compile(r"\b(?:affitt\w{1,2}|in vendita|bilocal[ei]|trilocal[ei]|monolocal[ei]|quadrilocal[ei]|appartament[oi]|stanz[ae]|hotels?|albergh?[oi]|b ?& ?b|bed and breakfast|agriturism[oi]|campegg[io]{1,2}|ostell[oi]|"
                      r"offert[ae] di lavoro|lavoro|stage|tirocin[io]{1,2}|annunc[io]{1,2}|usat[aoei]|to rent|for rent|apartments?|jobs?)\b")
# «Scrivimi un annuncio», «quanto si paga di tasse sull'affitto», «ho perso il lavoro», «come arredare una stanza piccola»: non e' un elenco di annunci.
_ALTRO_CHE_ANNUNCI = re.compile(r"\b(?:scriv\w{1,4}|prepar\w{1,4}|corregg\w{1,3}|riscriv\w{1,4}|cedolare|tass\w{1,3}|imu|imposta|detra\w{4,8}|detrazion\w|disdetta|contratt\w|sfratt\w|registr\w{1,6}|inquilin\w|cauzion\w|rinnov\w{1,3}|dimission\w|licenzi\w{3,8}|colloqui\w{1,2}|curriculum|cv|sicurezza sul|"
                                r"infortuni\w|permess\w|feri[ae]|malattia|contribut\w|(?:ho|abbiamo|ha) perso|arred\w{2,6}|pittur\w{2,5}|dipinger\w|imbianc\w{2,5}|pulir\w|write|tax\w{0,3}|"
                                # «quanto costa il bollo di un'auto usata?», «come si vende», «chi paga la caldaia?» (31/12/2026): scriveva gli annunci delle auto e delle case
                                r"bollo|assicura\w{1,6}|passaggio di proprieta|(?<!con )(?:garanzia|revisione)|(?<!da )(?<!chi )vend(?:e|ere|erl[aoei]|o)|mett\w{2,5} (?:\w+ ){0,3}in (?:vendita|affitto)|quanto (?:si )?(?:guadagn|prend)\w{1,3}|(?:chi|quanto) paga\w{0,3}|"
                                r"quanto dev\w{1,3} (?:\w+ ){0,2}paga\w{1,3}|convien\w|legal[ei]|truff\w{1,3}|lavoro nero|che lavoro (?:poss\w|potrei)|significato|frasi|ristruttur\w{2,6}|muffa|condizionator\w|mantener\w|caldai[ae]|idraulic\w|coinquilin\w|colf|badant\w|aprire|omicidi\w?|suicidi\w?|"
                                r"incendi\w?|rapin\w|matrimoni\w?|nome per|che facci\w{1,3}|cosa c e da|dorm(?:e|ono) (?:il|la|l)|utero|di riposo|di cura)\b")
# Di una partita sola: chi ha vinto, i biglietti, l'arbitro. L'elenco delle altre non risponde (31/12/2026)
_DI_QUELLA_PARTITA = re.compile(r"\b(?:chi (?:ha |hanno |l ha )?(?:vint\w|vinc\w{1,4}|segnat\w|segna\w{0,3}|arbitra\w{0,2})|com e (?:finit|andat)\w|come (?:e )?(?:finit|andat|finisc)\w{1,3}|quanto (?:e |ha |hanno |sta |stanno )?(?:finit\w|fatto)|bigliett\w{1,2}|arbitr\w{1,2}|formazion[ei]|moviola|espuls\w)\b")
_TANTE_PARTITE = re.compile(r"\b(?:partite|ultim[aeio]|giornata|turno|calendario|gare|incontri|risultat[oi]|fixtures?|matches|results?)\b")
_COME_FUNZIONA = re.compile(r"\b(?:come (?:funzion\w{1,3}|si (?:calcol|fa\b|legg)\w{0,2}|ci si iscriv\w)|quando esc(?:e|ono))\b")   # «la classifica fifa come si calcola?»
_DI_PRIMA = re.compile(r"\b(?:ultim[aeio]|ieri|risultat[oi]|scors[aeio]|passat[aeio]|finit[aeo]|last|results?|yesterday)\b")
_SUE_COSE = re.compile(r"\bche (?:ho|abbiamo|avevo)\b|\b(?:mi[aeo]|miei|nostr[aeio])\b")   # «la classifica dei libri che ho letto»
_DA_GIOCARE = re.compile(r"\b(?:prossim[aeio]|next|upcoming|quando gioca\w{0,2}|contro chi gioca|da giocare|futur[ae])\b")
_DOVE_LI_VEDE = re.compile(r"\b(?:tv|televisione|(?:si|l[aoe]|li) ved\w{1,4}|veder\w{1,3}|guardarl\w|dazn|sky|canal[ei]|streaming|trasmess\w)\b")
_DI_UN_ALTRO_GIOCO = re.compile(r"\b(?:super ?enalotto|eurojackpot|win for life)\b")   # sei numeri, non le undici ruote
_RUOTE = "bari cagliari firenze genova milano napoli palermo roma torino venezia nazionale".split()
_CHI_SEGNA = re.compile(r"\b(?:marcator\w|cannonier\w|goleador|assist|scorers?|calciator\w|giocator\w|players?)\b")
_IN_FONDO = re.compile(r"\b(?:ultim[aoei]|last|latest|in fondo|coda)\b")

# Le parole che non dicono di che cosa parla: quello che resta («lecce», «venezia», «formula», «superenalotto») nella pagina ci dev'essere.
_VUOTE = frozenset("""che chi cosa come dove quando quanto quanti quanta quante quale quali sono siamo nella nelle nello negli della delle dello degli dalla dalle dallo per con dei del dal sul sulla sulle sotto sopra fino entro dopo prima circa euro mila
 dell nell sull dall quell alla alle allo agli all anche ancora allora senti ciao jack grazie favore piacere scusa ecco cioe poi solo
 trovami trova trovare cerca cerco cercami cercare dimmi dirmi dici dire fammi farmi fare mostrami vedere guarda guardare controlla vorrei voglio vuole vogliamo puoi potresti potrei dammi darmi serve servono sapere sapresti riesci elencami elenca scrivi scrivimi leggi leggimi devo dobbiamo
 qualche elenco lista adesso attuale aggiornata aggiornato completo completa tutti tutte tutta tutto questa questo quest anno stagione volta gioca giocano giocare messo messa messi sta stanno mette parte parto partono partire arriva arrivano arrivare prendo prende prendere prendiamo andare vado
 posso possiamo meno piu miglior migliori migliore economico economici economica punti costa costano costare finita finito finite the from and for what when where which are there show find give tell please want need""".split())
_DI_OGNUNO = frozenset("""classifica classifiche graduatoria graduatorie standings league table serie campionato lotto estrazione estrazioni numeri usciti estratti vincenti partita partite giornata turno calendario incontri gare gara fixtures match risultato risultati results
 treno treni frecciarossa frecciargento intercity regionale regionali autobus bus pullman traghetto traghetti orario orari trains train times time schedule casa case affitto affitti vendita bilocale bilocali trilocale trilocali monolocale quadrilocale appartamento appartamenti stanza stanze hotel
 hotels albergo alberghi offerta offerte lavoro lavori annuncio annunci usato usata usati usate rent apartment apartments jobs oggi domani stasera ieri sera mattina stamattina pomeriggio notte weekend settimana today tomorrow tonight lunedi martedi mercoledi giovedi venerdi sabato domenica
 prossimo prossima prossimi prossime ultimo ultima ultimi ultime primo next last first gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre january february march april june july august september october november december""".split())
_IN_INGLESE = {"roma": "rome", "milano": "milan", "napoli": "naples", "firenze": "florence", "venezia": "venice", "torino": "turin", "genova": "genoa"}
_IN_ITALIANO = {b: a for a, b in _IN_INGLESE.items()}
_PAESI = frozenset(n.split("_")[0] for n in NOMI) - {"costa"}
# Un calendario, la classifica, tutti i treni del giorno: li vuole interi. Per la prossima partita e il primo treno bastano le prime righe, e resta il posto per un'altra pagina.
# Un idraulico, un dentista, un gommista: nella pagina ce n'erano ventiquattro col telefono, all'AI ne arrivava uno, e la risposta era «guarda su ProntoPro» (31/12/2026)
_RECAPITI = re.compile(r"\b(?:idraulic[oi]|elettricist[ai]|fabbr[oi]|meccanic[oi]|gommist[ai]|carrozzier[ei]|carrozzeri[ae]|officin[ae]|elettrauto|autospurgh?[oi]|spurgh?[oi]|vetrai[oi]?|falegnam[ei]|imbianchin[oi]|murator[ei]|giardinier[ei]|tappezzier[ei]|antennist[ai]|"
                       r"calzola[ioe]{1,2}|sart[oi]|sartori[ae]|lavanderi[ae]|tintori[ae]|parrucchier[ei]|barbier[ei]|estetist[aei]|fiora[ioe]{1,2}|fiorist[ai]|dentist[ai]|veterinari[oa]?|oculist[ai]|ortopedic[oi]|fisioterapist[ai]|psicolog[oahi]{1,2}|ginecolog[oahi]{1,2}|dermatolog[oahi]{1,2}|pediatr[ai]|ottic[oi]|"
                       r"nota[ioe]{1,2}|avvocat[oi]|commercialist[ai]|geometr[ai]|traslochi|taxi|autonolegg[io]{1,2}|onoranze funebri|pompe funebri|ferramenta|copisteri[ae]|tipografi[ae]|palestr[ae]|autoscuol[ae]|impres[ae] (?:edil[ei]|di pulizi[ae])|plumbers?|electricians?|dentists?|locksmiths?|mechanics?)\b")
_ALTRO_CHE_RECAPITI = re.compile(r"\b(?:come|perche|quanto|quanti|quando|cosa|scriv\w{1,4}|scritt\w|mail|email|messaggi\w{1,2}|letter[ae]|disdett\w|cors[oi]|divent\w{2,4}|studiar\w|lavor\w{1,5}|assum\w{1,4}|cercasi|stipendi\w?|guadagn\w{1,3}|fattur\w|preventiv[oi]|detra\w{4,8}|bonus|"
                                 r"differenz\w|convien\w|abilitazion\w|praticant\w|d ufficio|gratuit\w|recension\w|opinion\w|denunci\w{1,4}|film|serie|libr[oi]|canzon[ei]|barzellett\w|how|why|salary|write)\b")
_NON_E_UN_RECAPITO = re.compile(r"(?i)\b(?:p\.? ?i(?:va|\.)?\b|partita iva|c\.? ?f\b|cod(?:ice|\.) ?fisc\w*|rea\b|prot\b|iscr\w*|albo\b|iban\b|cap\. soc)")
_UN_RECAPITO = re.compile(r"(?<![\d.,/€-])(?!\d{1,2}[./-]\d{1,2}[./-](?:19|20)\d\d)(?:(?:\+|00)39[\s.-]?)?(?:0\d{1,3}[\s./-]{0,2}(?:\d[\s.-]?){4,7}\d|3\d{2}[\s./-]{0,2}(?:\d[\s.-]?){5,6}\d|800[\s.-]?\d{3}[\s.-]?\d{3})(?![\d€]|[.,]\d)")
# Dove si mangia. Per «ristorante sushi aperto stasera a Bari» all'AI arrivavano pezzetti senza nomi, e i nomi li scriveva a memoria, inventati (31/12/2026)
_LOCALE = r"(?:ristorante|trattoria|osteria|pizzeria|braceria|hamburgeria|paninoteca|rosticceria|friggitoria|gelateria|pasticceria|bistrot?|pub|enoteca|agriturismo)"
_RISTORANTI = re.compile(rf"\b(?:{_LOCALE}|ristoranti|trattorie|osterie|pizzerie|bracerie|hamburgerie|paninoteche|rosticcerie|friggitorie|gelaterie|pasticcerie|enoteche|agriturismi|tavol[ae] cald[ae]|sushi|kebab|all you can eat|"
                         r"(?:dove|post[oi]|local[ei]) (?:\w+ ){0,3}(?:mangi\w{1,5}|cen[ae]\w{0,3}|pranz\w{1,4})|restaurants?|(?:where|places?) to eat)\b")
_ALTRO_CHE_RISTORANTI = re.compile(r"\b(?:ricett\w|ingredient\w|come|perche|quant[oaie]|quando|cosa|differenz\w|allerg\w{1,6}|apri(?:re|rl[aoei]|amo)|apertura d\w{1,4}|gestir\w|(?<!dove )(?<!che )vend\w{1,6}|ced(?:o|esi|iamo)|cession\w|licenz\w|haccp|norm[ae]|legg[ei]|tass[ae]|fattur\w|scontrin\w|"
                                   r"obbligat\w{2,4}|vietat\w|fumare|manci[ae]|(?:posso|possiamo|si puo|si possono) (?:portare|fumare|entrare|pagare|usare|chiedere)|lavor\w{1,6}|assum\w{1,6}|cercasi|camerier\w|cuoc[oh]\w?|pizzaiol\w|lavapiatti|personale|stipendi\w?|guadagn\w{1,4}|cors[oi] (?:di|da|per)|scuol[ae]|"
                                   rf"scriv\w{{1,6}}|scritt\w|invent\w{{1,4}}|(?<!che )prepar\w{{1,6}}|mail|email|messaggi\w{{0,2}}|letter[ae]|post|volantin\w|slogan|logo|insegn[ae]|nom[ei] (?:(?:\w+ )?per|da|di fantasia|{_LOCALE})|(?:menu(?: di una?)?|orar\w|telefono|numero|indirizzo|recension\w)(?: d\w{{1,4}})? {_LOCALE}|(?:mi|tu|su|nostr)[oa] {_LOCALE}|"
                                   r"tradu\w{2,8}|translat\w{1,3}|how|why|write|jobs?|attrezzatur\w|fornitor\w|arred\w{2,8}|software|gestional\w|in media|prezz\w medi\w|"
                                   r"mcdonald\w{0,2}|burger king|kfc|domino|glovo|just ?eat|deliveroo|uber ?eats|old wild west|roadhouse|"
                                   r"incendi\w?|rapin\w|intossic\w{2,6}|sequestr\w{1,4}|chius[oi] (?:da|per)|nas|notizi\w|film|serie|libr[oi]|canzon[ei]|stori[ae]|barzellett\w)\b")
# «Un agriturismo per domenica» e' il pranzo; «un agriturismo per il weekend» sono le camere, e quelle le ha gia' l'elenco degli annunci
_AGRITURISMO_A_TAVOLA = re.compile(r"^(?=.*\bagriturism[oi]\b)(?=.*\b(?:mangi\w{1,5}|pranz\w{1,4}|cen[ae]\w{0,3}|ristorant[ei]|domenica|pasquetta|ferragosto)\b)(?!.*\b(?:camer\w|stanz\w|nott\w|dorm\w{1,4}|pernott\w{1,6}|week ?end|sabato|soggiorn\w{1,3}|vacanz\w|settiman\w|giorni|pension\w)\b)")
# Quello che puo' stare dopo «ristorante»: che cucina, com'e', dove, quando. Se c'e' altro («Verdolini», «da Gino», «al Vecchio Mulino») e' come si chiama, e chi vuole il menu o gli orari di quello non vuole un elenco
_COM_E = re.compile(r"(?:pesce|carne|mare|terra|sushi|crud|giappon|cines|indian|pakistan|afgan|persian|messican|cuban|brasil|argentin|peruvian|venezuel|american|african|marocch|etiop|eritre|grec|turc|libanes|arab|thai|corean|vietnam|asiatic|orient|spagnol|frances|tedesc|bavares|"
                    r"italian|mediterran|region|napoletan|campan|roman|laziale|pugl|salentin|lecces|bares|lucan|calabres|sicilian|palermitan|catanes|sard|toscan|fiorentin|umbr|marchigian|abruzz|molisan|emilian|romagnol|bolognes|venet|venezian|friulan|trentin|tirolese|altoatesin|lombard|milanes|piemontes|ligur|genoves|valdostan|"
                    r"etnic|fusion|wok|poke|ramen|kebab|burger|hamburger|grill|grigl|brac|steak|pizz|vegan|vegetar|celiac|glut|bio|kosher|halal|gourmet|stell|michelin|slow|cucin|piatt|menu|tipic|tradizion|caratterist|buon|bell|carin|decent|onest|ver[oa]|romant|elegant|raffinat|luss|famos|storic|antic|modern|"
                    r"particolar|original|tranquill|intim|informal|rustic|casarec|casalin|caserecc|famil|genuin|artigian|panoram|vista|vicin|lontan|apert|consigliat|premiat|top|ottim|eccellent|special|insolit|simil|grand|piccol|nuov|adatt|ideal|perfett|accoglient|"
                    r"stanotte|dopodomani|capodann|natal|pasqu|ferragost|vigili|valentin|cena|pranz|colazion|brunch|aperitiv|asport|domicil|prezz|cost|car[oi]|tavol|giardin|terrazz|parcheg|bambin|grupp|cani|animal|compleann|cerimoni|matrimon|battesim|comunion|laure|telefon|"
                    r"centr|zona|quartier|piazz|stazion|aeroport|port|lungomar|spiagg|collin|campagn|montagn|lago|forno|legna|metro|taglio|spend|livell|qualit|class)\w{0,6}|"
                    r"con|senza|in|ad?|e|o|qui|you|su\w{0,3}|ne(?:l|lla|i|lle|ll)|verso|tra|fra|\d+|\w{3,30}[aei]re")
_ARTICOLI = frozenset("di d del della dell dei delle da dal dalla dall al alla all ai il la lo l i gli le un una piu meno molto non".split())
_COL_SUO_ARTICOLO = re.compile(r"(?:il|la|lo|l|i|gli|le|del|della|dell|dei|delle)\b(?! (?:piu|meno|migli|centr|post|paes|quartier|zon|citt|tradizion))")   # «ristorante Il Verdolino», «trattoria della Verdolina»
# Se la pagina non e' tutta di quella cucina, si tengono solo i locali che la dicono: un elenco qualunque a chi cerca il sushi e' un'altra bugia
_CUCINE = tuple(re.compile(rf"\b(?:{c})") for c in ("sushi|sashimi|giappon|japan", "pesce|(?:cucina|frutti|piatti|specialita|sapori|antipasti|menu|ristorant[ei]|trattori[ae]|osteri[ae]) di mare|marinar|ittic|crudi|seafood", "carne|bracer|alla brace|grigli|steak", "pizz", "vegan", "vegan|vegetar", "cines|chinese", "indian", "messican|mexican", "grec[oaih]|greek", "thai", "corean|korean",
                                                   "spagnol|paella|tapas", "brasilian|churrasc", "argentin", "libanes|arab[oaie]|falafel|marocch", "etiop|eritre", "glutin|celiac|gluten", "kebab", "hamburger|burger", "gelat", "pasticc|patisserie", "poke", "ramen", "kosher", "halal", "stellat|stell[ae] michelin",
                                                   "all you can eat|ayce", "agriturism|masseri", "enotec|wine|vineri", r"pubs?\b|birrer", "paninotec|panin", "rosticc", "friggitor|fritt"))
# Le strade d'Italia, col numero o col CAP: «Via Verdi 1», «P.zza Verdi, 1/A», «Loc. Verdi snc», «S.P. 366», «Via Verdi - 73100 Lecce». Una via e basta no: PagineGialle ne ha un menu
_UNA_VIA = re.compile(r"(?P<prima>(?:(?:indirizzo|address|dove(?: si trova)?|info)\s?[:|]\s?)?\W{0,3}(?:si trova |ubicat[oa] )?(?:in )?)(?P<via>(?:(?:via|viale|v\.(?:le)?|vl\.|piazz(?:a|ale|etta)|p\.?(?:zza|za|le|tta)|corso|c\.so|vic(?:o|olo|oletto)|largo|l\.go|lung(?:omare|otevere|arno|adige|opo)|l\.mare|strada|str\.|s\.da|contrada|c\.da|"
                      r"localit[aà]|loc\.|frazione|fraz\.|borgata|corte|cortile|borgo|rione|riviera|riva|ripa|alzaia|circonvallazione|salita|discesa|calata|molo|traversa|litoranea|calle|campo|campiello|fondament[ae]|salizz?ada|galleria)"
                      r"\s.{2,60}?(?:[\s,.](?:n[.°º]?\s?)?(?:(?!20[23]\d\b)\d{1,4}(?:\s?/\s?\w{1,3}|-\d{1,3}\b|\s?(?:bis|ter)\b|[a-z](?:-[a-z]|\d{1,3})?\b)?|snc\b|s\.n\.c\.?)|(?=\s?[,–—-]\s?\d{5}\s[^\W\d]))|(?:cannaregio|dorsoduro|giudecca|castello|san marco|san polo|santa croce),?\s\d{1,4}\b|s\.?[ps]\.?\s\d{1,4}\b.{0,50}$))(?![\d€])(?P<poi>.{0,200})", _I)
_IL_PAESE_DOPO = re.compile(r"\s?[,–—-]?\s?(?:\d{5},?\s?(?:[–—-]\s?)?)?(?!(?i:tel|cel|info|orari|apert|chius|prezz|angolo|zona))[A-ZÀ-Þ][^\W\d_]{1,30}(?:(?:['’]|\s|-)(?:[A-ZÀ-Þ][^\W\d_]{0,30}|d[iae]|del(?:la|le|l)?|dei|in|a|al|sul|sulla|nell|la|lo)\b){0,5}(?:\s?\(\w\w\))?(?=\s?[.,;:()]|\s[–—-]|\s?(?i:tel|cel)|\s?$)")
# Quello che sta fra il nome e la via, o fra un locale e l'altro, e non e' un nome: «Suggerito», «2.1km», «(16)», «Tricase (LE)», «Indirizzo:», «Parcheggio»
_IN_MEZZO = re.compile(r"suggerito|sponsorizzato|\d{1,3}(?:[.,]\d)? ?km|\([^()]{1,200}\)|(?:foto|photo|credits?|courtesy)\b.{0,300}|[€£$]{1,4}|\d[.,]\d|[^\d(]{2,40} \(\w\w\)|.{1,90}:|(?:ristorante )?con giardino|parcheggio|area bimbi|consegna a domicilio|da asporto|"
                       r"tavoli all['’]aperto|ambiente climatizzato|aria condizionata|servizi per disabili|animali ammessi|musica dal vivo|karaoke|wi-?fi|buoni pasto|carte di credito|senza glutine|vista mare|aperto ora|altre sedi|fascia di prezzo", _I)
_NON_E_UN_NOME = re.compile(r"[€@|·»©]|www\.|\d[:.]\d\d\b|^chiusa\b|\b(?:chiuso|chiude|nessun\w|prenotazion\w|tutti i giorni|indicazioni|recension\w|segnala|cookie|privacy|p\.? ?iva|newsletter|redazione|contatti|sede legale)\b", _I)
_LA_CODA = re.compile(r"(?:\s\([^()]{0,200}\)|[\s,–-]{1,4}(?:s\.? ?(?:r\.? ?l|n\.? ?c|a\.? ?s|p\.? ?a)\.?(?: ?[su]\.?)?|& ?c\.?)){1,3}$", _I)   # «Verdolini S.r.l.»: il punto non e' la fine di una frase. «Verdolini (cucina di pesce, piatti senza glutine)»
_IL_PREZZO = re.compile(r"([€£$]{1,4})$|prezz\w medi\w ?:? ?(\d{1,3}(?: ?[-–/] ?\d{1,3})? ?(?:€|euro))", _I)
_UN_VOTO = re.compile(r"\d[.,]\d")
_DI_TUTTO = re.compile(r"\b(?:ristoranti|trattorie|osterie|bar|locali)(?:,| e| ed| &) (?!ost)\w{1,20}erie\b|\b(?!ost)\w{1,20}erie(?:,| e| ed| &) (?:ristoranti|trattorie|osterie|bar|locali)\b")   # «Ristoranti, pizzerie e pub di Lecce» non e' una pagina di pizzerie
_LISTA_DI_DITTE = re.compile(r"[–-] \d{5} .{2,40} \(\w\w\)$")   # «Via Verdi, 1 - 73100 Lecce (LE)»: PagineGialle, dove tutto quello che sta sotto fino al nome dopo e' suo
_LE_SUE_ORE = re.compile(r"(?:orari\w?|apert[oi]|chius[oi]|chiusura)\b.{0,100}(?:\d|lun|mar|mer|gio|ven|sab|dom).{0,60}", _I)
# Quello che ha chiesto e che in un elenco spesso non c'e': se manca si dice, o l'AI lo da' per vero
_QUANDO_CI_VA = re.compile(r"\b(?:apert\w|stasera|oggi|domani|lunedi|martedi|mercoledi|giovedi|venerdi|sabato|domenica|capodanno|natale|vigilia|pasqua|pasquetta|ferragosto)\b")
_CHE_COSA_HA = tuple(re.compile(rf"\b(?:{c})") for c in (r"vista(?: mare| lago)?\b|panoram\w+", r"terrazz\w+", r"giardin\w+", r"parcheggi\w*", r"bambin\w", r"can[ei]\b", r"romantic\w+", r"tranquill\w", r"economic\w+"))
_FARMACIE = re.compile(r"\bfarmaci[ae]\b")
_DI_TURNO = re.compile(r"\b(?:turno|apert[aeo]|aprono|orar[io]{1,2}|nott[ei]|notturn[aeo]|stanotte|oggi|domani|adesso|festiv[aoi])\b")
# farmaciediturno.org, una riga per ogni pezzo: il nome, la via, «73100», il paese, «(», «LE», «)», «Apertura: …», «Turno*: …» o «CHIUSA»
_UNA_FARMACIA = re.compile(r"\n(?P<nome>[^\n]{2,60})\n(?P<via>[^\n]{4,90})\n\d{5}\n(?P<citta>[^\n]{2,40})\n\(\n\w\w\n\)\n(?P<ore>(?:(?!Telefono\n)[^\n]{3,160}\n){1,6})Telefono\n(?P<tel>\+?[\d\s./-]{6,20}\n)?")
_TUTTO = re.compile(r"\b(?:calendario|fixtures?|calendar|tutt[eio]|complet[oa]|all)\b")
_QUANDO_PARTE = re.compile(r"\b(?:prim[oi]|ultim[oi]|prossim[oi]|a che ora|che ore|mattina|stamattina|pomeriggio|sera|stasera|notte|(?:alle|dalle|dopo le|verso le|entro le|prima delle) \d{1,2}|next|last|first|morning|evening|quanto costa)\b")


# Nomi di paesi che sono anche parole: «in centro», «sul porto», «prima del cinema», «senza noci» no, «a Porto Cesareo» si'
_ANCHE_PAROLE = frozenset("""centro citta paese piazza strada viale stazione parco mercato duomo palazzo porto porta castello villa sala sale campagna isola lido golfo colli colle valle casale cascina grotta grotte rocca torre ponte monte monti bosco campo campi campagna riva terme vigna prato
 bella dolce forte nuovo nova bianco nera male san santo santa sant classe crema noto mele noci limone pino castagna acqua piscina pietra stella rosa fiera mostra fontana pizzo punta marina serra pace corso piano terzo quarto quattro sesto settimo capo passo segno meta colonna casella finale fermata termini
 calde prima dell guarda chiusa chiusi osteria anna alice paola vittoria martina salve somma muro nave arco""".split())


def _un_paese(p: str) -> bool:
    return p in _PAESI or p in _POSTI or p in _IN_ITALIANO


def _paesi_detti(d: str) -> list[str]:
    """«a Lecce», «a Santa Cesarea Terme», «a Reggio Emilia»: con la parola dopo, quando la prima da sola non dice quale."""
    detti, fino = [], 0
    for m in re.finditer(r"[a-z]{4,}|\bsan\b", d):
        if m.start() < fino or not _un_paese(p := m[0]) or p in _ANCHE_PAROLE and p[:3] != "san" and not d.endswith((" a ", " ad ", " di "), 0, m.start()):
            continue
        intero = re.compile(r"(?:san|santa|santo|sant|porto|torre|castel|marina|villa|reggio) (?:(?:d\w{1,4}|nell) )?[a-z]{4,}").match(d, m.start())
        fino = intero.end() if intero else m.end()
        if not _FESTA.match(d[m.start():fino]):
            detti.append(d[m.start():fino])
    return detti


def _ha_un_nome(d: str) -> bool:
    """«La pizzeria Verdolini», «trattoria da Gino»: e' una sola, e si chiama cosi'."""
    for m in re.finditer(rf"\b{_LOCALE}(?=(?P<dopo>(?:[ .-]\w{{1,40}}){{1,5}}))", d):   # anche «trattoria-verdolini-lecce.it»
        dopo = next((p for p in re.findall(r"\w+", m["dopo"]) if p not in _ARTICOLI), "")
        if dopo and (_COL_SUO_ARTICOLO.match(m["dopo"].strip()) or not (_COM_E.fullmatch(dopo) or re.fullmatch(_LOCALE, dopo) or dopo in _VUOTE or dopo in _DI_OGNUNO or _un_paese(dopo) and dopo not in _ANCHE_PAROLE)):
            return True
    return False


def _tipo(domanda: str) -> str:
    d = " ".join(re.sub(r"['’]", " ", _piatto(domanda)).split())
    if _CLASSIFICA.search(d):
        return "" if _SUE_COSE.search(d) or _COME_FUNZIONA.search(d) else "classifica"
    if _NUMERI.search(d):
        return "numeri"
    if _VIAGGI.search(d):
        return "viaggi" if _ORARI_DEL_VIAGGIO.search(d) and not _ALTRO_DEL_VIAGGIO.search(d) else ""
    if _FARMACIE.search(d) and _DI_TURNO.search(d):
        return "farmacie"
    if _PARTITE.search(d) and _SPORT.search(d):
        return "" if _DI_QUELLA_PARTITA.search(d) and not _TANTE_PARTITE.search(d) else "partite"
    if _RECAPITI.search(d) and not _ALTRO_CHE_RECAPITI.search(d) and any(p in _PAESI or p in _IN_ITALIANO for p in d.split() if len(p) > 3):   # «segna il dentista alle 9» non cerca nessuno
        return "recapiti"
    if _RISTORANTI.search(d) and not _ALTRO_CHE_RISTORANTI.search(d) and (_AGRITURISMO_A_TAVOLA.search(d) or not _ANNUNCI.search(d)) and _paesi_detti(d) and not _ha_un_nome(d):
        return "ristoranti"
    return "annunci" if _ANNUNCI.search(d) and not _ALTRO_CHE_ANNUNCI.search(d) else ""


def lo_vuole(domanda) -> bool:
    return isinstance(domanda, str) and bool(_tipo(domanda[:300]))


# Per ogni elenco: quante righe senza dati possono stare in mezzo, quanti dati ci vogliono, quante righe sopra al primo dato gli appartengono.
_COME_SONO = {"classifica": (2, 8, 2), "numeri": (1, 15, 3), "partite": (8, 4, 4), "viaggi": (7, 4, 2), "annunci": (13, 3, 5), "recapiti": (9, 3, 6)}


_UN_VALORE = re.compile(r"\d[\d.,]*")
_LA_SUA_MISURA = re.compile(r"€|euro|m²|mq|m2|%|km", _I)
_TAGLIATE = re.compile(r"local|bagn|camer|stanz|piano|pian", _I)


def _unite(righe: list[str]) -> list[str]:
    """«€», «600», «60», «m²», «2», «local», «i»: sui siti di case un annuncio e' scritto cosi', una cella per riga. -> «€ 600», «60 m²», «2 locali»."""
    fuori, i, e = [], 0, lambda j, regola: j < len(righe) and regola.fullmatch(righe[j])  # noqa: E731
    while i < len(righe):
        r, dopo = righe[i], righe[i + 1] if i + 1 < len(righe) else ""
        sua = e(i, _UN_VALORE) and e(i + 1, _LA_SUA_MISURA) and not (dopo in ("€", "Euro", "euro") and e(i + 2, _UN_VALORE) and not e(i + 3, _LA_SUA_MISURA))   # «1», «€», «420»: l'euro e' del 420, e l'1 e' il bagno
        if r in ("€", "Euro", "euro") and _UN_VALORE.fullmatch(dopo) or sua:
            r, i = f"{r} {dopo}", i + 1
        elif _UN_VALORE.fullmatch(r) and _TAGLIATE.fullmatch(dopo) and i + 2 < len(righe) and len(righe[i + 2]) == 1:
            r, i = f"{r} {dopo}{righe[i + 2]}", i + 2
        fuori.append(r)
        i += 1
    return fuori


def _senza_doppi(righe: list[str]) -> list[str]:
    """Certe pagine hanno ogni voce due volte di seguito, una per il telefono e una per il computer (sscnapoli.it, rentola.it)."""
    fuori: list[str] = []
    for r in righe:
        fuori.append(r)
        for lunga in range(3, 25):
            if len(fuori) >= 2 * lunga and fuori[-lunga - 1] == r and fuori[-lunga:] == fuori[-2 * lunga:-lunga]:
                del fuori[-lunga:]
                break
    return fuori


def _di_fila(righe: list[str]) -> set[int]:
    """Le righe che contano e basta: i giorni di un calendarietto, i numeri di pagina. Uno, due, tre, quattro, cinque, uno sotto l'altro."""
    fuori, i = set(), 0
    numero = [int(r) if len(r) < 4 and r.isdecimal() else None for r in righe]
    while i < len(righe):
        j = i
        while j + 1 < len(righe) and numero[j] is not None and numero[j + 1] == numero[j] + 1:
            j += 1
        if j - i >= 4:
            fuori.update(range(i, j + 1))
        i = j + 1
    return fuori


def _dati(righe: list[str], tipo: str, domanda: str) -> list[int]:
    """Quanti dati di quel tipo ci sono in ogni riga."""
    contano = _di_fila(righe)
    if tipo in ("classifica", "numeri"):   # «1 | Lazio | 42 | 16», o una cella per riga: «Bari», «71», «65», «20»…
        fuori = []
        for i, r in enumerate(righe):
            celle = [c.strip() for c in r.split("|")] if "|" in r else r.split()
            quanti = sum(1 for c in celle if _NUMERO.fullmatch(c.strip("()")))
            fuori.append(quanti if i not in contano and (quanti == len(celle) or quanti >= (2 if tipo == "classifica" else 5) and _LETTERE.search(r) and ("|" in r or not _UNA_DATA.search(r))) else 0)
        return fuori
    if tipo == "annunci":
        return [min(2, len(_EURO.findall(r))) for r in righe]
    if tipo == "recapiti":   # il numero di una ditta, ripetuto sei volte nella sua pagina, non e' un elenco
        visti, fuori = set(), []
        for r in righe:
            nuovi = set() if len(r) > 200 or _NON_E_UN_RECAPITO.search(r) else {re.sub(r"\D", "", m[0])[-9:] for m in _UN_RECAPITO.finditer(r)} - visti
            visti |= nuovi
            fuori.append(min(2, len(nuovi)))
        return fuori
    fuori = [len(_UN_ORA.findall(r)) for r in righe]
    if tipo == "partite" and _DI_PRIMA.search(domanda):   # «risultati serie A»: 2 - 1
        return [n or len(_UN_RISULTATO.findall(r)) for n, r in zip(fuori, righe)]
    if tipo == "partite" and re.search(r"\b(?:calendario|fixtures?)\b", domanda):   # le gare di un mondiale: la data, e l'ora non c'e' ancora
        return [n or int(" | " in r and bool(_UNA_DATA.search(r))) for n, r in zip(fuori, righe)]
    return fuori


def _il_piu_vicino(g: int, mese: int, anno: int, a_che: date) -> date | None:
    giorni = []
    for a in ([anno + (2000 if anno < 100 else 0)] if anno else [a_che.year - 1, a_che.year, a_che.year + 1]):
        try:
            giorni.append(date(a, mese, g))
        except ValueError:
            continue
    return min(giorni, key=lambda x: abs((x - a_che).days), default=None)


def _quando(riga: str, a_che: date) -> date | None:
    """Il giorno scritto in una riga; senza l'anno, il piu' vicino a quello di prima (o a oggi)."""
    if not (m := _UNA_DATA.search(riga)):
        return None
    giorno, mese, anno = m["g0"] or m["g"] or m["g2"] or m["g3"], m["m0"] or m["m"] or m["m1"], m["b0"] or m["a"] or m["a1"] or m["b"] or m["b3"]
    return _il_piu_vicino(int(giorno), int(mese) if mese else _MESI[_piatto(m["n"] or m["n3"])[:3]], int(anno or 0), a_che)


_NON_E_IL_GIORNO = re.compile(r"\b(?:in vigore|aggiornat\w|aggiornament\w|pubblicat\w|valid\w{1,3}|dal\b.{1,40}\bal|fino al|updated|published|copyright)\b|©", _I)   # «Orario in vigore dal 13 dicembre 2026 al 12 giugno 2027»


def _gia_passati(righe: list[str], oggi: date, partite: bool = False) -> list[bool]:
    """Le righe che stanno sotto a un giorno gia' passato: davanti a chi chiede la prossima giornata non ci vanno. Il mese puo' essere il titolo, e il giorno una riga da solo.
    Una data sola, in tutta la pagina, e' quella dell'articolo o dell'aggiornamento: non dice che le partite sono finite. Lo dicono i risultati: «domenica 20 dicembre», e sotto «Lecce | 2-1 | Bari» (31/12/2026)."""
    fuori, passato, mese, anno, ultimo, visti, contano = [], False, 0, 0, oggi, set(), _di_fila(righe)
    for i, r in enumerate(righe):
        giorno = None
        if m := _SOLO_IL_MESE.fullmatch(r):
            if i + 1 not in contano:   # «Dicembre 2026», e sotto 1, 2, 3…: il calendarietto del sito
                mese, anno = _MESI[_piatto(m[1])[:3]], int(m[2] or 0)
                primo = _il_piu_vicino(1, mese, anno, ultimo)
                passato = (primo + timedelta(32)).replace(day=1) <= oggi
        elif len(r) <= 90 and not _NON_E_IL_GIORNO.search(r):
            giorno = _quando(r, ultimo) or (_il_piu_vicino(int(r), mese, anno, ultimo) if mese and re.fullmatch(r"[0-9]{1,2}", r) and 0 < int(r) < 32 and i not in contano and not (i and righe[i - 1].isdecimal()) else None)
        if giorno:
            passato, ultimo = giorno < oggi, giorno
            visti.add(giorno)
        elif re.fullmatch(r"(?i)(ieri|yesterday)|oggi|domani|dopodomani|today|tomorrow", r):
            passato = r.lower() in ("ieri", "yesterday")
            visti.add(r.lower())
        fuori.append(passato)
    finite = partite and sum(p and bool(_UN_RISULTATO.search(r)) for p, r in zip(fuori, righe)) > 2
    return fuori if len(visti) > 1 or mese or finite else [False] * len(righe)


# I pulsanti e le scritte del sito che tornano sotto a ogni voce
_PULSANTI = re.compile(r"(?:in programma|da giocare|now(?: tv)?|dettagli\w*|vedi\b.{0,24}|candidati\b.{0,20}|salva\b.{0,20}|condividi|preferit[oi]|aggiungi a.{0,24}|contatta\w*|chiama\w*|scopri\b.{0,24}|mostra\b.{0,24}|prenota\b.{0,16}|acquista\b.{0,16}|"
                       r"ti interessa\??|invia (?:un )?messaggio|i miei preferiti|ricerche salvate|visti di recente|esci|accedi|registrati|log ?in|iscriviti.{0,24}|scarica (?:l'app|il calendario).{0,8}|(?:maggiori |più |piu )?info\w*|leggi (?:tutto|di più)|nuovo|sponsorizzato|annuncio|visita|messaggio|telefono|whatsapp|foto|mappa|planimetria|virtual tour|\d{1,3} foto|logo|image|immagine|pubblicità|continua|segui|quote|statistiche|highlights|biglietti|tickets?)", _I)
_ALTRI_PULSANTI = re.compile(r"(?:chiedi (?:un )?preventivo|richiedi (?:un )?preventivo|scrivici|portami l[iì]|vai a maps|sito(?: web)?|e-?mail|telefono:?|indirizzo:?|contatti:?|\d{1,3}(?:[.,]\d)? ?km|\(\d{1,5}\)|h24|oggi:?|apri mappa|indicazioni|scheda|navigatore|servizi|orario)", _I)
_IN_TV = re.compile(r"(?:dazn|sky(?: sport)?(?: \d{1,3})?|prime video)", _I)


def _di_troppo(riga: str, volte: int, tipo: str, in_tv: bool) -> bool:
    if not re.search(r"[^\W_]", riga) or _PULSANTI.fullmatch(riga) or not in_tv and _IN_TV.fullmatch(riga):
        return True
    if tipo == "recapiti":   # la descrizione della ditta: senza, ce ne stanno il doppio
        return len(riga) > 90 and not _UN_RECAPITO.search(riga) and not re.search(r"\b\d{5}\b", riga) or bool(_ALTRI_PULSANTI.fullmatch(riga))
    if tipo != "annunci":   # il nome di una squadra torna in ogni partita, e quello di un treno in ogni riga
        return False
    return volte > 3 and len(riga) < 40 and not (_EURO.search(riga) or re.search(r"\d", riga)) or len(riga) > 90 and not _EURO.search(riga)   # la descrizione dell'annuncio: coi suoi quattro righi per casa ce ne stavano due


def _corta(riga: str, tipo: str) -> str:
    massimo = 110 if tipo == "annunci" else 160
    return riga if len(riga) <= massimo else riga[:massimo].rsplit(" ", 1)[0].rstrip(" ,;:-–") + "…"


def _parole(domanda: str) -> tuple[list[str], list[str]]:
    """(le parole che dicono qualcosa, quelle solo sue): «classifica», «lecce», e «lecce»."""
    tutte = [p for p in dict.fromkeys(re.findall(r"[^\W_]+", _piatto(domanda))) if len(p) > 3 and p not in _VUOTE and not p.isdecimal()]
    return tutte, [p for p in tutte if p not in _DI_OGNUNO]


def _c_e(parola: str, testo: str) -> bool:
    altra = _IN_INGLESE.get(parola) or _IN_ITALIANO.get(parola)   # «trains from Rome to Florence», e la pagina e' in italiano
    return bool(re.search(rf"\b{re.escape(parola[:6])}" + (rf"|\b{altra}\b" if altra else ""), testo))


def _compatta(righe: list[str]) -> list[str]:
    """Una tabella senza la colonna che dice sempre la stessa parola («confermato», ventiquattro volte), e senza quelle dopo la decima (la classifica in casa e fuori)."""
    celle = [r.split(" | ") for r in righe]
    lunghe = [len(c) for c in celle]
    quante = max(set(lunghe), key=lunghe.count, default=0)
    uguali = [c for c in celle if len(c) == quante]
    if quante < 3 or len(uguali) < 5:
        return righe
    via = {i for i in range(quante) if i >= 10 or len({c[i] for c in uguali[1:]}) == 1 and _LETTERE.search(uguali[1][i]) and len(uguali[1][i]) > 5}
    return [" | ".join(x for i, x in enumerate(c) if i not in via) if len(c) == quante else r for c, r in zip(celle, righe)] if via else righe


def _da_che_ora(domanda: str) -> int:
    if m := re.search(r"\b(dopo le|dalle|dalle ore|after|alle|verso le)\s(\d{1,2})\b", domanda):   # «ho il treno alle 9»: da quello di poco prima
        return max(0, int(m[2]) - (m[1] in ("alle", "verso le")))
    return 17 if re.search(r"\b(?:stasera|sera|serale|evening|tonight)\b", domanda) else 12 if re.search(r"\b(?:pomeriggio|afternoon)\b", domanda) else 0


def _dal_primo_all_ultimo(righe: list[str]) -> bool:
    """I risultati vanno dal piu' vecchio al piu' nuovo? Altri siti mettono l'ultima giornata in cima."""
    if not (con := [i for i, r in enumerate(righe) if _UN_RISULTATO.search(r)]):
        return False
    prima, giorni = date(2000, 1, 1), []
    for r in righe[:con[-1] + 1]:
        if len(r) <= 90 and (g := _quando(r, giorni[-1] if giorni else prima)):
            giorni.append(g)
    giornate = [int(m[1] or m[2]) for r in righe[:con[-1] + 1] if (m := re.search(r"\bgiornata\s(\d{1,2})\b|\b(\d{1,2})[ªa°^]?\sgiornata\b", _piatto(r)))]
    return giornate[-1] > giornate[0] if len(giornate) > 1 else len(giorni) > 1 and giorni[-1] > giorni[0]


def _quello_che_ci_sta(righe: list[str], sopra: int, limite: int, stacco: int, tipo: str, domanda: str, sue: list[str]) -> list[str]:
    """L'elenco e' piu' lungo dello spazio: le prime righe, e in fondo si dice che continua. Se ha chiesto l'ultimo, la sera, o il Venezia che sta piu' giu', si tengono quelle che ha chiesto."""
    limite -= len(CONTINUA) + 2 * stacco + 2

    def le_prime(da: int, spazio: int) -> int:
        a = da
        while a < len(righe) and (spazio := spazio - len(righe[a]) - stacco) >= 0:
            a += 1
        return a
    testa, spazio_testa = righe[:sopra], sum(len(r) + stacco for r in righe[:sopra])
    if _IN_FONDO.search(domanda) and tipo in ("viaggi", "classifica") or tipo == "partite" and _DI_PRIMA.search(domanda) and _dal_primo_all_ultimo(righe):
        if tipo == "partite":   # «risultati serie A»: la pagina parte da agosto e arriva a maggio, e l'ultima giornata giocata sta nel mezzo
            righe = righe[:max(i for i, r in enumerate(righe) if _UN_RISULTATO.search(r)) + 3]
        da, resta = len(righe), limite - spazio_testa
        while da > sopra and (resta := resta - len(righe[da - 1]) - stacco) >= 0:
            da -= 1
        return [*testa, "…", *righe[da:]]
    if tipo == "viaggi" and (ora := _da_che_ora(domanda)):
        ore = {i: int(re.match(r"\d+", m[0])[0]) for i in range(sopra, len(righe)) if (m := _UN_ORA.search(righe[i]))}
        if len(coppie := [i for i in ore if i + 1 in ore and i - 1 not in ore]) > 2:   # «04:47», «15:45», la stazione, «10:58»: parte, arriva, e quanto ci mette. Conta quando parte
            ore = {i: ore[i] for i in coppie}
        da = next((i for i, h in ore.items() if h >= ora), 0)
        if da > sopra:
            a = le_prime(da, limite - spazio_testa)
            return [*testa, "…", *righe[da:a], *([CONTINUA] if a < len(righe) else [])]
    fine = le_prime(0, limite)
    piatte = _piatto("\n".join(righe[:fine]))
    manca = next((i for i in range(fine, len(righe)) if any(not _c_e(p, piatte) and _c_e(p, _piatto(righe[i])) for p in sue)), 0)
    if manca:   # «com'e' messo il Venezia?»: le prime, e poi la sua riga con quelle intorno
        da = max(fine, manca - 2)
        a = le_prime(da, limite // 3)
        prime = le_prime(0, limite - sum(len(r) + stacco for r in righe[da:a]) - 2 * stacco)
        return [*righe[:prime], "…", *righe[da:a], *([CONTINUA] if a < len(righe) else [])]
    return [*righe[:fine], CONTINUA]


def _farmacie(testo: str) -> tuple[float, str]:
    """Chi e' di turno e chi e' aperta, con la via, le ore e il telefono. A chi chiedeva «farmacia di turno Lecce domattina» arrivavano solo il titolo della pagina e i suoi pulsanti (31/12/2026)."""
    di_quando = re.search(r"\n(Turni e orari di apertura di [^\n]{4,80})\n", testo[:4000])
    if not di_quando or not (tutte := list(_UNA_FARMACIA.finditer(testo))):
        return 0.0, ""
    voci = []
    for m in tutte:
        ore = " ".join(m["ore"].split())
        if "CHIUSA" in ore or not re.search(r"\d:\d\d|Tutto il giorno", ore):
            continue
        turno, apre = re.search(r"Turno\*?: ?([^*]{4,60}?)(?= \*|$| Apertura)", ore), re.search(r"Apertura: ?([\d: e-]{9,60})", ore)
        voci.append((not turno, f"{m['nome']}, {m['via']}, {m['citta']}: " + "; ".join(x for x in (f"di turno {turno[1].strip()}" if turno else "", f"aperta {apre[1].strip()}" if apre else "", f"tel. {m['tel'].strip()}" if m["tel"] else "") if x)))
    voci.sort(key=lambda v: v[0])
    righe, spazio = [di_quando[1]], QUANTO - len(di_quando[1])
    for _di_turno, v in voci:
        if (spazio := spazio - len(v) - 3) < 60:
            righe.append(CONTINUA)
            break
        righe.append(v)
    chiuse = len(tutte) - len(voci)
    return 9.0, "\n    ".join([*righe, *([f"(le altre {chiuse} risultano chiuse)"] if chiuse > 1 else [])])


def _il_nome(riga: str) -> str:
    """«1. Trattoria Verdolini S.r.l. — la regina del pesce» -> «Trattoria Verdolini»; "" se non puo' essere un nome."""
    nome = _LA_CODA.sub("", re.sub(r"^(?:[^\w«\"'‘“]++|\d{1,2}(?:[.)]|\s?[–—-])\s)++", "", riga.split(" — ")[0]))
    va_bene = 1 < len(nome) <= 70 and re.match(r"[«\"'‘“]?[A-ZÀ-Þ0-9]", nome) and re.search(r"[^\W\d_]{2}", nome) and nome[-1] not in ".:,;?!(" and not any(x.fullmatch(nome) for x in (_IN_MEZZO, _PULSANTI, _ALTRI_PULSANTI)) and not any(x.search(nome) for x in (_NON_E_UN_NOME, _UN_RECAPITO))
    return nome if va_bene else ""


def _le_vie(righe: list[str]) -> list[tuple[int, str, str, str]]:
    """(che riga e', la via, il paese, il resto della riga). La Guida Michelin nell'elenco non ha le vie: «Napoli, Italia», e sotto «€€»."""
    vie = []
    for i, r in enumerate(righe):
        if m := _UNA_VIA.match(r[:200]):
            paese = _IL_PAESE_DOPO.match(m["poi"]) or re.match(r"(?:[–-]\n)?\d{5}[\n ][^\n\d]{2,40}(?:\n\(\w\w\))?", "\n".join(righe[i + 1:i + 6]))   # «Via Verdi 1», e sotto «73100», «Lecce», «(LE)»
            if paese or m["prima"] or re.match(r"\s?(?:[,;.()–—-]|tel\b|$)", m["poi"], _I):   # «via libera a 3 ristoranti» no
                vie.append((i, m["via"], " ".join(paese[0].split()).strip(" ,–—-") if paese else "", m["poi"]))
        elif re.fullmatch(r"[^,\d]{2,40}, [A-ZÀ-Þ][^,\d]{3,20}", r) and re.fullmatch("[€£$]{1,4}", "".join(righe[i + 1:i + 2])):
            vie.append((i, "", r.split(",")[0], ""))
    return vie


def _i_locali(righe: list[str]) -> list[tuple[int, int, int, str, str, str, str, int]]:
    """Ogni locale della pagina: da che riga comincia, dove finisce il nome, dov'e' la via, il nome, la via, il paese, il resto di quella riga, dove finisce. Si parte dalla via, e il nome e' il primo che le sta sopra: ogni sito li mette a modo suo."""
    vie, locali, fine = _le_vie(righe), [], 0
    sopra = Counter(r for r, _via in {(righe[i - 1], via) for i, via, *_ in vie if i} if not _IN_MEZZO.fullmatch(r))
    generi = {r for r, n in sopra.items() if n > 1}
    genere = sum(sopra[r] for r in generi) * 2 > sopra.total()   # PagineGialle: fra il nome e la via c'e' sempre «Ristoranti»
    for i, via, paese, poi in vie:
        j = i - 1 - genere
        while j >= max(fine, i - 9) and (_IN_MEZZO.fullmatch(righe[j]) or (righe[j][0].islower() if genere else len(_LA_CODA.sub("", righe[j][:400])) > 90 or _LA_CODA.sub("", righe[j])[-1:] in (".", "(") or j + 1 < i and righe[j + 1][0] in ",;.)")):   # i chilometri, «Suggerito», la descrizione, anche spezzata da un link
            paese = righe[j] if re.search(r" \(\w\w\)$", righe[j]) else paese
            j -= 1
        if j >= max(fine, i - 9):
            da = j - (genere and " " not in righe[j] and j > fine and bool(_il_nome(righe[j - 1])))   # e l'ultima parola del nome sta da sola: «Trattoria Pizzeria», e sotto «Verdolini»
            if nome := _il_nome(" ".join(righe[da:j + 1])):
                locali.append((da, j + 1, i, nome, via, paese, poi))
        fine = i + 1
    fuori = []
    for n, x in enumerate(locali):
        fino = min(locali[n + 1][0] if n + 1 < len(locali) else len(righe), x[2] + 14)
        # Comincia un altro, con una via che non si e' capita: il telefono che viene dopo e' il suo
        fuori.append((*x, next((k for k in range(x[2] + 1, fino) if genere and righe[k] in generi or re.match(r"(?:indirizzo|dove si trova)\b", righe[k], _I)), fino)))
    return fuori


def _le_voci(righe: list[str], domanda: str, detto: list[re.Pattern], chieste: list[tuple[re.Pattern, str]]) -> list[dict]:
    """Di ogni locale la riga da scrivere, e quello che serve per scegliere: se sta nel paese detto, di che provincia e', se la pagina gli da' quello che ha chiesto."""
    locali, visti, voci = _i_locali(righe), set(), []
    sopra = bool(locali and locali[0][0] and _UN_VOTO.fullmatch(righe[locali[0][0] - 1]))   # GialloZafferano il voto lo mette sopra al nome
    for da, dopo, i, nome, via, paese, poi, fino in locali:
        chi = {_piatto(via or nome), " ".join([_piatto(nome), *re.findall(r"\d+", via)])}   # «Via Rossi Mario, 21» e «Via Mario Rossi 21»
        if chi & visti or any(x.fullmatch(_piatto(nome)) for x in detto):   # «Lecce», e sotto la via: e' la pagina di una catena
            continue
        visti |= chi
        sue = [r for r in (poi[:90], *righe[da - sopra:i], *righe[i + 1:fino - sopra]) if len(r) <= 130]
        tel, voto, prezzo = (next((x for r in sue if len(r) <= 90 and not _NON_E_UN_RECAPITO.search(r) and (x := cerca(r))), None) for cerca in (_UN_RECAPITO.search, _UN_VOTO.fullmatch, _IL_PREZZO.match))
        prezzo = (prezzo[1] or prezzo[2]) if prezzo else ""
        cucina = next((sue[k + 2] for k in range(len(sue) - 2) if sue[k] == prezzo and sue[k + 1] == "·" and len(sue[k + 2]) < 50), "")
        ore = next((r for r in sue if _LE_SUE_ORE.fullmatch(r)), "") if _QUANDO_CI_VA.search(domanda) else ""
        # Quello che la pagina racconta di lui, e non di quello che viene dopo. Che si chiami «Il Giardino» non vuol dire che ce l'abbia
        sotto = righe[i + 1:fino] if _LISTA_DI_DITTE.search(righe[i]) else [r for r in righe[i + 1:min(fino, i + 7)] if len(r) > 60 and not _LE_SUE_ORE.fullmatch(r)][:1]
        racconta = _piatto(" ".join([*righe[dopo:i], cucina, *sotto]))
        ha = [parola for cosa, parola in chieste if cosa.search(racconta)]
        dati = "; ".join(x for x in (f"tel. {tel[0].strip()}" if tel else "", f"voto {voto[0]}" if voto else "", prezzo, cucina, ore, *ha) if x)
        dove = _piatto(paese)
        voci.append({"riga": ", ".join(x for x in (nome, via, re.sub(r"^\d{5},?\s*", "", paese)) if x) + (f": {dati}" if dati else ""), "dice": f"{_piatto(' '.join(righe[da:dopo]))} {racconta}", "tel": tel, "prezzo": prezzo, "ore": ore, "ha": ha,
                     "qui": sum(bool(x.search(dove)) for x in detto), "provincia": "".join(re.findall(r"\((\w\w)\)", paese)), "si sa": not via or bool(re.search(r"\d{5}|\(\w\w\)", paese)) or any(p in _POSTI for p in dove.split())})   # «Fuorigrotta» non e' un altro paese
    return voci


def _ristoranti(testo: str, domanda: str) -> tuple[float, str]:
    """Una riga per locale: il nome, la via, il paese, il telefono, il voto, il prezzo, la cucina, e quello che ha chiesto (la terrazza, il giardino) se la pagina lo dice.
    Letti il 31/12/2026: PagineGialle, GialloZafferano, la Guida Michelin, e le guide di sette siti."""
    righe = [r for riga in testo[:60_000].split("\n") if (r := " ".join(riga.split()))][:6_000]
    paesi, cucine, chieste = _paesi_detti(domanda), [c for c in _CUCINE if c.search(domanda)], [(c, x[0]) for c in _CHE_COSA_HA if (x := c.search(domanda))]
    detto = [re.compile(rf"\b(?:{p.replace(' ', r'\W{1,3}(?:\w{1,4}\W{1,3})?')}|{_IN_INGLESE.get(p) or _IN_ITALIANO.get(p) or p})\b") for p in paesi]
    if len(voci := _le_voci(righe, domanda, detto, chieste)) < 3:   # la pagina di un ristorante solo
        return 0.0, ""
    titolo = _piatto(righe[0][:300])
    tutta_sua = not cucine or all(c.search(titolo) for c in cucine) and sum(bool(c.search(titolo)) for c in _CUCINE) < 3 and not _DI_TUTTO.search(titolo)
    nel_titolo = any(x.search(titolo) for x in detto) and not {*_paesi_detti(titolo)} - {*paesi, *_INTORNO}   # chi non dice il paese e' di quello del titolo, se il titolo ne dice uno solo
    voci = [v for v in voci if tutta_sua or all(c.search(v["dice"]) for c in cucine)]
    massimo, regione = max((v["qui"] for v in voci), default=0), any(p in _INTORNO or p in ("salento", "cilento", "versilia") for p in paesi)
    qui = [v["qui"] == massimo if v["qui"] else nel_titolo and (not v["si sa"] or regione and not massimo) for v in voci]
    if not any(qui):
        return 0.0, ""
    li = [v for v, si in zip(voci, qui) if si]
    if len(li) < 5 or re.search(r"\b(?:vicin\w|zona|dintorni|provincia|nei pressi)\b", domanda):
        province = {v["provincia"] for v in li} - {""}
        li += [v for v, si in zip(voci, qui) if not si and v["provincia"] in province]
    if re.search(r"\b(?:economic\w{1,2}|spend\w+ poco|poco prezzo|low cost|cheap)\b", domanda):
        li.sort(key=lambda v: len(v["prezzo"]) if v["prezzo"][:1] in ("€", "£", "$") else 9)
    li.sort(key=lambda v: -len(v["ha"]))
    manca = ["gli orari"] * bool(_QUANDO_CI_VA.search(domanda) and not any(v["ore"] for v in li)) + [p for c, p in chieste if not (c.search(titolo) or any(p in v["ha"] for v in li) or p[:6] == "econom" and ("poco" in titolo or any(v["prezzo"] for v in li)))]
    in_fondo = [f"(qui non c'e' scritto: {', '.join(manca)}. Non darlo per certo)"] if manca else []
    fuori, spazio = [_corta(righe[0], "annunci")], QUANTO - len(righe[0][:110]) - sum(len(x) + 5 for x in in_fondo)
    for v in li:
        if (spazio := spazio - len(v["riga"]) - 5) < 50:
            fuori.append(CONTINUA)
            break
        fuori.append(v["riga"])
    return 1.5 + min(len(li), 15) / 5 + tutta_sua + sum(bool(v["tel"]) for v in li) / len(li), "\n    ".join([*fuori, *in_fondo])


def trova(testo, domanda, oggi: date) -> tuple[float, str]:
    """(quanto vale, l'elenco) preso da una pagina gia' letta. (0, "") = la domanda non vuole un elenco, o qui non c'e'."""
    if not isinstance(testo, str) or not isinstance(domanda, str) or not (tipo := _tipo(domanda[:300])):
        return 0.0, ""
    if tipo == "farmacie":
        return _farmacie(f"\n{testo[:120_000]}\n")
    chiede = " ".join(re.sub(r"['’]", " ", _piatto(domanda[:300])).split())
    if tipo == "ristoranti":
        if (letto := _ristoranti(testo, chiede))[0] or not _AGRITURISMO_A_TAVOLA.search(chiede):
            return letto
        tipo = "annunci"   # gli agriturismi coi prezzi per notte: la pagina non ha le vie, ma i nomi e i paesi si'
    righe = _unite([r for riga in testo[:60_000].split("\n") if (r := " ".join(riga.split()))][:6_000])   # la pagina vera piu' lunga ne ha duemila; trentamila righe di un numero solo: mezzo secondo
    titolo, tutto = _piatto(righe[0][:300]) if righe else "", _piatto("\n".join(righe))
    parole, sue = _parole(domanda[:300])
    in_pagina = {p: 1 if _c_e(p, titolo) else .6 if _c_e(p, tutto) else 0 for p in parole}
    conta: dict[str, int] = {}
    for r in righe:
        conta[r] = conta.get(r, 0) + 1
    if tipo in ("annunci", "partite", "viaggi", "recapiti"):
        in_tv = bool(_DOVE_LI_VEDE.search(chiede))
        righe = _senza_doppi([r for r in righe if not _di_troppo(r, conta[r], tipo, in_tv)])
    dati = _dati(righe, tipo, chiede)
    buco, almeno, sopra = _COME_SONO[tipo]
    altro_gioco = tipo == "numeri" and _DI_UN_ALTRO_GIOCO.search(chiede)
    if altro_gioco:
        almeno = 6
    passati = _gia_passati(righe, oggi, tipo == "partite") if tipo in ("partite", "viaggi") and not _DI_PRIMA.search(chiede) else [False] * len(righe)
    if tipo == "partite" and _DA_GIOCARE.search(chiede):   # «15:00 | Lecce | 2-1 | Bari» e' gia' giocata, anche se la pagina non dice che giorno era
        passati = [p or bool(_UN_ORA.search(r) and _UN_RISULTATO.search(r)) for p, r in zip(passati, righe)]
    dati = [0 if p else n for n, p in zip(dati, passati)]
    if tipo == "annunci":   # «Da €15.000», «Da €20.000», «Da €25.000»: sono i filtri, e in mezzo non c'e' scritto niente. E «fino a 700 €» e' quello che ha messo lui
        ultimo = -9
        dati = [0 if n and re.fullmatch(r"(?i)(?:fino a|oltre|max|min|massimo|minimo)\b.{0,20}", r) else n for n, r in zip(dati, righe)]
        for i, n in enumerate(dati):
            if n and _EURO.search(righe[i]):
                if not any(len(r) > 11 and _LETTERE.search(r) for r in righe[max(0, ultimo + 1, i - buco):i]) and len(righe[i]) < 40:
                    dati[i] = 0
                ultimo = i
    intero = tipo == "classifica" or tipo == "partite" and _TUTTO.search(chiede) and not _DI_PRIMA.search(chiede) or tipo == "viaggi" and not _QUANDO_PARTE.search(chiede)
    limite = QUANTO * QUANTE if intero else QUANTO
    meglio, i = (0.0, ""), 0
    while i < len(righe):
        if not dati[i]:
            i += 1
            continue
        fine, quanti, k, salti = i, 0, i, []
        while k < len(righe) and k - fine <= buco + 1:
            if dati[k]:
                salti.append(k - fine)
                fine, quanti = k, quanti + dati[k]
            k += 1
        if quanti >= almeno:
            da = next((j + 1 for j in range(i - 1, max(-1, i - sopra - 1), -1) if passati[j]), max(0, i - sopra))
            lunghi = [s for s in salti if s > 1]
            coda = 4 if tipo in ("annunci", "partite") else 1 if tipo == "recapiti" else max((s for s in set(lunghi) if lunghi.count(s) * 3 >= len(lunghi)), default=1) if tipo == "viaggi" else 1   # l'ultimo treno: dove arriva, che treno e', quanto costa
            pezzo = [_corta(r, tipo) for r in righe[da:min(len(righe), fine + coda)]]
            tabella = sum(" | " in r for r in pezzo) * 2 >= len(pezzo)
            if tabella:
                pezzo = _compatta(pezzo)
            stacco = 5 if tabella else 3
            vicino = _piatto(" ".join(righe[max(0, da - 3):da] + pezzo))
            quali = [2 if _c_e(p, vicino) else in_pagina[p] for p in parole]   # li' intorno, nel titolo, in un altro punto della pagina
            vale = min(quanti, 40) / 10 + sum(quali) / max(1, len(parole)) + tabella
            if tipo == "classifica" and not _CHI_SEGNA.search(chiede):   # chiede la classifica: non quella dei marcatori. «Marcatori» sopra alla tabella puo' essere anche solo l'altra linguetta
                testa = next((r for r in reversed(righe[max(0, i - 3):i]) if " | " in r), "")
                vale -= 9 if _CHI_SEGNA.search(_piatto(testa)) else 0 if testa else 1.5 * bool(_CHI_SEGNA.search(_piatto(" ".join(righe[max(0, i - 3):i + 1]))))
            if altro_gioco and sum(_c_e(r, vicino) for r in _RUOTE) > 3:   # chiede il Superenalotto: non le ruote del Lotto
                vale = 0
            if tipo == "viaggi" and not all(_c_e(p, vicino) or in_pagina[p] == 1 for p in [p for p in sue if p in _PAESI or p in _IN_ITALIANO][:2]):   # l'orario della Milano-Torino a chi va da Lecce a Bari
                vale = 0
            if parole and not any(quali):   # in tutta la pagina non ce n'e' nemmeno una: la tabella parla d'altro
                vale -= 4
            elif sue and max(quali[parole.index(p)] for p in sue) < 1:
                vale -= 1
            if tipo == "partite" and in_tv and re.search(r"\b(?:DAZN|Sky|Prime Video|Canale 5|Rai)\b", " ".join(pezzo)):   # «e dove si vede»: la pagina che lo dice
                vale += 2
            if vale > meglio[0]:
                if sum(len(r) + stacco for r in pezzo) > limite:
                    pezzo = _quello_che_ci_sta(pezzo, i - da, limite, stacco, tipo, chiede, sue)
                meglio = vale, ("\n    " if tabella else " / ").join(pezzo)
        i = max(fine, i) + 1
    return meglio if meglio[0] >= VALE_ALMENO else (0.0, "")


def i_migliori(trovati: list[tuple[float, str]]) -> list[str]:
    """Di ogni pagina il suo elenco, ma solo delle due migliori: "" alle altre, e a quella che ha lo stesso di un'altra (la pagina in italiano e in inglese dello stesso sito, la classifica in tabella e a celle). Uno lungo sta da solo."""
    fuori, tenuti, posto = [""] * len(trovati), [], QUANTO * QUANTE
    for i in sorted((i for i, (vale, _t) in enumerate(trovati) if vale), key=lambda i: (-trovati[i][0], i)):
        testo = trovati[i][1]
        celle = [c for c in re.split(r" / | \| |\n\s*", testo) if c]
        sue = {c for c in celle if _LETTERE.search(c)}
        if all(r in _piatto(testo) for r in _RUOTE[:10]):   # le undici ruote sono in ogni pagina del Lotto: e' la stessa estrazione se lo sono i numeri
            sue = set(zip(celle, celle[1:]))
        if len(tenuti) < QUANTE and (not tenuti or len(testo) <= posto) and not any(len(sue & altre) * 2 > min(len(sue), len(altre)) for altre in tenuti):
            tenuti.append(sue)
            posto -= len(testo)
            fuori[i] = testo
    return fuori
