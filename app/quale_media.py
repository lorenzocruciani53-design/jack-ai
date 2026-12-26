"""Che cosa vuole sapere chi chiede una media, il valore piu' alto o «quante volte sopra 140» (26/12/2026).

Un revisore ha provato medie.py con centinaia di domande: «la media da ottobre in poi» dava solo ottobre, «escluso agosto» solo agosto, «di taglia media» una media. Erano conti giusti di un'altra domanda, dati per certi,
e un numero sbagliato dato per certo e' peggio di nessun numero. Qui dalla domanda si toglie quello che si capisce (il periodo, le soglie, le colonne, le voci della tabella, le parole di contorno): se resta anche una
parola sola la domanda non e' capita per intero, leggi() da' None, e i conti li fa l'AI col documento davanti.
- Domanda(chiesto, nome): la domanda, una volta sola;
- leggi(domanda, tavola): che cosa vuole da quella tabella: le colonne, le righe, le soglie. medie.py ci fa i conti.
Solo regole, in sei lingue. Sta sul server."""
from __future__ import annotations

import calendar
import datetime
import difflib
import functools
import re
from fractions import Fraction

from . import conti_detti, date_campo
from .quale_riga import liscio

LETTERE = 4000

# ---- le parole che non cambiano la domanda. Quelle che la cambiano non ci stanno mai: «solo», «senza», «prima», «quando», «se», «non», «sera»…

_LINGUE = {
    "it": frozenset("""a ad al allo all alla ai agli alle da dal dallo dall dalla dai dagli dalle di d del dello dell della dei degli delle in nel nello nell nella nei negli nelle su sul sullo sull sulla sui sugli sulle con col coi per e ed
        il lo l la i gli le un uno una mi me ci ce ne ti te vi si io tu noi voi lui lei loro mio mia miei mie tuo tua tuoi tue suo sua suoi sue nostro nostra nostri nostre questo questa questi queste quest quello che chi cosa cos quale quali
        qual quanto quanta quanti quante com come ho hai ha abbiamo avete hanno avevo aveva avevano sono sei siamo siete era erano sia stata stato stati state essere avere avuto avuta avuti avute fatto fatta fatti fatte faccio fai fa facciamo fanno
        fare andata andato andati andate preso presa presi prese tenuto segnato segnata segnati segnate scritto scritta scritti scritte registrato registrata registrati registrate annotato
        annotati annotate misurato misurata misurati misurate misuro dimmi dirmi dici dica dire dirgli dirle mostrami mostra mostrare fammi farmi calcola calcolami calcolare calcolarmi calcoli calcolato trova trovami trovare vorrei vorremmo vorrebbe
        voglio vuole vogliamo vogliono volevo sapere conoscere puoi potresti potrebbe riesci riesco serve servono servirebbe servirebbero interessa interessano aiutami risulta risultano viene vengono sarebbe sarebbero corrisponde leggi leggere
        leggimi guarda guardare guardami controlla controllare controllami apri aprire vedi vedere favore piacere cortesia gentilmente cortesemente grazie mille ciao buongiorno buonasera buonanotte salve ehi jack ok allora senti scusa scusami dai
        anche pure poi infine inoltre quindi insomma cioe invece esattamente precisamente esatto esatta preciso precisa valore valori numero numeri dato dati misura misure misurazione misurazioni rilevazione rilevazioni riga righe
        risultato risultati conto conti calcolo calcoli elenco lista tabella tabelle foglio fogli file documento documenti desktop scrivania allegato allegata allegati excel word csv pdf colonna colonne foto immagine registro diario quaderno
        agenda appunti annotazioni tutto tutta tutti tutte generale complessiva complessivo complessivamente globale finora circa mai volta volte ecco qui qua li cui sapresti darmi dammi dai scrivimi ricavare c po stai sta
        do diamo danno prendo prende prendiamo prendono messo messa messi messe richiesto richiesta richiesti richieste richiede richiedono iniziato avrei bisogno facendo segno scrivo tengo metto mette mettono ma pero ero eri eravamo""".split()),
    "en": frozenset("""the a an of for in on at to is are was were be been being am do does did done have has had having i m me my mine you your yours he him his she her it its we us our they them their this that these those there here what
        whats s which who whom how much many and or so then also too please thanks thank hi hello hey jack tell show give get find calculate compute out figure can could would will want wanted need know like let lets see check look read open
        exactly exact precise all file sheet spreadsheet table document folder desktop documents attached attachment column columns row rows value values number numbers data result results reading readings measurement measurements entry
        entries overall by with from list diary log notes re ve ll d recorded logged written measured gone taken made go went get got as times often but been one ones took put puts close closes closed""".split()),
    "de": frozenset("""der die das den dem des ein eine einen einem einer eines im in am an auf aus bei von vom zu zum zur fur mit und oder ist sind war waren sein hat habe hatte haben hab was wie ich mir mich mein meine meiner meinem meinen meines
        du dir dich dein deine sie er es wir uns unser unsere ihr ihre bitte danke hallo hi sag sage sagen zeig zeige zeigen gib gibt berechne berechnen rechne rechnen ausrechnen wissen mochte mochten will wollen kann kannst konntest brauche brauchen
        welche welcher welches welchen alle allen aller datei tabelle dokument ordner blatt liste spalte spalten zeile zeilen wert werte werten zahl zahlen daten ergebnis genau messung messungen diese dieser dieses diesen man gemacht hoch
        werts wertes notiert gemessen aufgeschrieben viele vielen viel oft mal male aber lag lagen liegt gewesen gehabt hatten habe bin bist""".split()),
    "fr": frozenset("""le la les l un une des du de d au aux en dans sur pour avec et ou est sont etait etaient etre a ai as avons avez ont avait avaient eu quel quelle quels quelles que qu quoi qui combien comment je j me m moi mon ma mes tu te t toi
        ton ta tes sa son ses generale il elle on nous notre nos vous votre vos ils elles leur leurs ce cet cette ces se s y c ca cela voici plait svp stp merci bonjour salut bonsoir dis dire dites montre montrer donne donner calcule calculer calculez trouve trouver
        savoir connaitre voudrais voudrait veux veut peux peut pouvez pourrais pourrait besoin faut fait faite faire fichier tableau document documents dossier bureau feuille liste colonne colonnes ligne lignes valeur valeurs nombre nombres chiffre
        chiffres donnees resultat exact exacte exactement tout tous toute toutes mesure mesures n ete note notees fois mais etais suis sommes etions""".split()),
    "es": frozenset("""el la los las lo un una uno unos unas de del al a en y e o u es son era eran fue fueron ser esta estan ha he has han hemos habia habian tenido tengo tiene que cual cuales cuanto cuanta cuantos cuantas como quien yo me mi mis tu te
        ti tus su sus nos nosotros nuestro nuestra nuestros les esto este esta estos estas eso esa ese por para con favor gracias hola buenos buenas dime decirme digame muestra muestrame dame calcula calcular calculame encuentra saber quiero quisiera
        queria puedes podrias puede necesito hace hacer hecho archivo tabla documento documentos carpeta escritorio hoja lista columna columnas fila filas valor valores numero numeros dato datos resultado exacto exacta exactamente todo toda
        todos todas general medida medidas anotado apuntado veces vez pero estado estaba estuve estuvo soy""".split()),
    "pt": frozenset("""o a os as um uma uns umas de do da dos das na nos nas em ao aos pelo pela por para com e ou sao era eram foi foram ser esta tem tenho tinha temos ter tido que qual quais quanto quanta quantos quantas como quem eu me mim meu minha
        meus minhas voce tu te teu tua seu sua nosso nossa nossos ele ela eles elas isto este esta esse essa isso por favor obrigado obrigada ola bom boa diz diga dizer mostra mostrar calcula calcular calcule encontra saber quero queria gostaria
        pode podes podia poderia preciso faz fazer feito fiz ficheiro arquivo tabela documento documentos pasta folha planilha lista coluna colunas linha linhas valor valores numero numeros dado dados resultado exato exata exatamente todo toda
        todos todas geral medida medidas anotado vezes vez mas estive esteve estava fui""".split()),
}
_INNOCUE = frozenset().union(*_LINGUE.values())
# Di che lingua e' la domanda, anche quando dentro c'e' una parola italiana della tabella: «How many days did I walk more than 8000 passi?».
_SPIE = {"en": "average averages mean highest lowest above below over more than less since until between day days week month year last first and the what how many is my times",
         "de": "durchschnitt durchschnittlich schnitt hochste hochsten niedrigste niedrigsten uber unter mehr weniger als seit bis zwischen tag tage tagen woche monat jahr letzten viele oft mal und ist mein",
         "fr": "moyenne moyen haute haut basse bas plus moins depuis jusqu entre jour jours semaine mois annee derniers combien fois est quelle quel et",
         "es": "promedio alta alto baja bajo mas menos desde hasta entre dia dias semana mes ultimos cuantos cuantas veces cual es y el los",
         "pt": "alta alto baixa baixo mais menos desde ate entre dia dias semana ultimos quantos quantas vezes qual e o os dos meu minha em",
         "it": "media medio massima massimo minima minimo piu meno alta alto bassa basso sopra sotto oltre tra fra giorno giorni settimana mese anno ultimi quante quanti volte qual e il lo gli della"}
_SPIE = {k: frozenset(v.split()) for k, v in _SPIE.items()}


# ---- com'e' scritta

_NOMI_MESI = ("gennaio january januar janvier enero janeiro", "febbraio february februar fevrier febrero fevereiro", "marzo march marz maerz mars", "aprile april avril abril", "maggio may mai mayo maio", "giugno june juni juin junio junho",
              "luglio july juli juillet julio julho", "agosto august aout", "settembre september septembre septiembre setiembre setembro", "ottobre october oktober octobre octubre outubro", "novembre november noviembre novembro",
              "dicembre december dezember decembre diciembre dezembro")
MESI = tuple(n.split()[0] for n in _NOMI_MESI)
_MESE_DI = {n: i for i, nomi in enumerate(_NOMI_MESI, 1) for n in nomi.split()}
_M = "|".join(sorted((n for n in _MESE_DI if n not in ("may", "march", "mai", "mars")), key=len, reverse=True))
_M_INGLESI = "january|february|march|april|may|june|july|august|september|october|november|december"
_CORTI = {"gen": 1, "jan": 1, "janv": 1, "ene": 1, "feb": 2, "febb": 2, "fev": 2, "fevr": 2, "mar": 3, "apr": 4, "avr": 4, "abr": 4, "mag": 5, "giu": 6, "jun": 6, "lug": 7, "jul": 7, "juil": 7, "ago": 8, "aug": 8, "aou": 8, "set": 9, "sett": 9,
          "sep": 9, "sept": 9, "ott": 10, "oct": 10, "okt": 10, "out": 10, "nov": 11, "dic": 12, "dec": 12, "dez": 12}
# «you may», «non è mai scesa»: sono mesi solo con davanti le parole della loro lingua.
_MAY = re.compile(r"\b((?:in|of|since|from|until|till|by|before|after|last|this|during|through|for|except|excluding|without|\d{1,2}(?:st|nd|rd|th)?) )(may|march)\b|\b(may|march)(?= (?:20\d\d|\d{1,2}(?:st|nd|rd|th)?)\b)")
_MAI = re.compile(r"\b((?:en|de|du|d'|et|depuis|jusqu' en|avant|apres|sauf|sans|im|ab|bis|seit|von|vom|nach|vor|und|ohne|ausser|\d{1,2}\.?) )(mai|mars)\b")
_FILE = re.compile(r"[«\"“']?(?<![\w.-])[\w-]{1,60}(?:\.[\w-]{1,20}){0,2}\.(?:docx?|xlsx?|xlsm|csv|tsv|txt|pdf|ods|odt|rtf|pages|numbers|jpe?g|png|heic)\b[»\"”']?")
_CARTELLA = re.compile(r"\b(?:cartella|folder|ordner|dossier|carpeta|pasta) (?:«[^»]{1,60}»|\"[^\"]{1,60}\"|(?!(?:e|and|und|et|y|la|le|di|con|che|qual|dimmi)\b)[\w-]{2,40})")
_ACCORCIATE = re.compile(r"\b(dott|dr|sig|prof|ing|avv|ca|es|ecc|max|min|temp|nr|art|pag|sr|sra|mr|mrs|ms|bzw|usw)\. ")
_CON_L_APOSTROFO = re.compile(r"\b(piu|perche|cosi|e|meta|eta|puo|gia|cioe|giu|qualita|quantita|umidita|velocita)'(?= |[,.;:?!)]|$)")


_UN_ORA = re.compile(r"\b(di|almeno|oltre|sopra|sotto|than|de|als|least|mindestens|moins|menos|uber|unter|over|under) (?:un'|una|an|one|a|une|eine[rn]?|uma) (or[ae]|hour|stunde|heure|hora|chilo|kg|litro|km|euro)\b")


def _liscia(testo: str) -> str:
    """Minuscola, senza accenti, coi numeri in cifre, uno spazio solo, e uno dopo ogni apostrofo."""
    t = re.sub(r"(?i)\bgrazie mille\b|\bmille grazie\b|\btausend dank\b", "grazie", testo[:LETTERE])   # «mille» non e' un numero
    t = re.sub(r"(?i)\bmarço\b", "marzo", t.replace("’", "'").replace("½", ",5").replace("ß", "ss").replace("\r", "\n").replace("\n", " . "))
    t = " ".join(liscio(conti_detti.cifre(t)).split())
    t = _CON_L_APOSTROFO.sub(r"\1", t.replace("can't", "can not").replace("n't ", " not ").replace("aujourd'hui", "aujourdhui").replace("s'il te plait", "svp").replace("s'il vous plait", "svp"))
    t = re.sub(r"\bci (?:mett(?:o|e|iamo|ono|i)|vuole|vogliono|(?:ho|ha|hai|hanno|abbiamo) messo|(?:e|sono) volut[oiae])\b", "impiego", t)   # quanto tempo
    t = re.sub(r"\b(battit[oi]|pulsazioni|beats|schlage|battements|latidos|batimentos) (?:al|per|a|pro|par|por) minut[eo]\b", r"\1", t)   # la loro unita'
    t = re.sub(r"\b((?:misur|control|segn|prend|prov)[a-z]{1,6}\b(?:,? (?!mattin)[\w']{1,14}){0,6}),? (?:di |la )?mattina e (?:di |la )?sera\b", r"\1", t)   # tutte le misure, non quelle di una parte del giorno
    t = re.sub(r"\bquanto (e|sono|era|erano|siamo) alt[oaie]\b", r"quanto \1 altezza", t)
    t = re.sub(r"\bquanto (?:(?:mi|ti|si|ci) )?misur(?:a|ano|o|ava|avano)\b", "quanto misuralunga", t)
    t = re.sub(r"\bno (?=(?:mes|ano|dia|trimestre|semestre|fim|inicio|outono|inverno|verao|ultimo|primeiro|segundo) )", "em ", t)
    t = re.sub(r"\bin the (last|past) (?=(?:day|week|month|year)\b)", r"in the \1 1 ", re.sub(r"\b(?:over|during|within) (?=the (?:last|past) )", "in ", t))
    t = re.sub(r"\bquanto scriv(?:o|e|iamo|ono)\b", "quanto scrittura", re.sub(r"\bem dinheiro\b", "em numerario", t))
    t = re.sub(r"\bfill[- ]?ups?\b", "refuel", re.sub(r"(?<=\d) ?(?:mm ?hg|mg ?/ ?dl|bpm)\b", "", t))
    if "km" in t or "chilomet" in t or "kilomet" in t or "miles" in t:
        t = re.sub(r"\b(?:km|chilometri|kilomet(?:ers|res|ros)?|quilometros) ?(?:/ ?h\b|/ ?ora\b|orari\b|all'ora\b|l'ora\b|per hour\b|pro stunde\b|par heure\b|por hora\b)", "kmh", t)
    t = re.sub(r"\bmetr[oi] cub[oi]\b|\bcubic met(?:er|re)s?\b|\bkubikmetern?\b|\bmetres? cubes?\b|\bmetros? cubicos?\b|\bsmc\b|\bm3\b", "mc", re.sub(r"\bmetr[oi] quadr(?:at)?[oi]\b|\bm2\b", "mq", t))
    t = re.sub(r"\b(noten|preis|gas|strom|wasser|kosten|stunden)(durchschnitt|verbrauch|kosten)\b", r"\1 \2", t)
    return _UN_ORA.sub(r"\1 1 \2", _ACCORCIATE.sub(r"\1 ", re.sub(r"'(?=\S)", "' ", t)))


def _senza_i_file(t: str, nome: str) -> str:
    """«nel file spese 2026.csv»: quel 2026 non e' un periodo."""
    base = _liscia(re.split(r"[\\/]", nome)[-1].strip()[:120]) if nome else ""
    solo = base.rsplit(".", 1)[0].strip()
    if len(base) > 3 and "." in base:
        t = t.replace(base, " file ")
    if len(solo) > 2:
        t = re.sub(rf"\b(?:file|documento|foglio|tabella|cartella|sheet|table|document|datei|tabelle|fichier|tableau|archivo|tabla|ficheiro|arquivo|tabela)(?: di| del| della| delle| dei| chiamat[oa]| excel| word| called| named)? [«\"]?{re.escape(solo)}\b[»\"]?", " file ", t)
        if " " in solo:
            t = re.sub(rf"(?<!\w)[«\"]?{re.escape(solo)}(?!\w)[»\"]?", " file ", t)
    return " ".join(_CARTELLA.sub(" file ", _FILE.sub(" file ", t)).split())


# ---- le soglie: «sopra 140», «tra 130 e 145», «37 e mezzo», «non ho superato gli 8000 passi»

_UN_N = r"(?:€ ?|\$ ?|£ ?)?(\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,2})?|\d{1,7}(?:[.,]\d{1,3})?)"
_NON_UNA_MISURA = r"(?![\d/:]|[.,]\d| ?(?:volt[ae]|times?|mal|fois|veces|vezes|°? ?(?:di |de |of )?(?:" + _M + r"|may|march|mai|mars))\b)"
_ARTICOLO = r"(?: (?:(?:la soglia|il limite|il valore|quota|the (?:limit|threshold)) (?:di|dei|of)|a|ai|al|agli|alla|alle|i|il|la|le|lo|gli|di|dei|del|the|les|los|las|os|as|to|quota))?"
_UGUALE = (r"(?:pari|ugual[ei]) o {0}[ei]|{0}[ei] o ugual[ei]|(?:{1}) than or equal to|equal to or (?:{1}) than|{2} ou egale?s?|{3} o igual(?:es)?|{4} ou igua(?:l|is)|(?:{5}) (?:oder|/) gleich(?: als)?")
_NON_L_ALTRA = rf"(?!{_ARTICOLO} (?:€ ?)?\d)"   # «sopra 140 e sotto 160» non e' «140 e sotto»
_SOGLIE = (
    (">=", re.compile(rf"\b(?:{_UGUALE.format('(?:superior|maggior)', 'greater|higher|more', 'superieure?s?', '(?:mayor|superior)(?:es)?', '(?:maior|superior)(?:es)?', 'grosser|hoher')})(?: (?:que|als))?{_ARTICOLO} {_UN_N}{_NON_UNA_MISURA}")),
    ("<=", re.compile(rf"\b(?:{_UGUALE.format('(?:inferior|minor)', 'less|lower|smaller', 'inferieure?s?', '(?:menor|inferior)(?:es)?', '(?:menor|inferior)(?:es)?', 'kleiner|niedriger')})(?: (?:que|als))?{_ARTICOLO} {_UN_N}{_NON_UNA_MISURA}")),
    ("<=", re.compile(rf"\b(?:al massimo|non piu di|non oltre|at most|no more than|not more than|hochstens|nicht mehr als|au plus|pas plus de|como mucho|no mas de|no maximo|nao mais de){_ARTICOLO} {_UN_N}{_NON_UNA_MISURA}")),
    ("<=", re.compile(rf"(?<![\d.,/:]){_UN_N}(?P<u> [a-z€°%]{{1,8}})? (?:o meno|o sotto|e sotto|in giu|or (?:less|below|under|lower)|oder (?:weniger|niedriger)|ou moins|o menos|ou menos)\b{_NON_L_ALTRA}")),
    (">=", re.compile(rf"\b(?:almeno|non meno di|at least|not less than|no less than|mindestens|au moins|al menos|por lo menos|pelo menos){_ARTICOLO} {_UN_N}{_NON_UNA_MISURA}")),
    (">=", re.compile(rf"(?<![\d.,/:])(?:\b(?:da|dai|dagli|from|ab|a partir de) (?:i |gli |le |los |les )?)?{_UN_N}(?P<u> [a-z€°%]{{1,8}})? (?:o piu|e piu|o oltre|e oltre|o sopra|in su|or (?:more|above|over|higher)|and (?:over|above|more)|oder (?:mehr|hoher)|ou plus|o mas|ou mais)\b{_NON_L_ALTRA}")),
    (">=", re.compile(rf"\b(?:arriv(?:o|a|i|ato|ata|ati|ate|are)|raggiun(?:to|ta|ti|te|go|ge|gere)|reach(?:ed|es)?|erreicht\w{{0,2}}|atteint\w{{0,2}}|alcanz\w{{1,6}}|llegad[oa]s?|lleg(?:o|ue|a|aron)|atingi\w{{0,5}}|cheguei|cheg(?:ou|a|aram)){_ARTICOLO} {_UN_N}{_NON_UNA_MISURA}")),
    (">", re.compile(r"\b(?:sopra|oltre|superior[ei]|maggior[ei]|piu(?: (?:alt|grand|fort|lung|pesant)\w{1,2})?|superat[oaie]|supera(?:no|va|vano|re)?|superando|passat[oaie]|above|over|more than|(?:greater|higher|larger|longer) than|exceed(?:s|ed|ing)?|uber|mehr als"
                     rf"|(?:hoher|gro(?:ss|s|ß)er|langer) als|uberschritten|au- ?dessus de|plus de|superieure?s? a|depass\w{{1,5}}|encima de|mas de|superior(?:es)? a|mayor(?:es)? (?:de|que)|supero|superaron|superan?|supere|superado|ultrapass\w{{1,5}}|acima de|mais de|maior(?:es)? (?:de|que)|passou de|passei de|pas(?:o|aron|a|ado|aba) de|pass(?:aram|a) de"
                     rf"){_ARTICOLO} {_UN_N}{_NON_UNA_MISURA}")),
    ("<", re.compile(r"\b(?:sotto|inferior[ei]|minor[ei]|meno|piu (?:bass|piccol|cort|legger)\w{1,2}|below|under|(?:less|fewer|lower|smaller|shorter) than|unter|weniger als|(?:niedriger|kleiner|kurzer) als|en dessous de|au- ?dessous de|moins de|inferieure?s? a"
                     rf"|debajo de|menos de|inferior(?:es)? a|menor(?:es)? (?:de|que)|abaixo de){_ARTICOLO} {_UN_N}{_NON_UNA_MISURA}")),
    (">=", re.compile(rf"(?:>=|≥) ?{_UN_N}{_NON_UNA_MISURA}")), ("<=", re.compile(rf"(?:<=|≤) ?{_UN_N}{_NON_UNA_MISURA}")), (">", re.compile(rf"> ?{_UN_N}{_NON_UNA_MISURA}")), ("<", re.compile(rf"< ?{_UN_N}{_NON_UNA_MISURA}")),
)
_TRA = re.compile(rf"\b(?:compres[oaie] )?(?:tra|fra|between|zwischen|entre|da|dai|from|von|de)(?: i| gli| le| los| les| the)? {_UN_N}(?: [a-z€°%]{{1,8}})? (?:e|ed|and|und|et|y|a|ai|agli|to|bis)(?: i| gli| le| los| les| the)? {_UN_N}{_NON_UNA_MISURA}(?! e | ed | and )")
_COPPIA_SU = re.compile(rf"\b(?P<s>sopra|oltre|superior[ei]|piu|superat[oaie]|supera(?:no|va)?|sotto|meno|above|over|more than|below|under|uber|unter|au- ?dessus de|en dessous de|plus de|encima de|debajo de|acima de|abaixo de){_ARTICOLO} (\d{{2,3}}) ?(?:/|su|over) ?(\d{{2,3}})\b(?![/.,]\d)")
_E_MEZZO = re.compile(r"(?: (?:or[ae]|hours?|stunden?|heures?|horas?|grad[oi]|euro|kg|chil[io]|km|litr[oi]))?( (?:e|and|und|et|y) (?:mezz[oa]|a half|half|ein halb|halb|demie?|medi[oa]|mei[oa])\b)")
_E_CINQUE = re.compile(r" e ([1-9])(?=$|[ ?.,;!])(?! (?:volt|giorn|or[ae]\b|minut|mes|euro))")
_NEGA = re.compile(r"\b(?:non|nn|not|never|nicht|nie|niemals|pas|jamais|no|nunca|jamas|nao)(?: e(?= ))?(?: (?!(?:e|ed|ma|and|but|und|aber|et|mais|y|pero|mas) (?!m)|quant|qual|volt|so |ricordo |how|many|know |wie|viel|weiss |combien|cuant|sais |se )[\w']{1,14}){0,4} $")
_DEL_2024 = re.compile(r"^(?:piu [a-z]{4,10} del|(?:mayor|menor|maior|menor|superior|inferior)(?:es)? de|(?:maggior|minor)[ei] del) (\d{1,4})$")
_OPPOSTO = {">": "<=", "<": ">=", ">=": "<", "<=": ">"}
CONFRONTA = {">": lambda v, n: v > n, "<": lambda v, n: v < n, ">=": lambda v, n: v >= n, "<=": lambda v, n: v <= n}
_SI_DICE = {">": "sopra {}", "<": "sotto {}", ">=": "da {} in su", "<=": "da {} in giu'"}


class Soglia:
    """«sopra 140»: come si confronta e con che numero. secondo=True: e' il 90 di «sopra 140/90»."""

    def __init__(self, segno: str, n: float, dove: int, secondo: bool = False, decimi: bool = False):
        self.segno, self.n, self.dove, self.secondo, self.decimi = segno, n, dove, secondo, decimi

    def vale(self, v: float, per: float = 1) -> bool:
        return CONFRONTA[self.segno](round(v, 9), round(self.n * per, 9))

    def dice(self) -> str:
        n = f"{self.n:.3f}".rstrip("0").rstrip(".").replace(".", ",")
        return _SI_DICE[self.segno].format(n)


def _vale(scritto: str, inglese: bool) -> float | None:
    """«8.000» sono ottomila, e in inglese «8,000»; dove non si capisce, None."""
    if re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d{1,3})?", scritto):
        return float(scritto.replace(",", "")) if inglese else None
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d{1,3})?", scritto):
        return None if inglese else float(scritto.replace(".", "").replace(",", "."))
    return float(scritto.replace(",", ".")) if re.fullmatch(r"\d+(?:[.,]\d+)?", scritto) else None


def _trova_soglie(t: str, inglese: bool) -> tuple[list[tuple[int, int, list[Soglia]]], bool]:
    """([(inizio, fine, soglie)], tutte capite?). «tra 130 e 145» sono due soglie insieme."""
    fuori, prese, bene = [], [], True

    def libero(a: int, b: int) -> bool:
        return all(b <= x or a >= y for x, y in prese)

    def metti(a: int, b: int, numeri: list, nega: bool = True, unita: tuple[int, int] = (-1, -1)) -> None:
        nonlocal bene
        ss = []
        for segno, scritto, dove, secondo in numeri:
            n = _vale(scritto, inglese)
            if n is None:
                bene = False
                return
            ss.append(Soglia(segno, n, dove, secondo))
        if len(ss) == 1 and (m := _E_MEZZO.match(t, b)):
            ss[0].n = ss[0].n + 0.5
            fuori.append((m.start(1), m.end(), []))
        elif len(ss) == 1 and 34 <= ss[0].n <= 43 and (m := _E_CINQUE.match(t, b)):   # la febbre: «più di 37 e 5»
            ss[0].n, ss[0].decimi, b = ss[0].n + int(m[1]) / 10, True, m.end()
        if nega and (m := _NEGA.search(t[max(0, a - 60):a])):
            if len(ss) > 1:
                bene = False   # «non tra 130 e 145», «mai sopra 140/90»
                return
            ss[0].segno = _OPPOSTO[ss[0].segno]
            fuori.append((max(0, a - 60) + m.start(), max(0, a - 60) + m.start() + len(m[0].split()[0]), []))
        prese.append((a, b))
        if unita[0] > 0:   # «8000 passi o piu'»: quel «passi» dice la colonna, e resta
            fuori.append((unita[1], b, []))
            b = unita[0]
        fuori.append((a, b, ss))
    for m in _COPPIA_SU.finditer(t):
        if int(m[2]) >= 70 and int(m[2]) > int(m[3]) >= 30:
            segno = "<" if re.match(r"sotto|meno|below|under|unter|en dess|debajo|abaixo", m["s"]) else ">"
            metti(m.start(), m.end(), [(segno, m[2], m.start(2), False), (segno, m[3], m.start(3), True)])
    for m in _TRA.finditer(t):
        a, b = _vale(m[1], inglese), _vale(m[2], inglese)
        if libero(m.start(), m.end()) and a is not None and b is not None and a < b and not (m[0].startswith(("da ", "dai ", "from ", "von ", "de ")) and b <= 31 and a == int(a) and b == int(b) and a <= 24):
            metti(m.start(), m.end(), [(">=", m[1], m.start(1), False), ("<=", m[2], m.start(2), False)])
    for i, (segno, cerca) in enumerate(_SOGLIE):
        for m in cerca.finditer(t):
            if x := _DEL_2024.search(m[0]):
                if not re.fullmatch(r"(?:19|20)\d\d", x[1]):   # «il piu' alto del 12»: e' un giorno, o un numero?
                    bene = False
                continue
            if libero(m.start(), m.end()):
                metti(m.start(), m.end(), [(segno, m[1], m.start(1), False)], nega=not re.match(r"non |no |not |nicht |pas |nao ", m[0]), unita=m.span("u") if "u" in cerca.groupindex else (-1, -1))
    return sorted(fuori, key=lambda x: x[0]), bene


# ---- il periodo. Le date diventano d15m12a2026, i mesi m12 o m12a2025, gli anni a2025: poi conta solo che cosa c'e' davanti

_K = r"(d\d{1,2}(?:m\d{1,2}(?:a\d{4})?)?|m\d{1,2}(?:a\d{4})?|a\d{4})"   # d14 da solo: «dal 14 al 18», e il mese lo dice la tabella se e' uno
_KM = r"(m\d{1,2}(?:a\d{4})?)"
_ART = (r"(?:(?:il|lo|l'|the|dem|den|der|das|die|le|el|o|i|gli|los|les|quell[oaie]|the) )?(?:(?:mese|mesi|giorno|giorni|months?|day|monate?|tag|mois|jour|mes|meses|dia|dias|anno|year|jahr|annee|ano) )?(?:(?:di|del|dell'|of|de|du|do) )?")
_NUMERI = {**dict.fromkeys(("two", "zwei", "deux", "dos", "dois", "duas"), 2), **dict.fromkeys(("three", "drei", "trois", "tres"), 3), **dict.fromkeys(("four", "vier", "quatre", "cuatro", "quatro"), 4),
           **dict.fromkeys(("five", "funf", "cinq", "cinco"), 5), **dict.fromkeys(("six", "sechs", "seis", "sei"), 6), **dict.fromkeys(("seven", "sieben", "sept", "siete", "sete"), 7), **dict.fromkeys(("eight", "acht", "huit", "ocho", "oito"), 8),
           **dict.fromkeys(("nine", "neun", "neuf", "nueve", "nove"), 9), **dict.fromkeys(("ten", "zehn", "dix", "diez", "dez"), 10), **dict.fromkeys(("twelve", "zwolf", "douze", "doce", "doze"), 12), **dict.fromkeys(("thirty", "dreissig", "dreißig", "trente", "treinta", "trinta"), 30)}
_NUM = rf"(\d{{1,3}}|{'|'.join(_NUMERI)})"
_U = (r"(giorn[oi]|days?|tag(?:e|en)?|jours?|dias?|settiman[ae]|weeks?|wochen?|semaines?|semanas?|mes[ei]|months?|monat(?:e|en|s)?|mois|mes(?:es)?|ann[oi]|years?|jahr(?:e|en|es)?|ans?|annees?|anos?)")
_ORA = r"(?:oggi|ora|adesso|today|now|heute|jetzt|aujourdhui|maintenant|hoy|ahora|hoje|agora)"
_DA = r"(?:a partire da(?:l|ll'|llo)?|dal|dall'|dallo|dai|da|since|starting from|starting in|starting|from|beginning in|ab|seit|depuis|a partir de|a partir du|a partir del|a partir do|desde|von|vom|de|du|del|do)"
_FINO_A = r"(?:(?:fino|sino) (?:a|ad|al|all'|alla|allo|ai)|to|until|till|through|up to|bis zum|bis zu|bis ende|bis|jusqu' a|jusqu' au|jusqu' en|hasta|ate|ao)"
_POI = r"(?: (?:in poi|in avanti|in qua|onwards?|on|forward|an|en adelante|em diante))"
_OGGI = re.compile(rf"\b((?:(?:fino|sino) (?:a|ad)|a|ad|di|to|until|till|through|bis|jusqu' a|hasta|ate|of|von|d'|e|and|und|et|y) )({_ORA})\b")
_FIN_QUI = re.compile(rf"(?P<k>{_K} )?\b(?:as of (?:{_ORA})|stand {_ORA}|(?<!fino )(?<!sino )ad? {_ORA}|(?:jusqu' )?a ce jour|(?:hasta|a) la fecha|ate a data|ate o momento|bis dato)\b")   # «la media ad oggi»: fino a oggi, non le righe di oggi
_IERI = re.compile(r"\b(?:l' )?(?:(altro ?ieri|altroieri|avantieri|day before yesterday|vorgestern|avant ?hier|anteayer|anteontem)|(ieri|yesterday|gestern|ayer|ontem))\b")
_FESTE = {"natale": (25, 12), "christmas": (25, 12), "noel": (25, 12), "navidad": (25, 12), "capodanno": (1, 1), "ferragosto": (15, 8)}
_FESTA = re.compile(rf"\b(?:il |l' )?({'|'.join(_FESTE)})\b")
_GIORNO_MESE = re.compile(rf"(?<![\d.,/:])(\d{{1,2}}|primo|first|ersten?|premier|primero|primeiro)(?:°|º|\.|er|st|nd|rd|th)?(?: (?:di|de|of|d'))? ({_M})(?:,? (?:del |de |of |d' )?(20\d\d))?\b")
_MESE_GIORNO = re.compile(rf"\b({_M_INGLESI}) (?:the )?(\d{{1,2}})(?:st|nd|rd|th)?(?:,? (20\d\d))?\b(?![.,]?\d)")
_IN_CIFRE = re.compile(r"(?<![\d.,/:-])(?:(\d{1,2})/(\d{1,2})(?:/(\d{4}|\d{2}))?|(\d{1,2})\.(\d{1,2})\.(\d{4}|\d{2})?|(\d{1,2})-(\d{1,2})-(\d{4}|\d{2}))(?![\d/]|[.,-]\d)")
_ISO = re.compile(r"\b(20\d\d)-(\d{1,2})-(\d{1,2})\b")
_UN_MESE = re.compile(rf"\b({_M})(?: (?:del |de |of |d' )?(?:l' anno )?(20\d\d)| (?:dell' anno|dello|of|de l' annee|del ano|do ano|des) (scors[oa]|passato|last|derniere|pasado|passado)(?: anno| year)?| (scorso|passato|dernier|pasado|passado))?\b")
_SCORSO_MESE = re.compile(rf"\b(?:lo )?(?:scorso|last|letzten|vergangenen) ({_M})\b")
_MESE_CORTO = re.compile(rf"\b({'|'.join(sorted(_CORTI, key=len, reverse=True))})\.? (20\d\d)\b")
_DUE_GIORNI = re.compile(r"(?<![\w.,/:])(\d{1,2}|primo|first|ersten?|premier|primero|primeiro)(?:°|º|\.|st|nd|rd|th)?(?: ?[-–] ?| (?:e|ed|al|all'|a|ai|to|and|and the|bis|bis zum|und|au|et|et le|al|y|y el|ao|e o|e del|e dell'|e quell[oa] del|e quell[oa] dell')(?: il| the| den| dem| le| el| o)? )(?=d\d{1,2}m(\d{1,2})(?:a(\d{4}))?\b)")
_GIORNO_POI = re.compile(r"\b(d\d{1,2}m(\d{1,2})(?:a(\d{4}))?) (to|through|and|-|–) (?:the )?(\d{1,2})(?:st|nd|rd|th)?\b(?![.,]?\d| ?[/:])")
_DAL_GIORNO_AL = re.compile(r"\b(dal|dall'|dal giorno|from the|from|vom|du|del|do dia|do) (\d{1,2})(?:°|\.|st|nd|rd|th|er)? (al|all'|al giorno|to the|to|bis zum|bis|au|ao) (?:dia )?(\d{1,2})(?:°|\.|st|nd|rd|th|er)?(?=$| ?[?.,;!)](?!\d)| (?:com|qual|che|quant|in|la|il|e|la|how|what|wie|was|quel|cual|di quest)\b)")   # «dal 14 al 18», senza il mese
_DAL_GIORNO_IN_POI = re.compile(r"\b(dal|dall') (\d{1,2})(?= in (?:poi|avanti|qua)\b)")
_UN_ANNO = re.compile(r"(?<![\w.,/-])(?:19|20)\d\d(?![\w/-]|[.,]\d)")

_PEZZO = re.compile(rf"\b(?:(prim[aei]|first|ersten?|premiere?s?|primer[oa]?s?|primeir[oa]s?)|(second[ao]|zweite[nr]?|deuxieme|segund[ao])|(ultim[aei]|last|letzten?|derniere?s?|ultim[oa]s?)) (?:{_NUM} )?(settiman[ae]|weeks?|wochen?|semaines?|semanas?|giorn[oi]|days?|tagen?|jours?|dias?|"
                    rf"meta|half|halfte|moitie|mitad|metade|quindicina) {_ART}{_KM}\b")
_ULTIMI = re.compile(rf"\b(ultim[aieo]|last|past|letzte[nrsm]?|vergangene[nrsm]?|derniere?s?|ultim[oa]s?) (?:{_NUM} )?{_U}\b(?! (?:di|del|dell'|of|de|du|do|d') )")
_N_ULTIMI = re.compile(rf"\b{_NUM} (?:derniere?s|ultim[oa]s|ultim[ie]|letzten) {_U}\b")
_SCORSO = re.compile(rf"\b(?:(?:scors[oa]|passat[oa]|previous|vorige[nrsm]?) {_U}|{_U} (?:scors[oa]|passat[oa]|dernier|derniere|pasad[oa]|passad[oa]|precedente))\b")
_QUESTO = re.compile(rf"\b(?:quest[oa']|this|diese[nrsm]?|ce|cet|cette|est[ea]) {_U}(?:-ci)?(?!\w)|\b{_U} (?:in corso|corrente|en cours|en curso)\b|\bcurrent {_U}\b")
_DALL_INIZIO = re.compile(rf"\b(?:dall' inizio|da inizio|since the beginning|since the start|from the beginning|seit anfang|depuis le debut|desde principios|desde el principio|desde el inicio|desde o inicio) (?:dell' |del |di |of the |of |des |de l' |du |de |do |d' )?(?:quest' |this )?{_U}\b")
_ORDINALI = {**dict.fromkeys("primo 1 first ersten erstes erste premier primer primeiro".split(), 1), **dict.fromkeys("secondo 2 second zweiten zweites zweite deuxieme segundo".split(), 2), **dict.fromkeys("terzo 3 third dritten drittes dritte troisieme tercer terceiro".split(), 3),
             **dict.fromkeys("quarto 4 fourth vierten viertes vierte quatrieme cuarto".split(), 4)}
_TRIMESTRE = re.compile(rf"\b(?:({'|'.join(_ORDINALI)})(?:°|º|er|st|nd|rd|th)? (trimestre|quarter|quartal|semestre|halbjahr|bimestre)|q([1-4]))(?: (?:dell' anno|of the year|des jahres|de l' annee|del ano|do ano))?(?: (?:del |dell' |de |of |von )?(a\d{{4}}))?\b")
_DA_A = re.compile(rf"\b(?:{_DA} {_ART})?{_K} (?:{_FINO_A}|a|ad|al|all'|alla|au|-|–) {_ART}{_K}\b|\b{_K} ?[-–] ?{_K}\b")
_TRA_E = re.compile(rf"\b(?:tra|fra|between|zwischen|entre) {_ART}{_K} (?:e|ed|and|und|et|y) {_ART}{_K}\b")
_DAL = re.compile(rf"\b(?:(?:a partire da(?:l|ll'|llo)?|dal|dall'|dallo|da|since|starting from|starting in|starting|beginning in|ab|seit|depuis|a partir de|a partir du|a partir del|a partir do|desde) {_ART}{_K}{_POI}?|(?:from|von|vom|de|du) {_ART}{_K}{_POI})"
                  rf"(?: (?:(?:fino |sino )?(?:a|ad)|to|until|up to|bis|jusqu' a|hasta|ate) {_ORA})?(?![\w'])")
_FINO = re.compile(rf"\b(?:{_FINO_A}|entro) {_ART}{_K}(?: (?:compres[oa]|inclus[oa]|included|inclusive|compris|incluid[oa]))?\b")
_PRIMA_DI = re.compile(rf"\b(?:prima (?:di|del|dell'|dello)|precedent[ei] (?:a|al|all')|before|prior to|vor|avant|antes d(?:e|el|o)) {_ART}{_K}\b")
_DOPO = re.compile(rf"\b(?:dopo|successiv[ie] (?:a|al|all')|after|nach|apres|despues d(?:e|el)|depois d(?:e|o)) {_ART}{_K}\b")
_E_POI = rf"(?:(?:,| e| ed| and| und| et| y| o| or| ou|, e|, and) (?:(?:a|ad|in|nel|di|del|en|im|em|au) )?{_ART}{_K})"
_ESCLUSO = re.compile(rf"\b(?:esclus[oaie]|escludendo|escludi|tranne|eccetto|salvo|senza(?: contare| considerare)?|a parte|non (?:contando|considerando|contare|considerare)|togli(?:endo)?|ignora|except(?: for)?|excluding|exclude|without|apart from|not counting|leave out|ignore|"
                      rf"ausser|ohne|ausgenommen|sauf|sans(?: compter)?|hors|excepte|excepto|sin(?: contar)?|exceto|sem(?: contar)?) {_ART}{_K}{_E_POI}{{0,8}}\b")
_IN = re.compile(rf"\b(?:(?:il |lo |l' |the |dem |den |der |le |el |o )?(?:mese|mesi|giorno|giorni|anno|months?|day|year|monate?|tag|jahr|mois|jour|annee|mes|meses|dia|dias|ano) (?:di |del |dell' |of |de |d' |du |do )?)?{_K}{_E_POI}{{0,11}}\b")
_TUTTO_L_ANNO = re.compile(r"\b(?:tutto (?:quest' |questo )?(?:l' )?anno|(?:dell'|nell'|of the|des|de l'|del|do) (?:anno|year|jahres|annee|ano)(?! (?:scors|passat|prossim|in corso|corrent|prim|scolastic|nuov|precedent|last|next|dernier|proch|pasad|passad|proxim|que|a\d|\d))|(?:the )?(?:whole|entire|full) year|(?:das |des |im )?ganzen? jahre?s?|toute (?:l' |cette )annee|todo (?:el |este )?ano|(?:o )?ano (?:todo|inteiro)|anno intero|intero anno)\b")
_SOLO_K = re.compile(rf"\b{_K}\b")
_ULTIME_RIGHE = re.compile(rf"\b(?:(prim[ei]|first|ersten|premieres?|premiers|primer[oa]s|primeir[oa]s)|ultim[ei]|last|letzten|dernieres?|derniers|ultim[oa]s) {_NUM}(?= (?!{_U})(?:(righe|rows|entries|zeilen|lignes|filas|linhas)|[a-z]{{3,16}})\b)")


def _che_unita(parola: str) -> str:
    return "giorno" if re.match(r"giorn|day|tag|jour|dia", parola) else "settimana" if re.match(r"sett|week|woch|sem", parola) else "anno" if re.match(r"ann|year|jahr|ans?$|ano", parola) else "mese"


def _togli_un_mese(g: datetime.date, quanti: int) -> datetime.date:
    n = g.year * 12 + g.month - 1 - quanti
    return datetime.date(n // 12, n % 12 + 1, min(g.day, calendar.monthrange(n // 12, n % 12 + 1)[1]))


def _segnata(d: datetime.date) -> str:
    return f"d{d.day}m{d.month}a{d.year}"


def _coi_segni(t: str, oggi: datetime.date) -> str:
    """Il testo con le date, i mesi e gli anni scritti in un modo solo."""
    def data(g, m, a) -> str | None:
        g, m = int(g), int(m)
        a = date_campo._anno(a or "")
        return f"d{g}m{m}" + (f"a{a}" if a else "") if 1 <= m <= 12 and 1 <= g <= 31 else None
    t = _MESE_GIORNO.sub(lambda m: data(m[2], _MESE_DI[m[1]], m[3]) or m[0], t)
    t = _MAY.sub(lambda m: (m[1] or "") + ("maggio" if (m[2] or m[3]) == "may" else "marzo"), _MAI.sub(lambda m: m[1] + ("maggio" if m[2] == "mai" else "marzo"), t))
    t = _ISO.sub(lambda m: data(m[3], m[2], m[1]) or m[0], t)
    t = _GIORNO_MESE.sub(lambda m: data(m[1] if m[1].isdigit() else 1, _MESE_DI[m[2]], m[3]) or m[0], t)
    t = _IN_CIFRE.sub(lambda m: (data(m[1], m[2], m[3]) or data(m[2], m[1], m[3])) if m[1] else (data(m[4], m[5], m[6]) if m[4] else data(m[7], m[8], m[9])) or m[0], t) if re.search(r"\d[/.-]\d", t) else t
    t = _MESE_CORTO.sub(lambda m: f"m{_CORTI[m[1]]}a{m[2]}", t)
    prima = lambda n: oggi.year if n < oggi.month else oggi.year - 1  # noqa: E731
    t = _SCORSO_MESE.sub(lambda m: f"m{_MESE_DI[m[1]]}a{prima(_MESE_DI[m[1]])}", t)
    t = _UN_MESE.sub(lambda m: f"m{_MESE_DI[m[1]]}" + (f"a{m[2]}" if m[2] else f"a{oggi.year - 1}" if m[3] else f"a{prima(_MESE_DI[m[1]])}" if m[4] else ""), t)
    t = _FESTA.sub(lambda m: "d{}m{}".format(*_FESTE[m[1]]), t)
    for _ in range(2):
        t = _DUE_GIORNI.sub(lambda m: (f"d{int(m[1]) if m[1].isdigit() else 1}m{m[2]}" + (f"a{m[3]}" if m[3] else "") if not m[1].isdigit() or 1 <= int(m[1]) <= 31 else m[1]) + re.sub(r"^(?:°|º|\.|st|nd|rd|th)", "", t[m.end(1):m.end()]), t)
    t = _GIORNO_POI.sub(lambda m: f"{m[1]} {m[4]} d{int(m[5])}m{m[2]}" + (f"a{m[3]}" if m[3] else "") if 1 <= int(m[5]) <= 31 else m[0], t)
    t = _IERI.sub(lambda m: _segnata(oggi - datetime.timedelta(2 if m[1] else 1)), t)
    t = _FIN_QUI.sub(lambda m: m[0] if m["k"] else f"fino a {_segnata(oggi)}", t)
    t = _OGGI.sub(lambda m: m[1] + _segnata(oggi) if m[1] not in ("e ", "and ", "und ", "et ", "y ") or re.search(rf"{_K} $", t[:m.start()]) else m[0], t)
    t = _DAL_GIORNO_AL.sub(lambda m: f"{'dal' if m[1][:2] in ('da', 'fr', 'vo', 'du', 'de', 'do') else m[1]} d{int(m[2])} al d{int(m[4])}" if 1 <= int(m[2]) < int(m[4]) <= 31 else m[0], t)
    t = _DAL_GIORNO_IN_POI.sub(lambda m: f"dal d{int(m[2])}" if 1 <= int(m[2]) <= 31 else m[0], t)
    return _UN_ANNO.sub(lambda m: f"a{m[0]}", t)


def _legge(k: str) -> tuple[int | None, int | None, int | None]:
    """(anno, mese, giorno) di un segno."""
    m = re.fullmatch(r"(?:d(\d{1,2}))?(?:m(\d{1,2}))?(?:a(\d{4}))?", k)
    return tuple(int(x) if x else None for x in (m[3], m[2], m[1]))   # type: ignore[return-value]


class Quando:
    """Un pezzo di tempo detto nella domanda. come: «in», «fra», «dal», «fino», «prima», «dopo», «ultimi», «righe», «scorso», «questo», «inizio», «pezzo», «trimestre», «escluso»."""

    def __init__(self, come: str, dati: tuple, inizio: int, fine: int):
        self.come, self.dati, self.inizio, self.fine = come, dati, inizio, fine


def _trova_quando(t: str) -> tuple[list[Quando], str]:
    """(i periodi che dice, la frase senza). Il piu' preciso per primo: quello che si e' capito si copre, cosi' nessun altro lo rilegge."""
    fuori: list[Quando] = []

    def passa(cerca: re.Pattern, come: str, che) -> None:
        nonlocal t
        pezzi, da = [], 0
        for m in cerca.finditer(t):
            if (dati := che(m)) is not None:
                fuori.append(Quando(come, dati, m.start(), m.end()))
                pezzi.append(t[da:m.start()] + "·" * (m.end() - m.start()))
                da = m.end()
        t = "".join(pezzi) + t[da:]
    numero = lambda x: _NUMERI.get(x) or int(x)  # noqa: E731
    pieni = lambda m: tuple(x for x in m.groups() if x)  # noqa: E731

    def pezzo(m):
        quale, quanti, che = 1 if m[1] else 2 if m[2] else 3, m[4] and numero(m[4]), m[5]
        if re.match(r"meta|half|moit|mitad|quindic", che):
            return None if quanti else ("meta", 2 if quale == 3 else quale, m[6], False)
        if quale == 2:
            return None
        giorni = (quanti or 1) * (7 if _che_unita(che) == "settimana" else 1)
        return ("primi" if quale == 1 else "ultimi", giorni, m[6], _che_unita(che) == "giorno") if 1 <= giorni <= 28 else None

    def ultimi(m):
        n, u = m[2], _che_unita(m[3])
        if not n and (re.match(r"last|letzt|vergang", m[1]) or m[3][-1:] in "s" and m[3] not in ("mois", "mes") or m[3] in ("giorni", "settimane", "mesi", "anni", "tage", "tagen", "wochen", "monate", "monaten", "jahre", "jahren")):
            return None   # «negli ultimi mesi»: quanti? «last month» e' il mese scorso
        return (numero(n) if n else 1, u)
    passa(_ULTIME_RIGHE, "righe", lambda m: (numero(m[2]), not m[1], bool(m[m.lastindex] if m.lastindex and m.lastindex > 2 else "")))
    passa(_PEZZO, "pezzo", pezzo)
    passa(_TRIMESTRE, "trimestre", lambda m: (_ORDINALI[m[1]] if m[1] else int(m[3]), {"s": 6, "h": 6, "b": 2}.get((m[2] or "q")[0], 3), int(m[4][1:]) if m[4] else None))
    passa(_DALL_INIZIO, "inizio", lambda m: (_che_unita(m[1]),))
    passa(_TUTTO_L_ANNO, "tutto l'anno", lambda m: ())
    passa(_ULTIMI, "ultimi", ultimi)
    passa(_N_ULTIMI, "ultimi", lambda m: (numero(m[1]), _che_unita(m[2])))
    passa(_SCORSO, "scorso", lambda m: (_che_unita(m[1] or m[2]),))
    passa(re.compile(rf"\b(?:last|letzte[nrsm]?|vergangene[nrsm]?) (day|week|month|year|woche|monat|jahr)\b"), "scorso", lambda m: (_che_unita(m[1]), *(["forse"] if re.search(r"\b(?:der|im|dem) $", t[max(0, m.start() - 5):m.start()]) else [])))
    passa(_QUESTO, "questo", lambda m: (_che_unita(m[1] or m[2] or m[3]),))
    passa(_ESCLUSO, "escluso", lambda m: tuple(_SOLO_K.findall(m[0])))
    passa(_TRA_E, "fra", pieni)
    passa(_DA_A, "fra", pieni)
    passa(_DAL, "dal", pieni)
    passa(_FINO, "fino", pieni)
    passa(_PRIMA_DI, "prima", pieni)
    passa(_DOPO, "dopo", pieni)
    uno_per_uno = lambda m: re.search(r"[dma]\d+ (?:o|or|ou|oder) |\bquell[aoie]\b|\b(?:a|ad|in|nel|di|del|en|im|em) (?:il |quell[aoie] di )?[dma]\d.{0,40}\b(?:e|ed|and|und|et|y) (?:a|ad|in|nel|di|del|en|im|em) ", t[max(0, m.start() - 8):m.end()])  # noqa: E731
    for m in _IN.finditer(t):
        k = _SOLO_K.findall(m[0])
        for q in ([(x,) for x in k] if len(k) > 1 and uno_per_uno(m) else [tuple(k)]):   # «di novembre e quella di dicembre» sono due medie, «di novembre e dicembre» una
            fuori.append(Quando("in", q, m.start(), m.end()))
    return fuori, _IN.sub(lambda m: "·" * len(m[0]), t)


# ---- le righe di quel periodo

class Calendario:
    """Le date di una tabella, intere. Senza l'anno lo dice l'ordine: da gennaio a dicembre e' un anno solo, e l'ultima riga e' l'ultima che c'e' stata."""

    def __init__(self, quando: list, oggi: datetime.date):
        self.oggi, self.quando = oggi, quando
        self.righe: list[tuple[datetime.date, datetime.date] | None] = []
        self.anni_scritti = any(q and q[0] for q in quando)
        self.sicuro = all(q is None or bool(q[0]) == self.anni_scritti for q in quando)
        anni = [q[0] if q else None for q in quando]
        if not self.anni_scritti and any(quando):
            anni, self.sicuro = self._gli_anni()
        for q, anno in zip(quando, anni):
            self.righe.append(self._giorni(anno or self._ultimo(q), q[1], q[2]) if q else None)
        date = [r for r in self.righe if r]
        self.prima, self.ultima = (min(r[0] for r in date), max(r[0] for r in date)) if date else (None, None)
        self.mensili = bool(date) and all(q[2] == 0 for q in quando if q)
        self.anni = sorted({r[0].year for r in date})
        self.un_mese = date[0][0].month if date and len({(r[0].year, r[0].month) for r in date}) == 1 else None
        self.mancano = any(r is None for r in self.righe)

    @staticmethod
    def _giorni(anno: int, mese: int, giorno: int) -> tuple[datetime.date, datetime.date] | None:
        if not giorno:
            return datetime.date(anno, mese, 1), datetime.date(anno, mese, calendar.monthrange(anno, mese)[1])
        d = date_campo._data(anno, mese, giorno)
        return (d, d) if d else None

    def _ultimo(self, q) -> int:
        return self.oggi.year if (q[1], q[2]) <= (self.oggi.month, self.oggi.day) else self.oggi.year - 1

    def _gli_anni(self) -> tuple[list[int | None], bool]:
        pieni = [(i, q[1], q[2]) for i, q in enumerate(self.quando) if q]
        for verso in (pieni, pieni[::-1]):   # dalla piu' vecchia, o dalla piu' nuova
            giro, giri, bene = 0, [], True
            for k, (_i, m, g) in enumerate(verso):
                if k and (m, g) < verso[k - 1][1:]:
                    if verso[k - 1][1] - m < 6 or (m, g or 1) >= (verso[0][1], verso[0][2] or 1) and giro:
                        bene = False
                        break
                    giro += 1
                giri.append(giro)
            if bene:
                ultimo, fuori = self._ultimo(verso[-1]), [None] * len(self.quando)
                for (i, _m, _g), n in zip(verso, giri):
                    fuori[i] = ultimo - (giro - n)
                return fuori, True
        fuori = [self._ultimo(q) if q else None for q in self.quando]
        return fuori, len({a for a in fuori if a}) <= 1

    def fra(self, dal: datetime.date, al: datetime.date) -> list[int] | None:
        """Le righe di quei giorni. None = una riga vale per un mese intero, e quel periodo ne prende un pezzo."""
        fuori = []
        for i, r in enumerate(self.righe):
            if not r or r[1] < dal or r[0] > al:
                continue
            if r[0] < dal or r[1] > al:
                return None
            fuori.append(i)
        return fuori

    def legge(self, k: str) -> tuple[int | None, int | None, int | None]:
        """Come _legge(), e «il 14» e' del mese della tabella."""
        a, m, g = _legge(k)
        return (a, self.un_mese, g) if g and m is None else (a, m, g)

    def _limiti(self, k: tuple, anno: int) -> tuple[datetime.date, datetime.date] | None:
        a, m, g = k
        return (datetime.date(a or anno, 1, 1), datetime.date(a or anno, 12, 31)) if m is None else self._giorni(a or anno, m, g or 0)

    def _anno_di(self, k: tuple, deve: bool = True) -> tuple[int | None, bool]:
        """(l'anno di «dicembre» quando non lo dice, e' l'unico possibile?): l'ultimo che c'e' stato, tra quelli della tabella."""
        if k[0]:
            return k[0], True
        fine = min(self.oggi, max(self.ultima, self.prima)) if self.ultima else self.oggi
        con, fine_piena = [], max(fine, self.oggi.replace(day=1))
        for anno in reversed(sorted({*self.anni, self.oggi.year})):
            if (lim := self._limiti(k, anno)) and lim[0] <= fine_piena and (not deve or self.fra(*lim) or any(r and r[0] <= lim[1] and r[1] >= lim[0] for r in self.righe)):
                con.append(anno)
        return (con[0], len(con) == 1) if con else (None, True)

    def scegli(self, q: Quando) -> tuple[list[int], str, bool] | None:
        """(le righe, come si chiama, e' sicuro?). None = non si puo' dire. Le righe vuote vogliono dire che in quel periodo non c'e' niente."""
        c, oggi, giorno = q.come, self.oggi, datetime.timedelta(1)
        if not self.un_mese and any(re.fullmatch(r"d\d+", str(k)) for k in q.dati):   # «dal 14 al 18», e la tabella e' di due mesi
            return None
        nome = lambda k, a: self._nome(k, a)  # noqa: E731
        if c == "in":
            righe, nomi, sicuro = set(), [], True
            for k in map(self.legge, q.dati):
                anno, solo = self._anno_di(k)
                if anno is None:
                    nomi.append(nome(k, None))
                    continue
                r = self.fra(*self._limiti(k, anno)) if self._limiti(k, anno) else []
                if r is None or not solo and self.mensili:   # «la media di gennaio», e di gennaio c'e' una riga per ogni anno
                    return None
                righe |= set(r)
                nomi.append(nome(k, anno))
                sicuro = sicuro and solo
            return sorted(righe), ", ".join(nomi), sicuro
        if c == "fra":
            a, b = map(self.legge, q.dati)
            anno_b, solo_b = self._anno_di(b, deve=False)
            if a[0] and not b[0]:
                anno_b = a[0] if (b[1] or 0, b[2] or 0) >= (a[1] or 0, a[2] or 0) else a[0] + 1
            if anno_b is None:
                return None
            anno_a = a[0] or (anno_b if (a[1] or 0, a[2] or 0) <= (b[1] or 13, b[2] or 32) else anno_b - 1)
            if not a[0] and not b[0]:   # l'ultima volta che c'e' stato quel periodo, con dentro qualche riga
                solo_b, con = True, [d for d in range(0, 1 + max(0, anno_b - (self.anni or [anno_b])[0])) if (x := self._limiti(a, anno_a - d)) and (y := self._limiti(b, anno_b - d)) and self.fra(x[0], y[1]) != []]
                if con:
                    anno_a, anno_b, solo_b = anno_a - con[0], anno_b - con[0], len(con) == 1
            da, al = self._limiti(a, anno_a), self._limiti(b, anno_b)
            if not da or not al or da[0] > al[1] or (r := self.fra(da[0], al[1])) is None:
                return None
            return r, f"da {nome(a, anno_a)} a {nome(b, anno_b)}", solo_b
        if c in ("dal", "fino", "prima", "dopo"):
            k = self.legge(q.dati[0])
            anno, solo = self._anno_di(k, deve=c == "fino")
            if anno is None or not (lim := self._limiti(k, anno)) or not self.ultima:
                return None
            if c in ("fino", "prima") and not k[0] and self.anni and self.anni[0] < anno and any(r and r[0] < lim[0].replace(month=1, day=1) for r in self.righe):
                return None   # «fino a novembre», e nel foglio ci sono anche gli anni prima
            poi = any(r and r[0] > oggi for r in self.righe)
            dal, al = {"dal": (lim[0], datetime.date.max), "fino": (datetime.date.min, lim[1]), "prima": (datetime.date.min, lim[0] - giorno), "dopo": (lim[1] + giorno, datetime.date.max)}[c]
            if (r := self.fra(dal, al)) is None:
                return None
            return r, {"dal": "da {} in poi", "fino": "fino a {} compreso", "prima": "prima di {}", "dopo": "dopo {}"}[c].format(nome(k, anno)), solo and not poi
        if c == "tutto l'anno":
            return (list(range(len(self.righe))), f"tutto il {self.anni[0]}" if self.anni_scritti else "tutto l'anno", True) if len(self.anni) == 1 else None
        if c == "ultimi":
            return self._ultimi(*q.dati)
        if c in ("scorso", "questo", "inizio"):
            return (r := self._di_calendario(c, q.dati[0])) and (r[0], r[1], r[2] and (len(q.dati) < 2 or r[0] == (self._ultimi(1, q.dati[0]) or ("",))[0]))
        if c == "trimestre":
            quale, mesi, anno = q.dati
            if quale * mesi > 12:
                return None
            primo = (quale - 1) * mesi + 1
            anni = [anno] if anno else [a for a in reversed(sorted({*self.anni, oggi.year})) if datetime.date(a, primo, 1) <= oggi and self.fra(datetime.date(a, primo, 1), self._giorni(a, primo + mesi - 1, 0)[1]) != []]
            if not anni:
                return None
            fine = self._giorni(anni[0], primo + mesi - 1, 0)[1]
            r = self.fra(datetime.date(anni[0], primo, 1), fine)
            return None if r is None else (r, f"da {MESI[primo - 1]} a {MESI[primo + mesi - 2]}" + (f" {anni[0]}" if self.anni_scritti else ""), len(anni) == 1)
        if c == "pezzo":
            come, n, k, esatto = q.dati
            k = _legge(k)
            anno, solo = self._anno_di(k)
            if anno is None:
                return None
            fine = calendar.monthrange(anno, k[1])[1]
            a, b = {"primi": (1, n), "ultimi": (fine - n + 1, fine), "meta": (1, 15) if n == 1 else (16, fine)}[come]
            r = self.fra(datetime.date(anno, k[1], a), datetime.date(anno, k[1], b))
            return None if r is None else (r, f"dal {a} al {b} {nome(k, anno)}", esatto and solo)
        return None

    def _nome(self, k: tuple, anno: int | None) -> str:
        a, m, g = k
        coda = f" {a or anno}" if (a or anno and self.anni_scritti) and m else ""
        return str(a) if not m else f"{MESI[m - 1]}{coda}" if not g else f"{g}/{m}" + (f"/{a or anno}" if coda else "")

    def _ultimi(self, n: int, unita: str) -> tuple[list[int], str, bool] | None:
        """«Gli ultimi 7 giorni»: con la riga di oggi, oggi e' il settimo; se oggi non c'e' ancora, i sette prima. Dove si puo' intendere in due modi e le righe cambiano, si dice da quando a quando e non si insiste."""
        oggi, un = self.oggi, datetime.timedelta(1)
        if not self.ultima or not 1 <= n <= 400:
            return None
        di_oggi = any(r and r[0] <= oggi <= r[1] for r in self.righe)
        if unita in ("giorno", "settimana"):
            g = n * (7 if unita == "settimana" else 1)
            dal, al = (oggi - datetime.timedelta(g - 1), oggi) if di_oggi else (oggi - datetime.timedelta(g), oggi - un)
            sicuro = n > 1 or unita == "giorno" or self.fra(oggi - datetime.timedelta(oggi.weekday()), oggi) == self.fra(dal, al)
            vecchia = (oggi - self.ultima).days * 2 >= g
        else:
            mesi = n * (12 if unita == "anno" else 1)
            dal, al = _togli_un_mese(oggi, mesi), oggi
            tondi = self.fra(_togli_un_mese(oggi.replace(day=1), mesi - 1), self._giorni(oggi.year, oggi.month, 0)[1])
            if self.mensili:
                if not di_oggi:   # dicembre non e' ancora scritto: gli ultimi tre mesi sono settembre, ottobre e novembre
                    tondi = self.fra(_togli_un_mese(oggi.replace(day=1), mesi), oggi.replace(day=1) - un)
                return (tondi, f"ultimi {n} mesi" if n > 1 else "l'ultimo mese", len(tondi) == mesi) if tondi and unita == "mese" else None
            sicuro = self.fra(dal, al) == tondi == self.fra(dal + un, al)
            vecchia = (oggi - self.ultima).days > 15 * mesi
        if vecchia or not (r := self.fra(dal, al)) or any(x and x[0] > oggi for x in self.righe):
            return None
        che = {"giorno": ("l'ultimo giorno", "ultimi {} giorni"), "settimana": ("l'ultima settimana", "ultime {} settimane"), "mese": ("l'ultimo mese", "ultimi {} mesi"), "anno": ("l'ultimo anno", "ultimi {} anni")}[unita]
        return r, f"{che[0] if n == 1 else che[1].format(n)}, dal {dal.day}/{dal.month} al {al.day}/{al.month}", sicuro

    def _di_calendario(self, come: str, unita: str) -> tuple[list[int], str, bool] | None:
        oggi, un = self.oggi, datetime.timedelta(1)
        primo = {"giorno": oggi, "settimana": oggi - datetime.timedelta(oggi.weekday()), "mese": oggi.replace(day=1), "anno": oggi.replace(month=1, day=1)}[unita]
        if come == "scorso":
            al = primo - un
            dal = {"giorno": al, "settimana": al - datetime.timedelta(6), "mese": al.replace(day=1), "anno": al.replace(month=1, day=1)}[unita]
            nome = {"giorno": "ieri", "settimana": "la settimana scorsa", "mese": "il mese scorso", "anno": "l'anno scorso"}[unita]
        else:
            dal, nome = primo, {"giorno": "oggi", "settimana": "questa settimana", "mese": "questo mese", "anno": "quest'anno"}[unita]
            al = {"giorno": oggi, "settimana": primo + datetime.timedelta(6), "mese": self._giorni(oggi.year, oggi.month, 0)[1], "anno": oggi.replace(month=12, day=31)}[unita]
        r = self.fra(dal, al)
        return None if r is None else (r, nome, not any(self.righe[i][0] > oggi for i in r))   # type: ignore[index]


class Numero(float):
    """Il numero che la risposta deve dire, e quelli che vanno bene lo stesso: «sei battute», ma anche sette con quella che dicono tutti insieme."""

    def __new__(cls, valore: float, oppure=()):
        uno = super().__new__(cls, valore)
        uno.oppure = tuple(float(x) for x in oppure)
        return uno


# ---- le unita': «piu' di un'ora» su una colonna di minuti, «1,75» su una di centimetri

_SCALE = tuple((di, Fraction(quanto), re.compile(rf"(?:{come})\Z")) for di, quanto, come in (
    ("tempo", 1, r"minut[oi]|min|mins?|minutes?|minuten?|minutos?"), ("tempo", 60, r"or[ae]|h|hours?|hrs?|stunden?|std|heures?|horas?"), ("tempo", "1/60", r"second[oi]|sec|secs?|seconds?|sekunden?|secondes?|segundos?"),
    ("tempo", 1440, r"giorn[oi]|gg|days?|tage?n?|jours?|dias?"), ("tempo", 10080, r"settiman[ae]|weeks?|wochen?|semaines?|semanas?"), ("mesi", 1, r"mes[ei]|months?|monate?n?|mois|mes|meses"), ("anni", 1, r"ann[oi]|eta|years?|age|jahre?n?|alter|ans?|annees?|anos?|edad|idade"),
    ("lunghezza", 1000, r"km|kms|chilometr[oi]|kilomet\w*|contachilometri|cuentakilometros"), ("lunghezza", 1, r"m|mt|metr[oi]|met(?:er|re)s?|metern?|metros?"), ("lunghezza", "1/100", r"cm|centimetr[oi]|centimet\w*|zentimet\w*"), ("lunghezza", "1/1000", r"mm|millimetr[oi]|millimet\w*|milimet\w*"), ("miglia", 1, r"miglia|miles?|mi|meilen?|millas?|milhas?"),
    ("peso", 1000, r"kg|kgs|chil[oi]|kili|kilos?|kilogram\w*|quilos?"), ("peso", 1, r"g|gr|gramm[oi]|gramm|grams?|grammes?|gramos?|gramas?"), ("peso", 100, r"etto|etti|hg"), ("peso", 100000, r"quintal[ei]|q"), ("peso", 1000000, r"tonnellat[ae]|t|tons?|tonnes?|tonnen?|toneladas?"), ("libbre", 1, r"lbs?|pounds?|libbr[ae]|pfund"),
    ("velocita", 1, r"kmh|kph"), ("volume", 1000, r"l|lt|litr[oi]|lit(?:er|re)s?|litern|litros?"), ("volume", 1, r"ml|millilit\w*|mililit\w*"), ("volume", 10, r"cl|centilit\w*"), ("volume", 1000000, r"mc|m3|smc|cubi"),
    ("euro", 1, r"eur|euros?|€"), ("euro", "1/100", r"centesim[oi]|cents?|centimes?|centimos?|centavos?"), ("dollari", 1, r"dollar[oi]|dollars?|usd|\$|dolares|dolar"), ("sterline", 1, r"sterlin[ae]|gbp|£|quid"), ("franchi", 1, r"franch[oi]|chf|francs?|franken"),
    ("gradi", 1, r"grad[oi]|grade?|°|°c|degrees?|degres?|grados?|graus?"), ("percento", 1, r"%|percento|percent|prozent|pourcent"), ("kwh", 1, r"kwh"), ("calorie", 1, r"kcal|calori[ae]|calories?|kalorien|calorias?")))
_MATERIALI = frozenset(("tempo", "lunghezza", "peso", "volume", "miglia", "libbre"))


@functools.lru_cache(4000)
def _scala(parola: str) -> tuple[str, Fraction] | None:
    """«ore» -> («tempo», 60): di che cosa e', e quanto vale."""
    return next(((di, quanto) for di, quanto, come in _SCALE if come.match(parola)), None)


def _scala_di(m) -> tuple[str, Fraction] | None:
    """In che unita' e' scritta quella colonna: «Durata (min)», «Km», le caselle «38 kg». None = non lo dice; («?», 1) = e' un rapporto («Prezzo al kg», «km/h»)."""
    if m.ore:
        return "tempo", Fraction(60)
    unita, nome = liscio(m.unita).strip(), liscio(m.nome)
    if unita:
        return _scala(unita) or ("?" if "/" in unita else unita, Fraction(1))
    for x in re.findall(r"[(\[]([^()\[\]]{1,20})[)\]]", nome):
        x = x.strip().removeprefix("in ").strip(". ")
        x = "kmh" if x == "km/h" else x
        if "/" in x:
            return "?", Fraction(1)
        if s := _scala(x):
            return s
    if re.search(r"\w ?/ ?\w|\b(?:al|allo|alla|all'|per(?! (?:il|la|lo|i|gli|le|l')\b)|a|pro|par|por) (?=\w)", nome):
        return "?", Fraction(1)
    if re.fullmatch(r"min\.?", nome.strip()):   # la minima, o i minuti?
        return None
    dette = [s for p in re.findall(r"[^\W_]+|[€$£%°]", nome) if len(p) > 1 or p in "€$£%°" if (s := _scala(p))]
    return dette[0] if len(dette) == 1 or dette and all(s == dette[0] for s in dette) else ("?", Fraction(1)) if dette else None


def _in_scala(n: float, valori: list, volte: float = 10) -> bool:
    """Quel numero e' della grandezza di quelli della colonna? «1,75» in mezzo a 171, 178 e 182 no."""
    v = [abs(x) for x in valori if x]
    return not v or not n or min(v) / volte <= abs(n) <= max(v) * volte


# ---- le parole di una tabella: «voti» e' la colonna «Voto», «ore» non e' «Ora»

_IN_MEZZO = frozenset("a ad al alla alle agli ai di d del dell dello della dei degli delle da dal in nel nella su sul sulla per con il lo la l i gli le un una e ed the of for and der die das dem den des von und fur du de les et y el los las do dos das o os as com".split())
_DI_TESTA = frozenset("n nr num numero no nro tot valore valori media medio quota prova".split())   # «Numero passi»: conta «passi»


_MAX_MIN = re.compile(r"(max|massim[oaie]|maxim\w{1,3})|(min|minim[oaie]|minim\w{1,3})|(sistolic[ae]|systol\w{1,5}|obere\w?|oben)|(diastolic[ae]|diastol\w{1,5}|untere\w?|unten)")   # la massima e' anche «max», «sistolica»; «il massimo» no


_PARTICIPIO = re.compile(r"(?:spost|volt|dott|colt|dut|dit|tit|cess|messos|pres|spes|chius|ott)[oaie]$")   # risposto e risposta, raccolto e raccolta, venduto e vendute


@functools.lru_cache(40_000)
def forme(p: str) -> frozenset:
    """Quello che una parola puo' essere al singolare e al plurale: due parole sono la stessa se ne hanno una in comune. «spesa» e «spese» si', «corsa» e «corso» no."""
    if m := _MAX_MIN.fullmatch(p):
        come = "max" if m[1] or m[3] else "min"
        return frozenset([(come, "")] if len(p) == 3 or p.endswith(("um", "al", "ale", "ales")) else [(come, "f")] if m[3] or m[4] else [(come, ""), (come, "f" if p[-1] in "ae" or p.endswith("as") else "m")])
    if len(p) < 4 or any(c.isdigit() for c in p):
        return frozenset([(p, "")])
    f = {(p, "")}
    if p[-1] == "a":
        f |= {(p[:-1], "f")}
    elif p[-1] == "e":
        f |= {(p[:-1], "f"), (p[:-1], "n"), (p[:-1], "")}
        if p[-3:] in ("che", "ghe"):
            f |= {(p[:-2], "f")}
    elif p[-1] == "o":
        f |= {(p[:-1], "m")}
    elif p[-1] == "i":
        f |= {(p[:-1], "m"), (p[:-1], "n"), (p, "m")}
        if p[-3:] in ("chi", "ghi"):
            f |= {(p[:-2], "m")}
    elif p[-1] == "s":
        f |= {(p[:-1], ""), (p[:-1], "f"), (p[:-1], "m")} | ({(p[:-2], "")} if p[-2] == "e" else set())
    elif p[-1] in "nr" and p[-2] == "e":
        f |= {(p[:-1], ""), (p[:-2], "")}
    elif p[-1] == "n":
        f |= {(p[:-1], "")}
    return frozenset(f)


def stessa(a: str, b: str) -> bool:
    return a == b or not forme(a).isdisjoint(forme(b)) or len(a) > 6 and len(a) == len(b) and a[:-1] == b[:-1] and a[-2] in "ts" and a[-1] in "oaie" and b[-1] in "oaie" and a[-3] in "auieorstcn" and bool(_PARTICIPIO.search(a))


@functools.lru_cache(40_000)
def parole(nome: str) -> tuple[str, ...]:
    """Le parole che contano di un'intestazione o di una casella: «Peso (kg)» e' «peso», «Assicurazione della macchina» sono due."""
    nome = nome[:120].replace("ß", "ss")
    tutte = re.findall(r"[^\W_]+|[€%]", liscio(re.sub(r"\([^()]{0,60}\)|\[[^\[\]]{0,60}\]", " ", nome)) or "") or re.findall(r"[^\W_]+", liscio(nome))
    buone = [p for p in tutte if p not in _IN_MEZZO] or tutte
    return tuple([p for p in buone if p not in _DI_TESTA] or buone)


# ---- di che cosa parla: come lo dice chi chiede, come si chiama la colonna, e se e' una quantita' (i passi: si sommano) o una misura (la pressione: al giorno se ne fa la media)

_CONCETTI = tuple((nome, re.compile(f"(?:{sua})$"), re.compile(f"(?:{colonna})$"), natura) for nome, sua, colonna, natura in (
    ("soldi", r"sold[io]|euros?|eur|€|import\w*|car[oaie]|salat[oaie]|economic\w*|cheap\w*|expens\w*|money|geld|teuer\w*|argent|cher\w*|dinero|dinheiro|barat[oa]s?", r"euro|eur|€|import\w*|spes[aei]|cost[oi]|uscit[ae]|total[ei]|pagat\w+|amount|costs?|prices?|paid|spent|betrag|kosten|preis|summe|montant|prix|cout|importe|precio|gastos?|valor|preco|custo"
              r"|despesas?|bollett\w+|dare|prezz[oi]|quota|usd|gbp|stipendi\w*|lordo|netto", "quantita"),
    ("spese", r"spes[aeo]|spesi|spend\w*|spent|cost\w*|cuest\w*|cout\w*|restituisc\w*|restituit\w*|pag[aoh]\w*|uscit[ae]|expens\w*|paid|pay|ausgab\w*|ausgegeben|ausgebe|kost\w*|bezahl\w*|depens\w*|paye\w*|gast\w*|despes\w*", r"euro|eur|€|import\w*|spes[aei]|cost[oi]|uscit[ae]|total[ei]|pagat\w+|amount|costs?|prices?|paid|spent|betrag|kosten|preis|summe|montant|prix|cout|importe|precio|gastos?|valor|preco|custo"
              r"|despesas?|bollett\w+|dare|prezz[oi]|quota|usd|gbp", "quantita"),
    ("incassi", r"euros?|eur|€|sold[io]|money|geld|argent|dinero|dinheiro|incass\w*|ricav\w*|vendut\w*|vendit\w*|vend[oei]|guadagn\w*|fatturat\w*|entrat[ae]|sold|sales|sell\w*|revenue\w*|earn\w*|income|takings|umsatz\w*|einnahm\w*|verkauf\w*|verdien\w*|ventes?|vend\w*|recett\w*|gagn\w*|ingres\w*|ventas?|gan[aeo]\w*"
                r"|receit\w*|vendas?|ganh\w*|stipendi\w*|salar\w*|gehalt|sueldo", r"stipendi\w*|salar\w*|gehalt|sueldo|lordo|netto|incass\w*|ricav\w*|vendit\w*|fatturat\w*|entrat[ae]|guadagn\w*|euro|eur|€|import\w*|sales|revenue|income|takings|umsatz|einnahmen|ventes?|recettes?|ventas?|ingresos?|vendas?|receitas?|amount|betrag|montant|importe|valor|avere", "quantita"),
    ("prezzo", r"prezz[oi]|prices?|preis\w*|prix|precios?|precos?", r"prezz[oi]|costo|prices?|cost|preis|prix|precio|preco|euro|€", "misura"),
    ("sonno", r"dorm\w*|durm\w*|duerm\w*|sonn[oi]|sleep\w*|slept|schlaf\w*|geschlafen|sommeil|sueno", r"sonno|dormit\w*|ore|sleep\w*|slept|hours?|schlaf\w*|stunden|sommeil|heures?|sueno|horas?|sono|dormi\w*|dormid\w*", "quantita"),
    ("peso", r"pes[oi]|pesa|pesano|pesat\w*|pesav\w*|chil[io]|kg|kili|gramm\w*|pesant\w*|legger[oaie]|weigh\w*|heav\w*|gewicht\w*|wieg\w*|gewogen|poids|pese\w*|pesad[oa]|pesaba|pesava", r"pes[oi]|chili|kili|weight|gewicht|poids|kg", "misura"),
    ("temperatura", r"temperatur\w*|grad[oi]|°c?|cald[oaie]|fredd[oaie]|febbr[ei]|hot\w*|cold\w*|warm\w*|degrees?|fever|temp|grad|fieber|kalt\w*|heiss\w*|degres?|chaud\w*|froid\w*|fievre|calor|frio|fiebre|grados?|quente\w*|febre|graus?",
                    r"temperatur\w*|temp|grad[oi]|°c?|febbre|fever|fieber|fievre|fiebre|febre|degrees?|degres?|grados?|graus?|grad|celsius|c", "misura"),
    ("pressione", r"pression[ei]|pressure|blood|blutdruck\w*|druck|tension|presion|tensao|pressao|arterios\w*|arterial\w*|sangu\w*", r"massim[ae]|minim[ae]|max|min|sistolic[ae]|diastolic[ae]|pression[ei]|pressure|systol\w*|diastol\w*|blutdruck|oben|unten|obere?r?|untere?r?|tension|presion"
                  r"|pressao|maxim[ae]|high|low|alta|bassa|baja|baixa|mmhg", "misura"),
    ("battiti", r"battit[oi]|puls\w*|cuore|frequenz[ae]|cardiac\w*|heart\w*|bpm|herz\w*|pouls|coeur|latid\w*|corazon|batiment\w*|batidas?", r"battit[oi]|puls\w*|bpm|frequenz[ae]|cuore|heart|herz\w*|pouls|latid\w*|batiment\w*", "misura"),
    ("glicemia", r"glicemi\w*|zuccher[oi]|glucos\w*|sugar|blutzucker\w*|zucker|glycemi\w*|sucre|glucemi\w*|azucar|acucar|diabet\w*", r"glicemi\w*|glucos\w*|sugar|blutzucker|zucker|glycemi\w*|glucemi\w*", "misura"),
    ("voti", r"vot[oi]|scuola|verific\w+|interrogazion\w+|pagell\w+|grades?|marks?|scores?|noten?|notes?|notas?|calificacion\w*|school|schule|schulnoten?|ecole|escuela|escola|compit[oi]|esam[ei]|exams?|tests?|punteggi\w*|punt[oi]|points?|punkte?",
             r"vot[oi]|giudizio|verific\w+|compit[oi]|interrogazion\w+|valutazion[ei]|grades?|marks?|scores?|noten?|notes?|notas?|calificacion|punteggi\w*|punt[oi]|points?|punkte?|esit[oi]", "misura"),
    ("eta", r"eta|ann[oi]|vecchi\w*|giovan\w*|ages?|old|older|oldest|young\w*|years?|alter|alt|alteste\w*|jahre|jung\w*|ans|vieux|jeune\w*|edad|anos?|viej\w*|joven\w*|idades?|velh\w*|jovens?", r"eta|anni|age|alter|edad|idade|years?|jahre", "misura"),
    ("km", r"km|chilometr\w*|kilomet\w*|distanz\w*|distanc\w*|miles?|strecke\w*|lung[oah]\w*|cort[oaie]|long\w*|short\w*|lang\w*|kurz\w*|larg[oa]s?|court\w*|curt[oa]s?|lontan[oaie]|cors[oiae]|corr[oe]|correre|cammin\w*|percors\w*|percorr\w*|pedal\w*|biciclett\w*|guidat\w*|guido|viaggi\w*|ran|runs?|running|walk\w*|rode|ride|drove|driv\w*|gelaufen|laufe\w*"
           r"|gefahren|fahre\w*|gerannt|nuot\w*|swim\w*|swam|schwimm\w*|geschwommen|nage[rs]?|nad[oae]\w{0,4}|couru\w*|cours|marche\w*|roule\w*|corrido|camina\w*|conduc\w*|andado|caminh\w*|dirig\w*", r"km|chilometr\w*|kilomet\w*|distanz\w*|distanc\w*|miles?|strecke|metri|kms|contachilometri|odomet\w*|cuentakilometros|hodomet\w*", "quantita"),
    ("lunghezza", r"misuralunga|lung[oah]\w*|cort[oaie]|long\w*|length|short\w*|lang\w*|kurz\w*|larg[oa]s?|court\w*|curt[oa]s?|cresciut[oa]", r"lunghezza|length|lange|longueur|longitud|comprimento", "misura"),
    ("passi", r"pass[oi]|cammin\w*|steps?|walk\w*|schritte?n?|gelaufen|gegangen|pas|marche\w*|pasos?|camina\w*|andado|passos?|caminh\w*", r"pass[oi]|steps?|schritte?|pas|pasos?|passos?", "quantita"),
    ("litri", r"litr[oi]|lit(?:er|re)s?|consum\w*|bev\w*|drank|drink\w*|verbrauch\w*|getrunken|trinke\w*|bois|bu|beb\w*", r"litr[oi]|lit(?:er|re)s?|acqua|water|fuel|wasser|eau|agua|ml|cl", "quantita"),
    ("bevande", r"bev\w*|beb\w*|drink\w*|drank|trink\w*|getrunken|bois|boire|bu", r"caffe|cafes?|coffees?|kaffee|te|tea|birr[ae]|beers?|vin[oi]|wine|bicchier[ei]|glasses|tazz[ae]|cups?|tasses?|vasos|copos", "quantita"),
    ("scorta", r"pezz[oi]|scort[ae]|giacenz[ae]|stock|units?|pieces?|stuck|unidades|pecas", r"scort[ae]|giacenz[ae]|quantita|qta|qty|pezzi|stock|rimanenz\w+|units?|menge|bestand|cantidad|existencias|unidades|quantidade|estoque", "quantita"),
    ("durata", r"lung(?:o|a|hi|he)|cort[oaie]|long\w*|short\w*|lang\w*|kurz\w*|larg[oa]s?|curt[oa]s?|soggiorn\w*", r"notti|nights|nachte|nuits|noches|noites", "quantita"),
    ("consumo", r"consum\w*|verbrauch\w*|consomm\w*|usage|used?", r"consum\w*|verbrauch\w*|consommation|usage", ""),
    ("energia", r"kwh|mc|smc|consum\w*|verbrauch\w*|consomm\w*", r"kwh|luce|corrente|energia|gas|mc|smc|m3|cubi|power|electricity|strom|electricite|luz|electricidad|eletricidade", "quantita"),
    ("ore", r"or[ae]|tempo|durat\w*|lavorat\w*|lavor[oia]|allena\w*|studia\w*|studio|minut[oi]|hours?|time|long|duration|work\w*|train\w*|stud(?:y|ied)|minutes?|stunden?|zeit\w*|dauer\w*|gearbeit\w*|arbeit\w*|minuten|heures?|temps|duree|travaill\w*|horas?|tiempo|duracion|trabaj\w*"
            r"|nuot\w*|swim\w*|swam|schwimm\w*|geschwommen|nage[rs]?|nad[oae]\w{0,4}|dedic\w*|entren\w*|minutos?|duracao|trabalh\w*|trein\w*|dur[aoi]\w*|impieg\w*|dauert\w*|dure\w*|lung(?:o|a|hi|he)|cort[oaie]|court\w*|short\w*|lang\w*|kurz\w*|larg[oa]s?|curt[oa]s?", r"ore|durata|tempo|minut[oi]|hours?|time|duration|minutes?|stunden|dauer|zeit|minuten|heures?|duree|temps|horas?|duracion|tiempo|minutos|duracao", "quantita"),
    ("velocita", r"veloc\w*|lent[oaie]|lentamente|rapid\w*|ritmo|andatura|speed\w*|fast\w*|slow\w*|pace|schnell\w*|langsam\w*|geschwindigkeit\w*|tempo di marcia|vitesse\w*|lentes?|allure", r"veloc\w*|speed|pace|ritmo|andatura|geschwindigkeit|vitesse|allure|kmh", "misura"),
    ("pioggia", r"piogg\w*|piov\w*|cad(?:e|ono|ut[oaie])|rain\w*|fell|fallen|gefallen|tombe\w*|regen\w*|geregnet|pluie\w*|plu|lluvi\w*|llov\w*|chuv\w*|chov\w*", r"piogg\w*|mm|rain\w*|regen\w*|niederschlag|pluie\w*|lluvia|chuva|precipitazion\w+|precipitation", "quantita"),
    ("umidita", r"umidit\w*|umid[oaie]|humid\w*|feucht\w*|humedad|umidade", r"umidit\w*|humid\w*|feucht\w*|luftfeuchte|humedad|umidade", "misura"),
    ("ritardo", r"ritard\w*|delay\w*|verspat\w*|retards?|retras\w*|atras\w*", r"ritard\w*|delay\w*|verspat\w*|retards?|retras\w*|atras\w*", "quantita"),
    ("altezza", r"misuralunga|altezz[ae]|statur[ae]|height\w*|tall\w*|grosse|taille|hauteur|altura|estatura", r"altezz[ae]|cm|statur[ae]|height|grosse|taille|hauteur|altura|estatura", "misura"),
    ("calorie", r"calori\w*|kcal|mangi\w*|cibo|eat|ate|eaten|food|kalorien|gegessen|esse|mange\w*|comid\w*", r"calori\w*|kcal|kalorien", "quantita"),
    ("pagine", r"pagin[ae]|lett[oeia]|legg[oe]|libr[oi]|lung[oah]\w*|cort[oaie]|long\w*|short\w*|lang\w*|kurz\w*|larg[oa]s?|court\w*|curt[oa]s?|pages?|read\w*|books?|seiten?|gelesen|lese|buch|lus?|lis|livres?|paginas?|leid[oa]s?|leo|lido|leio|livros?", r"pagin[ae]|pages?|seiten|paginas?", "quantita"),
    ("assenze", r"assenz[ae]|assent[ei]|absen\w*|fehl\w*|ausencias?|faltas?", r"assenz[ae]|absen\w*|fehl\w*|ausencias?|faltas?", "quantita"),
    ("ossigeno", r"saturazion\w*|ossigen\w*|oxygen|saturation|sattigung|sauerstoff|oxygene|saturacion|oxigen\w*|spo2", r"saturazion\w*|spo2|ossigeno|oxygen|saturation|sattigung|sat|o2", "misura"),
    ("clienti", r"client[ei]|customers?|kunden?|clients?|clientes?|visitator[ei]|visitors?|ospit[ei]|guests?|presenz[ae]|coperti", r"client[ei]|customers?|kunden|clients?|clientes?|visitator[ei]|visitors?|ospiti|guests?|presenz[ae]|coperti", "quantita"),
    ("rese", r"rac(?:colt|cogl|colg)\w*|prodott[oaie]|produzion\w*|produc\w*|harvest\w*", r"raccolt\w*|prodott\w*|produzion\w*|harvest\w*|uova|latte|quantita|pezzi|qty", "quantita"),
))
_DI_SOLDI = ("soldi", "spese", "incassi", "prezzo")
_VERSO = {"spese": re.compile(r"spes[aei]|uscit[ae]|bollett\w*|affitt[oi]|mutuo|tass[ae]|acquist[oi]|expenses?|bills?|rent|ausgaben|rechnungen|depenses|gastos?|despesas?|costi"),
          "incassi": re.compile(r"incass\w*|entrat[ae]|ricav[oi]|vendit[ae]|fatturato|guadagn[oi]|stipendi[oi]?|bust[ae]|accredit\w*|income|revenues?|sales|salary|takings|umsatz|einnahmen|gehalt|ventes?|recettes?|salaire|ventas?|ingresos?|salario|vendas?|receitas?")}
_DI_CHE_PARLA = tuple((re.compile(a), re.compile(rf"^(?:{b})$")) for a, b in (
    (r"luce|corrente|elettricit\w*|energia|strom|power|electricity|electricite|courant|luz|electricidad|eletricidade", r"kwh|luce|corrente|elettric\w*|energia|enel|strom\w*|power|electric\w*|courant|luz|eletric\w*"),
    (r"gas|metano", r"gas|metano|smc|mc|m3|cubi")))
# Le attivita': «quante ore ho lavorato» su una tabella del sonno non e' la domanda di quella tabella.
_ATTIVITA = tuple((nome, re.compile(rf"(?:{r})$")) for nome, r in (
    ("sonno", r"dorm\w*|durm\w*|duerm\w*|sonn[oi]|sleep\w*|slept|schlaf\w*|geschlafen|sommeil|sueno"), ("studio", r"stud(?!ent)\w+|compit[oi]|learn\w*|lern\w*|etudi\w*|estud\w*"),
    ("lavoro", r"lavor\w*|work(?!out)\w*|arbeit\w*|gearbeit\w*|travail\w*|trabaj\w*|trabalh\w*|turn[oi]|ufficio|office"), ("bici", r"bici\w*|pedal\w*|cicl\w*|bike\w*|cycl\w*|rode|ride|fahrrad\w*|velo"),
    ("corsa", r"corr[oe]|corri\w*|corr(?:ere|iamo|ono)|cors[aeo]|jogging|run\w*|ran|lauf\w*|gelaufen|gerannt|cour(?:ir|se|ses|s|u)|corrid\w+"), ("cammino", r"cammin\w*|passeggi\w*|walk\w*|spazier\w*|marche\w*|camina\w*|caminh\w*"),
    ("auto", r"auto|macchin[ae]|furgon\w*|camion\w*|motorin[oi]|scooter|riforniment\w*|benzina|gasolio|diesel|carburante|guid\w*|cars?|drive\w*|driving|drove|gefahren|voiture|coche|carro|conduc\w*|dirig\w*"), ("nuoto", r"nuot\w*|vasc[ah]e?|piscin\w*|swim\w*|swam|schwimm\w*|nag(?:e|er|es)|nada\w*"),
    ("lettura", r"legg[oe]\w*|lett[oeia]|libr[oi]|read\w*|books?|lese\w*|gelesen|buch|bucher|livres?|leid[oa]s?|lido|livros?"), ("schermo", r"tv|telefon\w*|scherm\w*|screen\w*|social|videogioc\w*"), ("sport", r"allen[ao]\w*|sport\w*|palestra|train(?:ing|ings|ed)?|workouts?|gym|entren\w*|trein\w*")))
_SPORT = {"bici", "corsa", "cammino", "nuoto", "sport"}


def _famiglie(dette) -> set[str]:
    return {nome for nome, r in _ATTIVITA for p in dette if r.match(p)}


def _d_accordo(a: set[str], b: set[str]) -> bool:
    """Due attivita' vanno insieme: la stessa, o «allenamento» con la corsa. Se una delle due non dice niente, si'."""
    return not a or not b or bool(a & b) or "sport" in a | b and bool(a & _SPORT) and bool(b & _SPORT)


_SI_FA = ("ore", "sonno", "km", "passi", "calorie", "litri", "pagine", "velocita")
_FA = re.compile(r"(?:\b(?:or[ae]|minut[oi]|tempo|km|chilometri|metri|passi|giornate|sessioni|durata|hours?|minutes?|time|miles|stunden|minuten|zeit|heures?|temps|horas?|minutos?|tiempo|kilomet\w{1,5}|quilometros|pagine|pages?|calorie) (?:di|d'|of|de|d')|\b(?:ho|hai|ha|abbiamo|hanno|ci|mi|si|i|we|he|she|they|did|do|does|ich|wir|er|sie|habe|hat|je|j'|il|elle|on|ai|a|he|hemos|yo|eu|tenho)|·|\b(?:tempo|time|zeit|temps|tiempo|ore|minuti|km|passi|hours|minutes|stunden|minuten|kilometer|heures|horas)) $")
_DI_LIVELLO = re.compile(r"(?:.*\b)?(?:pes[oi]|weight|gewicht|poids|temperatur\w*|temp|grad[oi]|°c|febbre|massim[ae]|minim[ae]|max|min|sistolic[ae]|diastolic[ae]|pression[ei]|pressure|systol\w*|diastol\w*|battit[oi]|puls\w*|bpm|frequenz[ae]|glicemi\w*|glucos\w*|glucose|vot[oi]"
                         r"|grades?|marks?|scores?|noten?|notas?|eta|age|alter|edad|idade|umidit\w*|humidit\w*|feuchte\w*|humedad|altezz[ae]|statur[ae]|saturazion\w*|spo2|prezz[oi]|price|preis|prix|precio|preco|percentual[ei]|livello|velocita|speed|fever|fieber|fievre|heart rate)\b.*")
_DI_QUANTITA = re.compile(r"(?:.*\b)?(?:euro|eur|€|import[oi]|spes[ae]|cost[oi]|uscit[ae]|entrat[ae]|incass[oi]|ricav[oi]|vendit[ae]|fatturato|guadagn[oi]|bollett[ae]|amount|spent|paid|cost|sales|revenue|betrag|kosten|ausgaben|umsatz|montant|depenses?|ventes?|importe|gastos?|ventas?|valor|despesas?"
                          r"|vendas?|pass[oi]|steps?|schritte?|pas|pasos?|passos?|km|chilometri|kilomet\w*|distanz[ae]|distance|strecke|distancia|miles|or[e]|durata|minuti|tempo|hours?|sleep|slept|minutes?|stunden|schlaf\w*|heures?|sommeil|horas?|sueno|sono|pioggia|mm|rain\w*|regen|pluie|lluvia|chuva|litri|liters?|ml|cl|dl|latte|milk|milch|lait|leche|leite"
                          r"|litres?|acqua|water|kwh|mc|smc|calorie|kcal|calories|kalorien|pagin[ae]|pages?|seiten|paginas?|assenze|client[ei]|customers|kunden|clients|clientes|visitatori|pezzi|quantita|qty|menge|cantidad|quantidade|uova|caffe|sigarette|bicchieri)\b.*")


def natura(nome: str) -> str:
    """«misura» (la pressione, il peso, un voto), «quantita» (i passi, gli euro), "" = non si sa."""
    n = liscio(nome)
    return "misura" if _DI_LIVELLO.fullmatch(n) else "quantita" if _DI_QUANTITA.fullmatch(n) else ""


# ---- la domanda, senza ancora guardare la tabella

_NON_MEDIA = re.compile(r"\b(?:scuol[ae]|social|mass|stampa|terza|seconda|prima|licenza|tagli[ae]|birr[ae]|pizz[ae]|porzion[ei]|formato|difficolta|classe|ceto|dito|intelligenza|cottura|lunga|grandezza|dimension[ei]) medi[aeo]\b|\bmedi[aoe] (?:evo|oriente|termine|periodo|superior[ei]|inferior[ei]|cottura|player)\b"
                        r"|\b(?:fa|fanno|fare|faceva|facevo|frequenta\w*|alle|dalle|inizi\w{1,4}|finit\w|finisce|delle) medie\b(?! d)|\b(?:fa|fanno|fare|faceva|frequenta\w*|inizi\w{1,4}|finit\w|finisce) le medie\b|\bi mean\b|\bmediana?\b|\bmedian\w?\b")
_LA_MEDIA = re.compile(r"\b(?:medi[aeo]?|mediamente|averages?|mean|durchschnitt\w{0,6}|schnitt|mittelwert\w{0,2}|mittlere\w?|moyennes?|moyens?|promedios?|medias)\b")
_ARITMETICA = re.compile(r"(?<=·) ?\b(?:aritmetic[ao]|semplice|arithmetic|simple|arithmetisch\w*|arithmetique|aritmetica)\b|\b(?:arithmetic|simple|arithmetische\w?|einfache\w?) (?=·)")
_PONDERATA = re.compile(r"\b(?:ponderat[ao]|pesata|weighted|gewichtete[rnms]?|ponderee?|ponderad[ao])\b")
_PIU_CHE = (r"(?:piu |meno |plus |moins |mas |menos |mais )(?:alt|bass|grand|piccol|fredd|cald|lung|cort|pesant|legger|car|costos|economic|vecchi|giovan|fort|lent|veloc|rapid|haut|bas|petit|chaud|froid|long|court|eleve|cher|vieux|jeune|lourd|baj|pequen|larg|cort|calient|fri|pesad|baix|curt|quent|viej|joven|jovem|velh)[a-z]{0,4}"
            r"|highest|lowest|largest|smallest|biggest|hottest|coldest|warmest|longest|shortest|oldest|youngest|heaviest|lightest|cheapest|(?:most|least) expensive|fastest|slowest|maximum|minimum|(?:hochst|niedrigst|grosst|kleinst|langst|kurzest|teuerst|billigst|kaltest|warmst|heissest|altest|jungst|schlechtest)(?:e[nrsm]?)?|record|miglior[ei]?|peggior[ei]?|maggiore|minore|best|worst|beste[nrsm]?|meilleure?s?|pire|mejor(?:es)?|peor(?:es)?|melhor(?:es)?|pior(?:es)?")
_ESTREMO = re.compile(rf"\b(?:{_PIU_CHE})\b")
_DI_PIU = re.compile(r"\b(?:il|la|l'|in (?:che|quale)|che|quale|qual e (?:il|la|l')|e (?:il|la|l')) (?:giorno|notte|mese|anno|settimana)\b[^.?!;:]{1,50}? (di (?:piu|meno))(?=\s?(?:[?.,;!]|$))")   # «il mese in cui ho prodotto di piu'»
_QUELLA = re.compile(r"\b(?:quell[aoie]|the one|celle|celui|diejenige[nr]?|derjenige|aquell[ao]|aquel[ae]?)(?= (?:il |la |i |le |the )?(?:·|massim|minim))")   # «e quella piu' cara»
_QUELLA_DI = re.compile(r"\b(?:quell[aoe]|celle|celui|aquell[ao]|aquel[ae]?|that|die)(?= (?:di|del|della|dello|dei|delle|degli|dell'|of|der|des|de|do|da) )")   # «la media di italiano e quella di storia»
_CON_PIU = re.compile(r"\b(?:con|coi|with|mit|avec|con|com) (?:il |i |le |la |the |den |dem |der )?(?:maggior(?: numero di)?|minor(?: numero di)?|piu|meno|most|least|fewest|meisten|wenigsten|plus de|moins de|mas|menos|mais)\b(?! (?:di |de |than |als |a |alt|bass|qsoglia|\d))")   # «la partita con piu' spettatori»
_X_PER_X = re.compile(r"\b([a-z]{4,16}) (?:per|by|fur|par|por|a) \1\b")   # «materia per materia»
_VOLTE = re.compile(r"\b(?:quante|how many|combien de|cuantas|quantas|wie viele?) (volte|times|fois|veces|vezes|male?)\b")
_MASSIMO = re.compile(r"\b(?:massim[oaie]|minim[oaie]|max|min|maxim[oa]s?|minimale?r?|maximale?r?)\b")
_MEDIA_PIU_ALTA = re.compile(rf"\bmedi[ao](?: (?!(?:e|ed|o)\b)[a-z]{{1,12}}){{0,2}} (?:{_PIU_CHE}|miglior[ei]?|peggior[ei]?|maggiore|minore)\b|\b(?:{_PIU_CHE}|miglior[ei]?|peggior[ei]?|best|worst|better|beste\w?|meilleure?|mejor|melhor) (?:media|average|mean|durchschnitt|schnitt|moyenne|promedio)\b"
                             r"|\bmedi[ao] (?:e|era|sia) (?:la )?(?:piu alta|piu bassa|migliore)\b")
_AL_GIORNO = re.compile(r"\b(?:al|per|ogni|a) giorno\b|\bgiornalier[aeoi]\b|\bquotidian[aoei]\b|\b(?:per|a|each|every) (?:day|night)\b|\bdaily\b|\bpro (?:tag|nacht)\b|\btaglich\w{0,2}\b|\bpar (?:jour|nuit)\b|\bpor (?:dia|noche|noite)\b|\b(?:al|ao) dia\b|\b(?:a|per|ogni) notte\b|\bam tag\b|\btutt[ie] (?:i|le) (?:giorni|notti)\b|\bquotidien\w{0,3}\b|\bdiari[oa]s?\b|\b(?:di |per |in )?ciascun giorno\b|\bgiorno per giorno\b|\bday by day\b|\bjede[rnms]? (?:tag|nacht)e?s?\b|\bchaque (?:jour|nuit)\b|\bjour par jour\b|\bcada (?:dia|noche|noite)\b|\bdia (?:a|por) dia\b")
_DI_OGNI_GIORNO = re.compile(r"\b(?:ogni|ciascun) (?:giorno|notte)\b|\bgiorno per giorno\b|\b(?:each|every) (?:day|night)\b|\bday by day\b|\bjede[rnms]? (?:tag|nacht)e?s?\b|\bchaque (?:jour|nuit)\b|\bjour par jour\b|\bcada (?:dia|noche|noite)\b|\bdia (?:a|por) dia\b")
_AL_MESE = re.compile(r"\b(?:al|per|ogni) mese\b|\bmensil[ei]\b|\bmensilmente\b|\b(?:per|a|each|every) month\b|\bmonthly\b|\bpro monat\b|\bmonatlich\w{0,2}\b|\bpar mois\b|\bmensuel\w{0,3}\b|\bpor mes\b|\b(?:al|ao) mes\b|\bmensua\w{0,3}\b|\bmensa(?:l|is)\b|\btutti i mesi\b|\bim monat\b(?! ·)")
_MESE_PER_MESE = re.compile(r"\bmese per mese\b|\b(?:di|per|in) (?:ogni|ciascun) mese\b|\bmonth by month\b|\b(?:for|in|of) each month\b|\bmonat fur monat\b|\bmois par mois\b|\bmes (?:a|por) mes\b|\bdivis[aoe] per mese\b")
_ALTRI_GIRI = re.compile(r"\b(?:alla|per|ogni|a) settimana\b|\bsettimanal[ei]\b|\ball' anno\b|\bannu[aoe]l?[ei]?\b|\bannual\b|\b(?:per|a|each|every) (?:week|year)\b|\bweekly\b|\byearly\b|\bpro (?:woche|jahr)\b|\bpar (?:semaine|an)\b|\bpor semana\b|\ba la semana\b|\bpor ano\b|\ba testa\b|\bpro capite\b|\bpro kopf\b"
                         r"|\b(?:all'|per|ogni|per ogni|l'|a|ad) (?:or[ae]|abitante|etto|ettaro)\b|\b(?:per|an|each|every|by the) hour\b|\b(?:pro|die|jede|in der) stunde\b|\b(?:par|de l'|l'|a l'|chaque) heure\b|\b(?:por|la|a la|cada|a) hora\b"
                         r"|\b(?:al|allo|alla|a|per|ogni|per ogni|each|every|pro|par|por|cada|chaque|jede[rnms]?|an?) (?:minut[oe]|second[oe]?|sekunde|segundo|km|chilometro|kilomet(?:er|re|ro)|metro|met(?:er|re)|m2|mq|metro quadr\w+|litr[oe]|liter|kg|chil[oi]|kilo\w{0,4}|quilo|quintale|tonnellata|kwh|mc|pagina|page|seite|persona|person\w{0,2}|personne|pessoa|mile|gallon|pound)\b|\b(?:in|en|em|n)(?:un'|an|one|1|einer|una?|une|uma| un'| an| one| 1| einer| una?| une| uma) (?:or[ae]|hour|stunde|heure|hora|minut[oe])\b")
_QUANTE = re.compile(r"\bquant[eio]\b|\bquali\b|\bin (?:che|quali) giorn\w{1,2}\b|\bcont(?:a|ami|are|arle|arli|armi|ate|iamo)\b|\belenc\w{1,5}\b|\bhow (?:many|often)\b|\bwhich\b|\bcount\b|\bwie (?:viele\w?|oft)\b|\bwelche\w?\b|\bcombien\b|\bquel(?:le)?s\b|\bcuant[ao]s\b|\bquant[ao]s\b|\bnumero di\b")
_QUALI_SONO = re.compile(r"quali|in (?:che|quali) giorn\w{1,2}|elenc\w{1,5}|which|welche\w?|quel(?:le)?s")
_OGNI = re.compile(r"\b(?:(?:per|in|di|a|da|con) )?(?:ogni|ciascun[oa]?|ognun[oa]|each|every|jede[rnms]?|chaque|cada) (?:singol[oa] )?([a-z]{3,16})\b|\b(?:per|by|pro|par|por) (?!(?:il|la|lo|i|gli|le|l|un|una|me|noi|favore|piacere|the|my|favor|poi|cortesia|esempio)\b)([a-z]{4,16})\b")
_IN_QUALE = re.compile(r"\b(?:in |a |di |con |per )?(?:qual[ei]?|che|which|what|welche[rnms]?|quel(?:le)?s?|cual|qual) (?:e (?:il |la |lo |l' )?)?([a-z]{3,16})\b")
_UNITA_DI_TEMPO = {"giorno": r"giorn[oi]|giornat[ae]|nott[ei]|mattin[ae]|days?|nights?|tage?n?|nachte?n?|jours?|journees?|nuits?|dias?|noches?|noites?", "settimana": r"settiman[ae]|weeks?|wochen?|semaines?|semanas?", "mese": r"mes[ei]|months?|monate?n?|mois|mes(?:es)?", "anno": r"ann[oi]|years?|jahre?n?|ans?|annees?|anos?"}
_DUE_COSE = re.compile(r",|\b(?:e|ed|and|und|et|y|o|oppure|or|oder|ou|poi)\b")
_CHE_TEMPO = {k: re.compile(v) for k, v in _UNITA_DI_TEMPO.items()}
_IMPEGNO_DEL = re.compile(rf"\b(?:per |entro )?(?:la |il |l' |lo |una? |mia |mio |the |my |den |dem |le |el |o ){{0,2}}(?:visita|controllo|appuntamento|riunione|incontro|colloquio|appointment|meeting|visit|termin|rendez-vous|cita|consulta)(?: [a-z']{{1,12}}){{0,4}} {_K}\b")
_IMPEGNO = re.compile(r"\b(?:vado|devo|vad\w+|andiamo|andro|dobbiamo|appuntamento|visita|riunione|controllo|torno|parto|consegn\w+|entro|appointment|meeting|visit|going|have to|termin|muss|gehe|rendez-vous|dois|vais|cita|consulta|voy|tengo que|vou|tenho que)\b")
# Una frase senza domanda («Io me la segno tutte le mattine») non conta, se ha un verbo e niente che cambi i conti: «la sera non contarla», «senza agosto», «il voto di latino vale doppio».
_VERBI = {k: re.compile(rf"\b(?:{r})\b") for k, r in (
    ("it", r"[a-z]{3,12}iamo|port[aoi]|portano|viene|vengono|vede|vedono|ho|hai|ha|abbiamo|hanno|sono|sei|siamo|era|ero|sta|sto|stai|devo|deve|dobbiamo|vado|va|vorrei|voglio|vuole|vogliono|servo?no|serve|segno|segna|misuro|misura|peso|scrivo|tengo|tiene|uso|chiede|chiesto|puoi|riesci|potresti|trovi|trova|stanno|faccio|fa|fanno"
           r"|dico|penso|credo|so|prendo|prende|corro|cammino|dormo|abito|lavoro|studio|gioco|compro|spendo|pago|bevo|leggo|registro|annoto|apri|guarda|leggi|controlla|prepara|aiutami|dimmi|dammi|ricordo|mando|porto|grazie|ciao"),
    ("en", r"have|has|had|am|is|are|was|i'm|i've|it's|need|want|write|keep|track|measure|weigh|go|going|can you|could you|open|look|please|thanks|thank|hi|hello|log|use|got"),
    ("de", r"habe|hat|bin|ist|sind|brauche|will|muss|messe|schreibe|gehe|kannst|bitte|danke|hallo|notiere|soll"), ("fr", r"j' ai|ai|(?<=[a-z'] )a|suis|est|sont|dois|veux|note|mesure|peux|vais|voudrais|merci|bonjour|salut|tiens|garde"),
    ("es", r"he|soy|estoy|es|esta|son|necesito|quiero|tengo|anoto|mido|puedes|voy|gracias|hola|apunto"), ("pt", r"tenho|estou|preciso|quero|anoto|meco|podes|pode|vou|sou|esta|sao|obrigad[ao]|ola|registo"))}
_CAMBIA = re.compile(r"\b(?:sol[oaie]|soltanto|unicamente|esclu\w+|tranne|eccetto|salvo|senza|non (?:cont|consid|inclu|cal|mett|val|prend|guard|tener)\w*|ignor\w+|togli\w*|tolgo|lev(?:a|ando|iamo)|a parte|invece|se(?! (?:puoi|riesci|possibile|vuoi|hai|ce|c'|e possibile|non ti|ti))|quando(?! (?:puoi|vuoi|hai|riesci))"
                     r"|durante|mentre|ferial\w+|festiv\w+|weekend|week-end|fine settimana|prima (?:di|del|dell'|della|dello)|dopo|da quando|doppi\w*|triplo|val(?:e|gono|ga)|pes(?:a|ano|ata|ato)\b(?! \d)|ponderat\w+|mediana|arroton\w+|consider\w+|conta(?:no|ndo|re|la|le|li|lo)? (?:solo|doppio|come|per|anche)|inclu\w+|sbagliat\w+|errat\w+|corregg\w+"
                     r"|correzion\w+|aggiung\w+|moltiplic\w+|divid\w+|divis\w+|intendo|cioe|ossia|significa|vuol dire|parti da|comincia da|rispetto|confront\w+|oltre a|piu di|meno di|only|just|exclud\w+|except\w*|without|ignore\w*|skip\w*|leave out|don' ?t|do not|not|if(?! (?:you can|possible))|when|while|during|weekdays?|weekends?|before|after"
                     r"|since|double|weigh(?:t|ted|s)\b(?! \d)|median|round\w*|wrong|instead|includ\w+|mean by|nur|ohne|ausser|ignorier\w+|wenn(?! (?:moglich|du kannst))|wahrend|vor|nach|seit|doppelt|gewichtet\w*|rund\w+|falsch\w*|nicht|seulement|sauf|sans|si(?! (?:possible|tu peux|vous pouvez|puedes|es posible|posible))|quand|pendant|avant"
                     r"|apres|depuis|ne|pas|pondere\w*|arrondi\w*|faux|fausse|sin|excepto|cuando|antes|despues|desde|doble|ponderad\w+|redonde\w+|no|apenas|so|sem|exceto|enquanto|depois|dobro|arredond\w+|nao)\b")
_CHIEDE_ALTRO = re.compile(r"\b(?:vogli\w{1,4}|vuole|vorr\w{1,5}|guard\w{1,4}|consider\w{1,5}|prend(?:i|ete|iamo|ere)|usa(?:re|te)?|cont(?:a|ami|are|iamo)|mi (?:serv|interess|bast)\w{1,5}|scegli\w{0,3}|tieni|parl(?:o|iamo)|parti|pensa|limit\w+|riguard\w+|intend\w+|want|need|look|consider|use|take|focus|pick|talk\w*|will|wollen|brauche|mochte|schau\w{0,2}|nimm"
                          r"|betracht\w{1,2}|verwende|veux|voudrais|veut|besoin|regarde\w?|prends|prenez|considere\w{0,2}|utilise\w?|quier\w{1,3}|quisiera|necesito|mira|toma|usa|quero|queria|preciso|olha|veja|pega)\b")
_UN_AIUTO = frozenset("riassunto riepilogo conto conti numeri numero risposta dato dati aiuto mano confronto summary help answer figures numbers zusammenfassung hilfe antwort resume aide reponse chiffres resumen ayuda respuesta resumo ajuda resposta medico dottore dottoressa cardiologo pediatra professore professoressa commercialista banca capo".split())
_PER_CHI = re.compile(r"\b(?:per |al |dal |col |con )?(?:il |la |lo |l' |i |le |un |una |mia |mio |my |the )?(?:mia |mio |nostr[ao] )?(?:medic[oa]|dottor(?:e|essa)?|cardiologo|pediatra|dietolog[oa]|nutrizionista|infermier[ea]|maestr[ao]|prof|professor(?:e|essa)|allenatore|commercialista|capo|consiglio di classe|doctor|arzt|arztin"
                      r"|medecin|docteur|coach|boss|teacher|(?<=per la )(?:scuola|visita)|(?<=per il )controllo)(?: (?:mi |lo |la |le |ci )?(?:vuole|vorrebbe|ha chiesto|chiede|deve|aspetta|wants|needs|asked|asks|will|braucht|mochte|veut|quiere|necesita|quer|precisa)(?: (?:sapere|vedere|avere|to know|to see|know|wissen|savoir|saber|conoscere))?)?\b")
_DA_SCRIVERE = re.compile(r"\b(?:scriv\w{1,4}|prepar\w{1,5}|mand\w{1,4}|fa(?:i|mmi)|invia(?:mi)?|butta giu|write|prepare|draft|send|compose|schreib\w{0,2}|verfass\w{0,2}|ecris|ecrivez|redige[rz]?|prepare[rz]?|escrib\w{1,3}|redacta\w{0,2}|envia\w{0,2}|escrev\w{1,2})(?: (?:me|mir|moi))? (?:un|uno|una|\d|qualche|an?|eine?n?|une|uma?|il|la|the) "
                          r"(?:breve |bel |bella |piccol[oa] |short |quick |kurze |petit |pequeno )?(?:righe?|messagg(?:io|ino)|e?-? ?mail|lettera|letterina|bigliett(?:o|ino)|nota|testo|riassunto|relazione|report|message|letter|note|summary|text|nachricht|brief|notiz|zusammenfassung|lettre|mot|resume|rapport|mensaje|correo|carta|resumen|informe|mensagem|resumo|relatorio)"
                          r"(?: (?:[a-z'·]{1,14}|·+)){0,4}? (?:con|dove|in cui|che (?:dica|dice|riporti)|coi|with|saying|that says|mit|avec|com|que diga)\b")   # «scrivi un messaggio al dottore con la media della pressione»
_INTORNO = re.compile(r"\b(?:(?:nel|nei|in|nelle|for|in|dans|en|im|em) )?(?:giorni|periodo|period|zeitraum|periode|periodo)(?= ·)|\btutt[ieao] (?:i|le|gli|la|il|lo|l') (?:giorni|giorno|mattine|sere|settimane|mesi|mese|anno|righe|volte|dati|valori|misure|numeri|voti|spese|periodo|tabella|colonna|foglio)\b|\b(?:a|ad) (?:oggi|today)\b|\bfin[o']? (?:ad? )?(?:ora|adesso|qui|oggi)\b|\bfinora\b|(?:^|(?<=[.,;!?] )|(?<=\bjack )|(?<=\be ))(?:ora|adesso),? (?=(?:pero |poi )?(?:dimmi|mi|fammi|vorrei|voglio|calcol|guard|dammi|trov|controll|cont|dovrei|devo|ho)\w{0,3}\b)"
                      r"|\b(?:so far|to date|until now|up to now|bisher|bis jetzt|jusqu' (?:a maintenant|ici)|hasta ahora|ate agora)\b|\bnel complesso\b|\b(?:mi |ci )?(?:tir(?:i|a|ami|are|armi|ate)|butt(?:i|a|ami)) (?:fuori|giu)\b|\bin (?:generale|totale|tutto)\b|\bdi solito\b|\ba occhio\b|\bper ora\b|\bper (?:favore|piacere|cortesia)\b|\bpor (?:favor)\b|\bnumero di\b|\bnumber of\b")
_E_ALTA = re.compile(r"\b(?:e|sono|era|erano|is|are|was|ist|sind|est|sont|es|son|sao)(?: (?:un po'|un po|troppo|molto|abbastanza|too|a bit|very|zu|sehr|trop|un peu|tres|muy|demasiado|muito))? (?:alt[aoie]|bass[aoie]|normal[ei]?|buon[aoie]|giust[aoie]|accettabil[ei]|nella norma|high|low|ok|good|hoch|niedrig|gut"
                     r"|elevee?s?|basses?|bonnes?|baj[ao]s?|buen[oa]s?|baix[ao]s?|boa|bom)(?=\s?(?:[?.,;!]|$))")
_E_QUANDO = re.compile(r"\b(?:quando|when|wann|quand|cuando)(?: (?:e|era|e stat[aoie]|e success[ao]|l' ho|sono stat[ei]|was it|were they|war das|c' etait|fue|foi)(?: (?:avut|misurat|pres|fatt)[aoie])?)?(?=\s?(?:[?.,;!]|$))")
_QUANDO_E_STATA = re.compile(r"(?:(?<=^)|(?<=[.?!,;:] )|(?<=\bdimmi )|(?<=\bjack )|(?<=\be ))(?:quando|when|wann|quand|cuando)\b(?=[^,.;:?!]{1,60}·)")
# «di quanto e' salito in media?» e «quanti chili ho preso?» sono una differenza, non una media.
_E_SALITA = re.compile(r"\b(?:sces|salit|risalit|rimast|restat)[oaie]\b(?=(?: [a-z']{1,8}){0,3} qsoglia)|\bstayed\b(?=(?: [a-z']{1,8}){0,3} qsoglia)")
_VIETATE = re.compile(r"\b(?!servi|piace|baste|interesse|andre|sembre)[a-z]{3,}[aei]r(?:ei|ebbe(?:ro)?|emmo)\b|\b(?:gast|pag|ahorr|cobr|vend|gan|dorm|corr|beb|com|pes|tard|poup)[aei]ri?a(?:n|m|s|mos)?\b|\b(?:depens|pai|pay|gagn|dorm|cour|pes|econom)\w{0,4}rai(?:s|t|ent)\b|\bwould (?:i|we|he|she|it|they|you) (?!like|love|want|need|be able)|\bwurden? (?:ich|wir|er|sie)\b|\b(?:di|by|um|de|en|em) (?:quanto|how much|wie ?viel|combien|cuanto)\b(?! (?:e la|e il|era|sono|ho|is|est|es la|es el))|\bandat[aoie] (?:su|giu|in su|in giu|avanti|indietro)\b|\b(?:chil[io]|kg)\b[^.?!]{0,30}\b(?:pres[oi]|mess[oi] su)\b|\b(?:pres[oi]|mess[oi] su)\b[^.?!]{0,30}\b(?:chil[io]|kg)\b|\bgo(?:ne|es)? (?:up|down)\b|"
                      r"\b(?:di|da|con|per|than|of|for|with|de|von|mit|als|avec|que) (?:lui|lei|loro|him|them|ihm|ihnen|elles?|eux|ella|ellos|ellas|eles|elas|ele|ela)\b(?! [a-z])|\b(?:a |di )?(?:che|quale|quali) or[ae]\b|\bwhat time\b|\bum wie viel uhr\b|\ba quelle heure\b|\ba que hora\b")
_LE_E = re.compile(r"(?<!\w)(?:([èÈéÉ]|[eE]['’`´])|[eE])(?![\w'’])")
_E_COMINCIA = re.compile(r"(?:e|ed|and|und|et|y|ma|poi)\b")
_CONFINE = re.compile(r"[.?!;:](?=\s|$)|,(?!\d)|\s[-–—]\s")
_PAROLA = re.compile(r"[^\W_·]+|[€$£%°]")


def _che_lingue(t: str) -> frozenset[str]:
    """La lingua della domanda, o piu' d'una se non si capisce («glicemia media?»)."""
    dette = [p for p in _PAROLA.findall(t) if p.isalpha()]
    volte = {k: sum(p in _LINGUE[k] or p in _SPIE[k] for p in dette) for k in _LINGUE}
    return frozenset(k for k, n in volte.items() if n == max(volte.values()))


class Pezzo:
    """Un pezzo della domanda, fra un segno e l'altro. chiede = c'e' dentro «media», «piu' alto», «quante volte sopra 140»."""

    def __init__(self, inizio: int, fine: int, testo: str):
        self.inizio, self.fine, self.testo, self.chiede, self.parole = inizio, fine, testo, False, []


class Domanda:
    """La domanda letta una volta sola. capita = False: c'e' qualcosa che non si puo' leggere in nessuna tabella."""

    def __init__(self, chiesto: str, nome: str = "", oggi: datetime.date | None = None):
        self.oggi, self.nome, self.perche, self.esempi = oggi or datetime.date.today(), nome, "", 40
        t = _senza_i_file(_liscia(str(chiesto)), nome)
        self.lingue = _che_lingue(t)
        self.innocue = frozenset().union(*(_LINGUE[k] for k in self.lingue))
        self.col_nome = {liscio(x) for x in re.findall(r"(?<=[\w,;'’] )([A-ZÀ-Ý][a-zà-ÿ]{2,20})\b", str(chiesto)[:LETTERE])} - {"jack"} if self.lingue != {"de"} else set()   # «la media di Conti»: li' e' un cognome (26/12/2026)
        trovate, self.capita = _trova_soglie(t, self.lingue == {"en"})
        self.soglie, pezzi, da = [], [], 0
        for a, b, ss in trovate:
            pezzi += [t[da:a], f" qsoglia{chr(97 + len(self.soglie))} " if ss else " "]
            if ss:
                self.soglie.append(ss)
            da = b
        self.testo = _coi_segni(" ".join(("".join(pezzi) + t[da:]).split()), self.oggi)
        quali_e, dove_e = [bool(m[1]) for m in _LE_E.finditer(str(chiesto)[:LETTERE])], [m.start() for m in re.finditer(r"\be\b", self.testo)]
        self.e_verbo = {q for q, verbo in zip(dove_e, quali_e) if verbo} if len(dove_e) == len(quali_e) else set()   # «il file e' questo», non «a casa e a scuola»
        t = _IMPEGNO_DEL.sub(lambda m: "·" * len(m[0]), self.testo)
        self.periodi, t = _trova_quando(t)
        self.capita = self.capita and len(self.soglie) <= 4 and not _VIETATE.search(t)
        self._leggi(t)

    def _copri(self, t: str, cerca: re.Pattern, segno: str = "·") -> tuple[str, list[re.Match]]:
        trovate = list(cerca.finditer(t))
        for m in trovate:
            t = t[:m.start()] + segno * (m.end() - m.start()) + t[m.end():]
        return t, trovate

    def _leggi(self, t: str) -> None:
        """Che cosa chiede; quello che si e' capito diventa «·», e le parole rimaste le deve riconoscere la tabella."""
        chiedono: list[int] = []
        for m in _NON_MEDIA.finditer(t):   # «fa le medie», «taglia media»: quella parola deve riconoscerla la tabella, e di solito non la riconosce
            t = t[:m.start()] + re.sub(r"medi", "qedi", m[0]) + t[m.end():]
        t, x = self._copri(t, _MEDIA_PIU_ALTA)
        self.media_estrema, dove_media = bool(x), [m.start() for m in x]
        t, mesi = self._copri(t, _MESE_PER_MESE)
        self.di_ogni_giorno = bool(_DI_OGNI_GIORNO.search(t))
        t, giorno = self._copri(t, _AL_GIORNO)
        t, mese = self._copri(t, _AL_MESE)
        t, altri = self._copri(t, _ALTRI_GIRI)
        self.mese_per_mese, self.al_giorno, self.al_mese, self.altri_giri = bool(mesi), giorno, mese, altri
        t, x = self._copri(t, _PONDERATA)
        self.ponderata = bool(x)
        t, x = self._copri(t, _LA_MEDIA)
        dove_media += [m.start() for m in x]
        self.media = bool(dove_media)
        t, x = self._copri(t, _ARITMETICA) if not self.ponderata else (t, [])
        self.aritmetica = bool(x)
        t, x = self._copri(t, _ESTREMO)
        self.aggettivi = [(m.start(), m[0].split()[-1]) for m in x]   # «il piu' vecchio» vuole una colonna con l'eta'
        self.estremi = bool(x) or bool(_MASSIMO.search(t))
        self.dove_estremi = [m.start() for m in x] + [m.start() for m in _MASSIMO.finditer(t)]
        self.di_piu = m = _DI_PIU.search(t)
        if m:
            t = t[:m.start(1)] + "·" * len(m[1]) + t[m.end(1):]
            self.estremi, self.dove_estremi = True, [*self.dove_estremi, m.start(1)]
        t, _x = self._copri(t, _QUELLA)
        t, x = self._copri(t, _CON_PIU)
        self.con_piu = bool(x)
        self.estremi, self.dove_estremi = self.estremi or bool(x), self.dove_estremi + [m.start() for m in x]
        if self.media:
            t, _x = self._copri(t, _QUELLA_DI)
        t, x = self._copri(t, _DA_SCRIVERE)
        self.da_scrivere = bool(x)
        t, _x = self._copri(t, _INTORNO)
        t, _x = self._copri(t, _E_SALITA)
        t, x = self._copri(t, _E_ALTA)
        self.un_parere = bool(x)
        if self.aggettivi or self.soglie:
            t, _x = self._copri(t, _E_QUANDO)
        if self.aggettivi and not self.media and not self.soglie:   # «quando ha avuto la febbre piu' alta?»
            t, _x = self._copri(t, _QUANDO_E_STATA)
        self.quante = [m.start() for m in _QUANTE.finditer(t)]
        self.quali = {m.start() for m in _QUANTE.finditer(t) if _QUALI_SONO.fullmatch(m[0])}
        t, per_chi = self._copri(t, _PER_CHI)
        self.per_chi = [p for m in per_chi for p in _PAROLA.findall(m[0])]
        self.per_ogni = [(m.start(1) if m[1] else m.start(2), m[1] or m[2], m.start()) for m in _OGNI.finditer(t)]
        self.per_ogni = [(m.end() - len(m[1]), m[1], m.start()) for m in _X_PER_X.finditer(t)] + self.per_ogni
        self.volte = {m.start(1) for m in _VOLTE.finditer(t)}   # «how many times» non e' la colonna «Time»
        self.in_quale = [(m.start(1), m[1], m.start()) for m in _IN_QUALE.finditer(t)]
        self.dove_media = sorted(dove_media)
        chiedono = [*self.dove_media, *self.dove_estremi, *(m.start() for m in re.finditer(r"qsoglia[a-d]", t))]
        self.pezzi, da = [], 0
        for m in [*_CONFINE.finditer(t), None]:
            fine = m.start() if m else len(t)
            if t[da:fine].strip():
                self.pezzi.append(Pezzo(da, fine, t[da:fine]))
            da = m.end() if m else fine
        self.pezzi = self._uniti(self.pezzi, chiedono, t)
        for z in self.pezzi:
            z.chiede = any(z.inizio <= d < z.fine for d in chiedono)
            z.parole = [(m[0], z.inizio + m.start()) for m in _PAROLA.finditer(z.testo)]
        self.t = t

    def _uniti(self, pezzi: list[Pezzo], chiedono: list[int], t: str) -> list[Pezzo]:
        """«Quanto spendo al mese, in media?», «In media, quanto dormo?»: la virgola non fa due domande."""
        fuori: list[Pezzo] = []
        povero = lambda z: any(z.inizio <= d < z.fine for d in chiedono) and all(p in self.innocue for p in _PAROLA.findall(z.testo))  # noqa: E731
        for z in pezzi:
            prima = fuori[-1] if fuori else None
            if prima and t[prima.fine:z.inizio].strip() == "," and (povero(z) or povero(prima)) and not (_E_COMINCIA.match(z.testo.strip()) and any(z.inizio <= d < z.fine for d in chiedono) and any(prima.inizio <= d < prima.fine for d in chiedono)):
                fuori[-1] = Pezzo(prima.inizio, z.fine, t[prima.inizio:z.fine].replace(",", " "))
            else:
                fuori.append(z)
        return fuori

    def pezzo_di(self, dove: int) -> Pezzo | None:
        return next((z for z in self.pezzi if z.inizio <= dove < z.fine), None)

    def di_contorno(self, z: Pezzo, restano: list[tuple[str, int]], cambia: re.Pattern = _CAMBIA) -> bool:
        """«Devo portarla al medico, ho la visita»: una frase che non cambia i conti, anche con parole che nella tabella non ci sono (restano: quali, e dove). «A scuola», «voglio i martedi'», «il file e' spese.xlsx con Marta» li cambiano."""
        if cambia.search(z.testo) or not any(z.inizio <= q < min(z.fine, z.inizio + 80) for q in self.e_verbo) and not all(_VERBI[k].search(z.testo[:80]) for k in self.lingue):
            return False
        for m in _CHIEDE_ALTRO.finditer(z.testo):   # che cosa vuole. «Mi serve per dividere le prove» dice perche'
            if re.match(r" (?:(?:it|them|this|es|sie|le|les|lo|los|las|os) )?(?:per|for|to|fur|zum|zur|pour|para)\b", z.testo[m.end():]):
                continue
            a = max((e.end() for e in re.finditer(r"\b(?:e|ed|ma|perche|and|but|because|und|aber|weil|et|mais|car|y|pero|porque)\b", z.testo[:m.start()])), default=0) + z.inizio
            if any(p not in _UN_AIUTO for p, dove in restano if dove >= a):
                return False
        for m in re.finditer(r"\bfile((?: [a-z']+){1,6})", z.testo):   # subito dopo il file, senza un verbo in mezzo
            for p in re.finditer(r"[a-z]+", m[1]):
                qui = z.inizio + m.start(1) + p.start()
                if qui in self.e_verbo or any(_VERBI[k].fullmatch(p[0]) for k in self.lingue) or p[0] in ("che", "c", "trovi", "dove", "that", "which", "wo", "der", "die", "das", "qui", "que", "ou", "donde", "onde"):
                    break
                if any(dove == qui for _p, dove in restano):
                    return False
        return True


# ---- che cosa vuole da una tabella

class Soglie:
    """«sopra 140 e sotto 160» della massima: tutte insieme sulla stessa colonna (come = «e»), o almeno una («o»). colonne = quelle a cui si puo' riferire."""

    def __init__(self, soglie: list[Soglia], colonne: list, come: str = "e", unita: str = "righe", insiste: bool = True):
        self.soglie, self.colonne, self.come, self.unita, self.insiste = soglie, colonne, come, unita, insiste

    def vale(self, v: float, per: float = 1) -> bool:
        return (all if self.come == "e" else any)(s.vale(v, per) for s in self.soglie)

    def dice(self) -> str:
        return f" {self.come} ".join(s.dice() for s in self.soglie)


class Voluto:
    """La domanda, letta su una tabella. colonne: per la media e gli estremi; giri: [(come si chiama, le righe)]; gruppi: gli stessi, uno per materia o per mese."""

    def __init__(self):
        self.colonne: list = []
        self.di_estremi: list = []   # quelle di cui vuole solo il valore piu' alto o piu' basso
        self.nominate = self.scelta = self.media_estrema = self.per_riga = False
        self.sicuro = True
        self.giri: list[tuple[str, list[int]]] = []
        self.gruppi: list[tuple[str, list[int]]] = []
        self.soglie: list[Soglie] = []
        self.insieme: list[Soglie] = []   # «sopra 140/90»: quante volte almeno una, quante tutt'e due
        self.filtro: Soglie | None = None
        self.niente = self.periodo = self.voce = ""
        self.ultime: tuple = ()   # «gli ultimi 3 voti»: (quanti, gli ultimi?, righe della tabella?)
        self.al_giorno = self.al_mese = self.media = self.estremi = self.solo_i_gruppi = self.di_ogni_giorno = False
        self.righe_sicure = True   # il periodo e le righe non hanno dubbi; sicuro lo dice anche delle colonne
        self.calendario: Calendario | None = None
        self.date: tuple[datetime.date, datetime.date] | None = None


_PARTICIPI = re.compile(r"(?:andat|pres|tenut|segnat|scritt|registrat|annotat|fatt|mess|richiest|stat)[oaie]")
_CON_L_ARTICOLO = re.compile(r"\b(?:il|lo|la|i|gli|l'|al|allo|alla|ai|agli|alle|all'|del|dello|della|dei|degli|delle|dell'|nel|nello|nella|nei|negli|nelle|nell'|sul|sullo|sulla|sui|sugli|sulle|sull'|uno|una|un'?|d'|solo) $")
_SOLTANTO = re.compile(r"solo|sola|soltanto|solamente|unicamente|only|just|nur|seulement|uniquement|solamente|unicamente|apenas|somente")
_SOLO_IL_TEMPO = re.compile(r"[a-z]+(?: (?:a|ad|in|nel|di|del|da|per|il|la|for|on|since|from|im|den|dem|en|au|em|no|de))*(?: ·|·)")   # «solo a dicembre»: anche con «sopra 140»
_ESCLUDE = re.compile(r"\b(?:esclus[oaie]|escludendo|tranne|eccetto|salvo|senza(?: contare| considerare)?|a parte|except(?: for)?|excluding|without|ausser|ohne|sauf|sans|excepto|sin|exceto|sem)(?: (?:il|la|lo|i|gli|le|l'|quell[aoie]|di|del|della|dei|delle|the|den|die|das|les|el|los|o|a|os|as)){0,3} $")
_A_CENA = re.compile(r"colazione|pranzo|cena|merenda|mattin[ao]|sera|notte|digiuno|riposo|casa|scuola|lavoro|breakfast|lunch|dinner|night|rest|home|mittag|abend|midi|soir|diner|mediodia|almoco|jantar")
_ALTRI_SOLDI = re.compile(r"contant[ei]|carte?|bancomat|pos|cash|cards?|interess[ei]|interest|zinsen|interets|capitale|canone|affitt[oi]|rent|miete|loyer|rat[ae]|acconto|manc(?:ia|e)|tips?|versat[oaie]|efectivo|tarjeta|dinheiro|cartao|especes|iva|vat|sconto")
_LA_FEBBRE = re.compile(r"febbr|fever|fieber|fievre|fiebre|febre")
_LA_PRESSIONE = re.compile(r"pression|pressure|blood|blutdruck|druck|tension|presion|tensao|pressao|arterios|arterial|sangu|mmhg|sistol|diastol|systol")
_CONSUMA = re.compile(r"consum|verbrauch|consomm|usage")
_DEL_TEMPO = re.compile(r"meteo\w*|clima|weather|wetter|piogg\w*|vento|wind|rain|regen|pluie|vent|lluvia|viento|chuva|umidita|previsioni|temperatur\w*|gradi")
_DI_NOTE = re.compile(r"not[ae]|comment|osservazion|remark|memo|appunt|bemerkung|remarque|observa")
_DI_PERSONE = re.compile(r"(?:alunn|student|nom[ei]|cognom|client|giocator|atlet|pazient|person|soci|iscritt|dipendent|operai|collegh|figli|bambin|name|player|customer|patient|employee|member|schuler|spieler|kunde|mitarbeiter|eleve|joueur|nombre|jugador|empleado|aluno|jogador|funcionario|chi|ragazz|famil|utente|fornitor|venditor|agente|autista)")
_IN_ENTRATA = re.compile(r"\b(?:stipendi\w*|rimbors\w+|accredit\w+|incass\w+|entrat[ae]|bonifico (?:da|in entrata|ricevuto)|vendit[ae]|salary|income|refund|gehalt|salaire|nomina|salario)\b")
_SPENDE = re.compile(r"\b(?:spend\w+|spes[oei]|spesa|spent|cost\w+|uscit[ae]|ausgegeben|ausgeb\w+|depens\w+|gast\w+)\b")
_ANNO_O_MESE = re.compile(r"(?:19|20)\d\d")
_COL_NOME_DI_UN_MESE = re.compile(rf"({_M}|mai|may|mars|march|{'|'.join(sorted(_CORTI, key=len, reverse=True))})\.?(?: (20\d\d))?")
_E_LA_MEDIA = re.compile(r"^·+(?: (?!(?:chi|che|cui|quando|se|quell[aeio]|who|that|which|when|where|if|wer|wenn|wo|qui|que|quand|si|quien|cuando|quem|quando|coi|con|with|mit|avec|com)\b)[^\W\d]+'?){0,5}? (?:e|sono|era|erano|sta|stanno|resta|supera|is|was|are|ist|war|est|es|sia)(?: (?:gia|sempre|ancora|mai|always|still|already|immer|noch|toujours|siempre|sempre))? $")


def _mese_della_colonna(nome: str) -> tuple[int, int | None] | None:
    m = _COL_NOME_DI_UN_MESE.fullmatch(liscio(nome).strip())
    return ((_MESE_DI.get(m[1]) or _CORTI.get(m[1])), int(m[2]) if m[2] else None) if m else None


class _Lettura:
    """Le parole della domanda e quelle della tabella, una volta: chi ha riconosciuto che cosa."""

    def __init__(self, d: Domanda, tavola):
        self.d, self.tavola = d, tavola
        self.parole = [(p, dove, z) for z in d.pezzi for p, dove in z.parole if not p.startswith("qsoglia")]
        self.forme = frozenset().union(*(forme(p) for p, _d, _z in self.parole)) if self.parole else frozenset()
        self.usate: dict[int, str] = {}
        self.non_ne_parla = ""
        self.di_tutta: set[str] = set()   # le attivita' di cui parla la tabella: il sonno, la bici
        self.a_occhio: set[int] = set()   # parole che vanno bene per due colonne insieme: «la temperatura», con la minima e la massima
        self._tagli: list[int] | None = None
        self.colonne: dict[int, list] = {}   # dove sta la parola -> le colonne che nomina
        self.voci: list[tuple[int, str, list[int], list[int], bool]] = []   # (colonna di parole, voce, righe, dove, esclusa?)

    def di_fila(self, nomi: tuple[str, ...]) -> list[list[int]]:
        """Dove quel nome e' detto per intero: le sue parole vicine, in qualunque ordine («Leo Verdolini», «ore che ho dormito» no)."""
        if any(forme(n).isdisjoint(self.forme) for n in nomi):
            return []
        fuori, i = [], 0
        while i < len(self.parole):
            manca, dove, vuoti, j = list(nomi), [], 0, i
            while manca and j < len(self.parole) and self.parole[j][2] is self.parole[i][2]:
                p, qui, _z = self.parole[j]
                quale = next((n for n in manca if stessa(n, p)), None)
                if quale is not None:
                    manca.remove(quale)
                    dove.append(qui)
                    vuoti = 0
                elif dove and p in _IN_MEZZO and vuoti < 2:
                    vuoti += 1
                else:
                    break
                j += 1
            if not manca:
                fuori.append(dove)
                i = j
            else:
                i += 1
        return fuori

    # -- le colonne
    def trova_colonne(self) -> None:
        misure = self.tavola.misure
        per_intero: set[int] = set()
        for m in sorted(misure, key=lambda m: -len(parole(m.nome))):
            for dove in self.di_fila(parole(m.nome)):
                if len(dove) == 1 and (dove[0] in per_intero or dove[0] in self.d.volte):   # «Compito 1» e' gia' detto per intero
                    continue
                for x in dove:
                    self.colonne.setdefault(x, []).append(m)
                    per_intero.add(x)
        for m in misure:
            for n in parole(m.nome):
                if n.isdigit() or len(n) < 2 and n not in "€%" or forme(n).isdisjoint(self.forme):
                    continue
                for p, dove, _z in self.parole:
                    if dove not in per_intero and p not in self.d.innocue and stessa(n, p):
                        self.colonne.setdefault(dove, [])
                        if m not in self.colonne[dove]:
                            self.colonne[dove].append(m)
        dette = {dove for dove in self.colonne if self.parola(dove) not in self.d.innocue}
        if dette:   # «il valore medio della quota», con una colonna «Valore» e una «Quota»
            self.colonne = {dove: c for dove, c in self.colonne.items() if dove in dette}
        self.per_intero = per_intero
        for dove in self.colonne:
            self.usate[dove] = "colonna"

    def parola(self, dove: int) -> str:
        return next((p for p, qui, _z in self.parole if qui == dove), "")

    # -- le voci: «matematica», «Verdolini», «benzina»
    def trova_voci(self) -> bool:
        """False = una parola vuol dire due cose, e non si sa quale."""
        for c, (nome, _celle) in enumerate(self.tavola.parole):
            gruppi, mie = self.tavola.voci(c), []
            for voce, righe in gruppi.items():
                nomi = parole(voce)
                if not nomi or len(voce) > 60 or forme(nomi[0]).isdisjoint(self.forme) or all(p in _IN_MEZZO for p in nomi):
                    continue
                contorno = all(p in self.d.innocue or p in _IN_MEZZO for p in nomi)
                for dove in self.di_fila(nomi):
                    if contorno:   # «la media degli scritti» e' la voce, «i voti che ho scritto» no
                        prima = self.d.t[max(0, min(dove) - 14):min(dove)]
                        if len(nomi) > 2 or re.search(r"\b(?:ho|hai|ha|abbiamo|hanno|avevo|aveva|sono|e|era|stat[aoie]|mi|me|li|l'|che|i've|have|has|habe|hat|ai|a|he|tenho|this|quest[aoie]) $", prima):
                            continue
                        if not re.search(r"\b(?:il|lo|la|i|gli|le|un|una|di|del|dello|della|dei|degli|delle|nel|nello|nella|nei|negli|nelle|per|con|all'|agli|alle|the|of|for|in|on|der|die|das|des|den|dem|fur|les|du|pour|el|los|las|para|por|os|as|do|da|dos|das) $", prima):
                            return False
                    mie.append((voce, righe, dove))
            mie = [x for x in mie if not any(set(x[2]) < set(y[2]) for y in mie)]   # «Mario Padre» non e' anche «Mario»
            for voce, righe, dove in sorted(mie, key=lambda x: min(x[2])):
                parola = self.parola(dove[0])
                if any(p in self.d.per_chi for p in parole(voce)):
                    return False
                certa = len(dove) == 1 and parola in ("spesa", "spese")
                if certa and (come := self._la_spesa(dove[0], parola, gruppi, nome)) != "voce":
                    if not come:
                        return False
                    continue
                if any(x in self.colonne for x in dove):   # «Spesa» e' una voce e anche una colonna
                    if len(dove) == 1:
                        return False
                    for x in dove:
                        self.colonne.pop(x, None)
                if self._quasi_uguali(voce, gruppi) or not certa and len(righe) < len(self.tavola.righe) and all(any(stessa(p, q) for q in self.tavola.di_che) for p in parole(voce)):
                    return False
                esclusa = bool(m := _ESCLUDE.search(self.d.t[max(0, min(dove) - 40):min(dove)]))
                if not esclusa and any(e and cc == c and max(d) < min(dove) and re.fullmatch(r"[^ ]+(?:,| e| ed| and| o| und| et| y| ou)(?: (?:il|la|lo|l'|the|di|del|della))? ", self.d.t[max(d):min(dove)]) for cc, _v, _r, d, e in self.voci):   # «tranne matematica e italiano»
                    self.voci.append((c, voce, righe, dove, True))
                    self.usate.update(dict.fromkeys(dove, "voce"))
                    continue
                if esclusa:
                    da = max(0, min(dove) - 40) + m.start()
                    self.usate.update({qui: "escluso" for _p, qui, _z in self.parole if da <= qui < min(dove)})
                self.voci.append((c, voce, righe, dove, esclusa))
                self.usate.update(dict.fromkeys(dove, "voce"))
            if not mie and (_DI_PERSONE.match(liscio(nome)) or nome.startswith("colonna ")):   # «che media ha Verdolini?», e in tabella c'e' «Verdolini Leo»
                for p, dove, _z in self.parole:
                    if dove in self.usate or len(p) < 3 or p in self.d.innocue and p not in self.d.col_nome or p in self.d.per_chi or any(cc[1].match(p) and any(cc[2].match(n) for m in self.tavola.misure for n in parole(m.nome)) for cc in _CONCETTI):
                        continue
                    if len(suoi := [(v, r) for v, r in gruppi.items() if p in parole(v)]) == 1:
                        self.voci.append((c, suoi[0][0], suoi[0][1], [dove], False))
                        self.usate[dove] = "voce"
                    elif suoi:   # due Verdolini
                        return False
        viste: dict[tuple, int] = {}
        for c, _v, _r, dove, _e in self.voci:   # la stessa parola in due colonne diverse
            if viste.setdefault(tuple(sorted(dove)), c) != c:
                return False
        return True

    def _la_spesa(self, dove: int, parola: str, gruppi: dict, nome: str) -> str:
        """«la spesa piu' alta» e' una spesa qualunque, «quanto spendo per la spesa» e' la voce «Spesa». "" = non si sa."""
        if len(gruppi) <= 3 and any(_IN_ENTRATA.search(v) for v in gruppi) or re.match(r"tipo|type|movimento|segno", liscio(nome)):
            return "voce"
        prima, dopo = self.d.testo[max(0, dove - 30):dove], self.d.testo[dove + len(parola):dove + len(parola) + 30]
        if re.search(r"\b(?:per|di|alla|fare|facendo|faccio)(?: la)? $", prima):
            return "voce" if re.search(r"\bspen\w+|\bspeso\b|\bcost\w+|\bvolt[ae]\b", self.d.testo) and parola == "spesa" else "spese" if parola == "spese" else ""
        if parola == "spese" or re.match(r" (?:e |era |e stata )?(?:in )?(?:la )?(?:medi[ao]\b|piu |massim|minim|mensile|giornaliera|total|qsoglia)", dopo) or re.search(r"\b(?:singol[ao]|media|massima|minima|ogni|una) $", prima):
            return "spese"
        return ""

    def _quasi_uguali(self, voce: str, gruppi: dict) -> bool:
        """Nella stessa colonna c'e' anche «Mat.», «Matematca», «Cena con Marta»: quali righe voleva?"""
        sue = set(parole(voce))
        for altra in gruppi if len(gruppi) <= 400 else ():
            if altra == voce:
                continue
            a = set(parole(altra))
            if sue < a or altra.endswith(".") and len(altra) > 2 and voce.startswith(altra[:-1]) or len(voce) > 5 and abs(len(altra) - len(voce)) <= 1 and altra[:2] == voce[:2] and not (forme(altra) & forme(voce)) and difflib.SequenceMatcher(None, altra, voce).ratio() > 0.85:
                return True
        return False

    # -- di che cosa parla: «quanto dormo», «la pressione», «il piu' vecchio»
    def trova_concetti(self) -> None:
        campi, d = _campi(self.d), self.d
        zona = lambda dove: next((k for k, (a, b, _s) in enumerate(campi) if a <= dove < b), -1)  # noqa: E731
        dette = {(zona(dove), id(m)) for dove, c in self.colonne.items() for m in c}
        nomi = {id(m): (parole(m.nome), liscio(m.unita).strip(), m.ore, (_scala_di(m) or ("",))[0]) for m in self.tavola.misure}
        prezzi, totali = re.compile(r"prezz|costo|price|cost|preis|prix|prec"), re.compile(r"total|import|spes|amount|euro|summe|betrag|montant")
        aggettivi = {dove for dove, _a in d.aggettivi}
        per_nome: dict[int, list] = {}
        for dove, c in self.colonne.items():
            per_nome.setdefault(self.tratto(dove), []).extend(c)
        del_titolo, viste = _famiglie(self.tavola.di_che), []
        delle_voci = [{k for v in celle if v for k in _famiglie(parole(liscio(v)))} for nome, celle in self.tavola.parole if not _DI_NOTE.match(liscio(nome)) and sum(bool(_famiglie(parole(liscio(v)))) for v in celle[:400] if v) >= 0.6 * max(1, sum(bool(v) for v in celle[:400]))]
        di_tutta = self.di_tutta = del_titolo.union(*delle_voci) | {k for nome in self.tavola.nomi for k in _famiglie(parole(nome))}
        for p, dove in [*((p, dove) for p, dove, _z in self.parole if dove not in self.usate), *((a, dove) for dove, a in d.aggettivi)]:
            suoi = [c for c in _CONCETTI if c[1].match(p)]
            if not suoi or p in d.innocue and p not in ("ora", "ore") or any(stessa(p, n) for nome, _c in self.tavola.parole for n in parole(nome)):
                continue
            quali, sua, unita = [m for m in self.tavola.misure if any(self._parla_di(c, *nomi[id(m)]) for c in suoi) and self._ci_sta(p, m, nomi[id(m)][0])], _famiglie((p,)), _scala(p)
            if unita:   # «quanti kWh», e la colonna e' in metri cubi
                quali = [m for m in quali if nomi[id(m)][3] in ("", "?", unita[0]) or {nomi[id(m)][3], unita[0]} <= set(_VALUTE) or unita[0] in ("lunghezza", "miglia") and nomi[id(m)][3] in ("lunghezza", "miglia")]
            if any(c[0] in ("peso", "altezza") for c in suoi) and any((zona(dove), id(m)) in dette for m in self.tavola.misure if m not in quali and nomi[id(m)][1] and any(c[2].match(nomi[id(m)][1]) for c in suoi)):   # «quanto pesa in media Ada», e la colonna «Ada» dice «6,2 kg»
                self.usate[dove] = "concetto"
                continue
            if _CONSUMA.match(p) and quali and (any(re.match(r"km|chilometr|kilomet|miles|contachilometr", n) for m in self.tavola.misure for n in nomi[id(m)][0]) or "auto" in del_titolo) and not any(dove2 in self.colonne and self.tratto(dove2) == self.tratto(dove) for dove2 in self.colonne):   # il consumo dell'auto sono i litri per cento chilometri, non quelli di un pieno
                self.non_ne_parla = p
                continue
            if not quali and any(c[0] == "temperatura" for c in suoi) and any(_DEL_TEMPO.fullmatch(x) for x in (*self.tavola.di_che, *(n for nome in self.tavola.nomi for n in parole(nome)))) and not any(c[0] == "pressione" and c[1].match(x) for c in _CONCETTI for x in self.tavola.di_che):
                quali = [m for m in self.tavola.misure if _di_pressione(m)] if not _LA_FEBBRE.match(p) else []
                self.a_occhio.add(dove)
            if p == "impiego":   # «quanto ci mette»: anche i giorni
                quali = [m for m in self.tavola.misure if (s := _scala_di(m)) and s[0] == "tempo"] or quali
            if len(p) >= 6 and (stretti := [m for m in quali if any(n[:6] == p[:6] for n in nomi[id(m)][0])]):   # «il consumo», e ci sono i kWh prodotti, consumati e venduti
                quali = stretti
            contati = zona(dove) >= 0 and not _SI_CONTANO.fullmatch(p) and bool(_QUANTI_DI_LORO.search(d.t[max(0, dove - 30):dove]))
            if contati and (quali or any(stessa(p, s) for s in self.tavola.di_che)):   # «quanti libri hanno preso almeno 8»: i libri sono le righe, non le pagine
                self.usate[dove] = "righe"
                continue
            if p == "peso" and quali and re.search(r"\bquanto(?: ho)? $", d.t[max(0, dove - 12):dove]) and not any(stessa("peso", n) for m in quali for n in nomi[id(m)][0]) and any(len(self.tavola.voci(k)) > 1 and not _DI_NOTE.match(liscio(nome)) for k, (nome, _c) in enumerate(self.tavola.parole)):
                self.non_ne_parla = p   # «quanto peso?», e i kg sono quelli della panca e dello squat
                continue
            if sua:   # «quante ore ho lavorato?», e la tabella e' quella del sonno
                vicine = [m for m in per_nome.get(self.tratto(dove)) or quali if _d_accordo(sua, _famiglie(nomi[id(m)][0]))]
                if (quali or per_nome.get(self.tratto(dove))) and not vicine or not any(sua & _famiglie(nomi[id(m)][0]) for m in vicine) and not (_d_accordo(sua, del_titolo) and all(_d_accordo(sua, v) for v in delle_voci)):
                    continue
                quali = [m for m in quali if m in vicine] or quali
                if quali and sua & (_SPORT | {"auto"}):   # «quanto corro in media», e ci sono i km e i minuti: tutt'e due
                    quali = quali + [m for m in self.tavola.misure if m not in quali and any(self._parla_di(c, *nomi[id(m)]) for c in _CONCETTI if c[0] == "ore")]
            viste.append((p, dove, any(c[0] in _DI_SOLDI for c in suoi), quali, bool(sua)))
        dette_insieme = [f for p, dove, z in self.parole if z.chiede and dove not in self.usate and p not in d.innocue and (f := _famiglie((p,)))]
        if any(not _d_accordo(a, b) for a in dette_insieme for b in dette_insieme):   # «quante ore ho lavorato di corsa?»
            self.non_ne_parla = "due attivita'"
            return
        coi_soldi = {self.tratto(dove) for _p, dove, soldi, _q, _s in viste if soldi}
        for p, dove, soldi, quali, attivita in viste:
            qui = per_nome.get(self.tratto(dove))
            if any((zona(dove), id(m)) in dette for m in quali):
                self.usate[dove] = "concetto"
                larghe = [q for q in self.colonne if self.tratto(q) == self.tratto(dove) and len(self.colonne[q]) > 1 and self.usate.get(q) == "colonna"]
                for q in larghe if not soldi and not attivita else ():   # «quanti kWh produco», e sono in kWh tutte e tre le colonne: quella dei prodotti
                    self.colonne[q] = [m for m in self.colonne[q] if m in quali] or self.colonne[q]
            elif qui and attivita and not soldi and _FA.search(d.t[max(0, dove - 16):dove]) and any(c[0] in _SI_FA for m in qui for c in _CONCETTI if any(c[2].match(n) for n in (*nomi[id(m)][0], nomi[id(m)][1]))):   # «quanto tempo corro», «ore di sonno»: il tempo, non i km. «Il battito medio in palestra» no
                self.usate[dove] = "concetto"
            elif qui and dove not in aggettivi and not soldi and any(stessa(p, s) for s in self.tavola.di_che) and not any(cc[0] in ("km", "passi", "ore") and cc[2].match(p) for cc in _CONCETTI):
                self.usate[dove] = "titolo"
            elif qui and soldi and not quali and dove not in aggettivi and all(any(_ALTRI_SOLDI.fullmatch(n) for n in nomi[id(m)][0]) for m in qui):   # «quanti interessi pago»
                self.usate[dove] = "concetto"
            elif qui and dove not in aggettivi and quali or qui and soldi and not quali and dove not in aggettivi:   # «quanto costa in media un kWh»: due cose, e quello che vuole non e' ne' l'una ne' l'altra
                self.non_ne_parla = p
            elif quali and not soldi and self.tratto(dove) in coi_soldi and zona(dove) < 0 and _QUANTI_DI_LORO.search(d.t[max(0, dove - 30):dove]) and not any(k in _DI_SOLDI for m in quali for c in _CONCETTI for k in (c[0],) if any(c[2].match(n) for n in nomi[id(m)][0])):   # «quanti pezzi vendo»: i pezzi
                self.colonne[dove] = quali
                self.usate[dove] = "concetto"
                self.usate.update({q: "concetto" for _p, q, s, _q, _a in viste if s and self.tratto(q) == self.tratto(dove) and q not in aggettivi})
                coi_soldi = coi_soldi - {self.tratto(dove)}
            elif quali and not soldi and self.tratto(dove) in coi_soldi:   # «quanto spendo di litri»: i soldi. «Quanto pago por hora» e' una divisione
                if attivita and _famiglie((p,)) & di_tutta or not attivita and re.search(r"\b(?:di|d'|del|della|dei|delle|in|nel|nella|per (?:il|la|i|le|l')|of|on|for|fur|de|du|des|en|em|do|da) $", d.t[max(0, dove - 10):dove]):
                    self.usate[dove] = "concetto"
                else:
                    self.non_ne_parla = p
            elif quali:
                if any(totali.match(x) for m in quali for x in nomi[id(m)][0]):
                    quali = [m for m in quali if not any(prezzi.match(x) for x in nomi[id(m)][0])] or quali
                self.colonne[dove] = quali
                self.usate[dove] = "concetto"
            elif any(c[1].match(x) or c[2].match(x) for c in _CONCETTI if c[1].match(p) for x in self.tavola.di_che) or attivita and _famiglie((p,)) & del_titolo:
                self.usate[dove] = "titolo"
            elif dove in aggettivi:
                self.non_ne_parla = p
        for cerca, colonna in _DI_CHE_PARLA:   # «quanto spendo di luce», e c'e' una colonna di kWh
            for p, dove, _z in self.parole:
                if dove not in self.usate and cerca.fullmatch(p) and (any(colonna.search(x) for x in self.tavola.di_che) or any(colonna.search(x) for m in self.tavola.misure for x in (*nomi[id(m)][0], nomi[id(m)][1]))):
                    self.usate[dove] = "di che parla"

    def di_nome(self, dove: int) -> set[int]:
        """Le colonne che in quel pezzetto sono dette col loro nome."""
        return {id(m) for q in self.per_intero if self.tratto(q) == self.tratto(dove) for m in self.colonne.get(q, ())}

    def tratto(self, dove: int) -> int:
        """In quale pezzetto sta, fra una «e» e l'altra: due colonne nello stesso pezzetto sono una cosa sola, o un rapporto fra le due."""
        if self._tagli is None:
            self._tagli = [m.start() for m in _DUE_COSE.finditer(self.d.t)] + [z.fine for z in self.d.pezzi]
        return sum(x < dove for x in self._tagli)

    def accorda(self) -> bool:
        """False = nello stesso pezzetto ci sono due colonne diverse: «l'incasso medio a cliente», «gli euro al litro». Se una parola restringe l'altra («la temperatura esterna») vale quella piu' stretta."""
        soglie = [m.start() for m in re.finditer(r"qsoglia", self.d.t)]
        gruppi: dict[tuple, list[int]] = {}
        for dove in sorted(self.colonne):
            if (z := self.d.pezzo_di(dove)) and z.chiede:
                gruppi.setdefault((self.tratto(dove), sum(s < dove for s in soglie)), []).append(dove)
        for posti in gruppi.values():
            insieme = [m for m in self.colonne[posti[0]] if all(any(m is y for y in self.colonne[q]) for q in posti)]
            interi = [q for q in posti if q in self.per_intero and self.usate.get(q) == "colonna"]
            if not insieme and len({id(m) for q in interi for m in self.colonne[q]}) == 1 and all(q in interi or any(stessa(self.parola(q), s) for s in self.tavola.di_che) for q in posti):   # «i mm di pioggia»: «mm» e' detta per intero, «Giorni di pioggia» no, e la tabella si chiama «Pioggia 2026»
                insieme = self.colonne[interi[0]]
            if insieme:
                for q in posti:
                    self.colonne[q] = insieme
            elif {k for q in posti for m in self.colonne[q] for k in _di_pressione(m)} != {"max", "min"}:
                self.non_ne_parla = " ".join(self.parola(q) for q in posti)
                return False
        for dove, c in self.colonne.items() if self.d.media else ():
            p, z = self.parola(dove), self.d.pezzo_di(dove)
            if not z or not z.chiede or len(c) != 1 or natura(c[0].nome) == "misura" or not p or _A_CENA.fullmatch(p):
                continue
            if (con := re.search(r"\b(?:a|per|al|all'|allo|alla|each|pro|par|por|an?) $", self.d.t[max(0, dove - 6):dove])) and not liscio(c[0].nome).startswith(con[0]) and not _SI_CONTANO.fullmatch(p) and not any(k[2].match(p) for k in _CONCETTI if k[0] in _DI_SOLDI):   # «in media a cliente»
                self.non_ne_parla = p
                return False
            n = next((n for n in parole(c[0].nome) if stessa(n, p)), p)   # «lo scontrino medio», e la colonna dice quanti scontrini
            if n != p and n[:-1] == p[:-1] and n[-1] in "ie" and p[-1] in "oae" and p[-1] + n[-1] not in ("ie",) and not c[0].ore and not any(k[2].match(n) for k in _CONCETTI if k[0] in (*_DI_SOLDI, "km", "ore", "sonno", "energia", "litri", "pioggia", "calorie")):
                self.non_ne_parla = p
                return False
        return True

    @staticmethod
    def _ci_sta(p: str, m, nomi: tuple) -> bool:
        """La «febbre» sta fra 34 e 43, e «Max» e «Min» sono la pressione solo se i numeri sono quelli di una pressione: in una tabella del tempo sono gradi."""
        v = [a for a in m.valori if a is not None]
        if _LA_FEBBRE.match(p) and not any(_LA_FEBBRE.match(n) for n in nomi):
            return bool(v) and (min(v) >= 34 and max(v) <= 43 or min(v) >= 93 and max(v) <= 109)
        if _LA_PRESSIONE.match(p) and not any(_LA_PRESSIONE.match(n) for n in nomi):
            return bool(v) and min(v) >= 30 and max(v) <= 260 and sum(v) / len(v) >= 45
        return True

    @staticmethod
    def _parla_di(c: tuple, nomi: tuple, unita: str, ore: bool, di: str = "") -> bool:
        """di = di che cosa e' la sua unita' («tempo», «euro»): «Luce (€)» non e' la corrente, «Gas (mc)» non sono kWh."""
        if di in _PARLANO_DI and c[0] not in _PARLANO_DI[di] and any(c[0] in x for x in _PARLANO_DI.values()):
            return False
        sue = [n for n in nomi if c[2].match(n)]
        if sue and c[0] == "soldi" and all(n.startswith("total") for n in sue):   # «Totale» sono soldi, «Km totali» no
            return not any(cc[2].match(n) for cc in _CONCETTI if cc[0] not in _DI_SOLDI for n in nomi)
        return bool(sue) or di in _VALUTE and c[0] in ("soldi", "spese") or di == "gradi" and c[0] == "temperatura" or bool(unita and c[2].match(unita) and c[0] not in ("peso", "altezza")) or ore and c[0] in ("sonno", "ore") and not any(cc[2].match(n) for cc in _CONCETTI if cc[0] not in ("sonno", "ore") for n in nomi)

    # -- quello che resta
    def trova_titolo(self) -> None:
        """«la pressione di nonno», e sopra la tabella c'e' scritto «Pressione di nonno». Se il titolo dice due cose («Leo e Ada») non si sa di quale sono le righe."""
        for titolo in self.tavola.titoli:
            if re.search(r"\b(?:e|ed|and|und|et|y)\b|[,/&+;]", liscio(titolo)):
                continue
            sue = [p for p in re.findall(r"[^\W_]+", liscio(titolo)) if len(p) > 2 or p.isdigit()]
            for p, dove, _z in self.parole:
                if dove not in self.usate and not p.isdigit() and any(stessa(p, s) for s in sue):
                    self.usate[dove] = "titolo"

    def resta(self, z: Pezzo) -> list[str]:
        return [p for p, dove in z.parole if dove not in self.usate and not (p in ("o", "oppure") and re.search(r"qsoglia[a-d] $", self.d.t[max(0, dove - 10):dove]) and self.d.t.startswith("qsoglia", dove + len(p) + 1)) and (p not in self.d.innocue or _PARTICIPI.fullmatch(p) and _CON_L_ARTICOLO.search(self.d.t[max(0, dove - 9):dove])) and not p.startswith("qsoglia") and not _MASSIMO.fullmatch(p) and p not in ("€", "°")
                and not (_SOLTANTO.fullmatch(p) and self._solo_quello(dove, z) and (not self.d.soglie or _SOLO_IL_TEMPO.match(self.d.t, dove)))]

    def _solo_quello(self, dove: int, z: Pezzo) -> bool:
        """«Solo matematica», «for Maths only»: accanto c'e' una cosa capita. «Da solo», «dormo solo» sono un'altra condizione."""
        t = self.d.t
        if re.search(r"\b(?:da|per conto|ganz) $", t[max(0, dove - 12):dove]):
            return False
        dopo = re.match(r"[a-z]+((?: (?:a|ad|in|nel|nella|nei|nelle|di|del|della|dei|delle|dell'|da|dal|per|il|la|lo|le|gli|i|l'|quell[aoie]|the|for|on|of|since|from|im|den|dem|der|die|das|fur|en|au|les|le|el|los|las|em|no|na|os|as|o|de|do|da|pour))*) (?=(\S))", t[dove:z.fine])
        prima = [q for _p, q, zz in self.parole if zz is z and q < dove]
        return bool(dopo and (dopo[2] == "·" or self.usate.get(dove + dopo.end()) in ("voce", "colonna", "concetto"))) or bool(prima and self.usate.get(prima[-1]) == "voce") or t[max(0, dove - 2):dove] == "· "


def _gia_nella_tabella(d: Domanda, tavola, giro: str) -> bool:
    """«Il prezzo medio al litro», e la colonna si chiama «Prezzo al litro»; «quanto raccogliamo in media all'anno», e c'e' una riga per anno."""
    return any(giro in liscio(c.nome) for c in tavola.misure) or bool(re.fullmatch(r"(?:all'|per|a|each|every|pro|par|por|al) ?(?:anno|year|jahr|an|ano)|annu[aoe]\w{0,3}|yearly|jahrlich\w{0,2}", giro)) and len(tavola.righe) > 1 and tavola.uno_per("anno")


def _le_unita(d: Domanda, x: _Lettura, v: Voluto) -> bool:
    """False = la media la vuole in un'altra unita' («quante ore», e la colonna e' in minuti): il numero sarebbe giusto e la risposta sbagliata."""
    soglie = [m.end() for m in re.finditer(r"qsoglia[a-d]", d.t)]
    for p, dove, z in x.parole:
        s = _scala(p) if len(p) > 1 or p in "€$£%" else None
        if not s or not z.chiede or s[0] in ("anni", "mesi") or s[0] == "tempo" and s[1] > 60 or any(0 <= dove - q <= 1 for q in soglie):
            continue
        for m in v.colonne if v.media or v.estremi else ():
            sua = _scala_di(m)
            if sua and sua[0] == s[0] and sua[1] != s[1] and not (m.ore and s[1] in (1, 60)) or sua and {sua[0], s[0]} <= {"euro", "dollari", "sterline", "franchi"} and sua[0] != s[0] or sua and {sua[0], s[0]} in ({"lunghezza", "miglia"}, {"peso", "libbre"}):
                return False
            if not sua and s[0] in _MATERIALI and any(c[0] in _PARLANO_DI[s[0]] and c[2].match(n) for c in _CONCETTI for n in parole(m.nome)) and not _puo_essere(s, m, [a for a in m.valori if a is not None]):   # «quante ore», e la colonna «Durata» dice 45, 90, 60
                return False
    return True


def _chi_e(d: Domanda, tavola) -> bool:
    """«Quanto spendo in media?», e la tabella dice chi ha pagato: Pia, Ugo, Leo. Chi e' «io» non lo sa nessuno; nemmeno «lui» e «lei»."""
    if not any(_CHI_FA.match(liscio(nome)) and len(tavola.voci(c)) > 1 for c, (nome, _celle) in enumerate(tavola.parole)):
        return False
    return any(z.chiede and any(_IO[k].search(z.testo) for k in d.lingue) for z in d.pezzi)


_NOTTE = re.compile(r"nott[ei]|night|nacht|nuit|noche|noite")
_CHI_FA = re.compile(r"(?:chi|person[ae]|pagat[oa] da|nom[ei]\b|cognome|membr|familiar|component|giocator|atlet|operai|dipendent|autist|operator|venditor|collegh?|coinquilin|who|person|name\b|paid by|member|player|employee|driver|wer\b|bezahlt von|mitglied|spieler|mitarbeiter|qui\b|personne|nom\b|paye par|joueur|quien|nombre|pagado por|jugador|empleado|quem|pessoa|pago por|jogador)")
_IO = {k: re.compile(rf"\b(?:{r})\b") for k, r in (
    ("it", r"io|tu|lui|lei|ho|faccio|spendo|pago|dormo|corro|lavoro|prendo|peso|cammino|bevo|leggo|guadagno|incasso|studio|gioco|vendo|compro|uso|consumo|metto|mangio|nuoto|pedalo|impiego|mio|mia|miei|mie|suo|sua|suoi|sue|hai|fai"), ("en", r"i|my|he|she|his|her|you|your"),
    ("de", r"ich|mein\w{0,2}|er|sein\w{0,2}|ihr\w{0,2}|du|dein\w{0,2}"), ("fr", r"je|j|mon|ma|mes|il|elle|son|sa|ses|tu|ton|ta|tes"), ("es", r"yo|mi|mis|he|gasto|pago|duermo|corro|trabajo|gano|peso|el gasta|ella|su|sus|tu|tus"), ("pt", r"eu|meu|meus|minhas?|ele|ela|seu|sua|gasto|pago|durmo|corro|trabalho|ganho|peso"))}


def leggi(d: Domanda, tavola) -> Voluto | None:
    """La domanda su quella tabella. None = non e' capita tutta (d.perche dice che cosa), o la tabella non parla di quello."""
    d.perche = "non si capisce"
    if not d.capita or not tavola.misure or not (d.media or d.estremi or d.soglie) or any(z and z.chiede for m in d.altri_giri if (z := d.pezzo_di(m.start())) and not _gia_nella_tabella(d, tavola, m[0])):
        return None
    v, x = Voluto(), _Lettura(d, tavola)
    v.media, v.estremi, v.di_ogni_giorno = d.media, d.estremi, d.di_ogni_giorno
    v.al_giorno, v.al_mese = (any(z and z.chiede for m in trovate if (z := d.pezzo_di(m.start()))) for trovate in (d.al_giorno, d.al_mese))
    if any(_NOTTE.search(m[0]) and (z := d.pezzo_di(m.start())) and z.chiede for m in d.al_giorno) and not any(_NOTTE.search(n) or re.match(r"sonn|dorm|sleep|slept|schlaf|sommeil|sueno|sono", n) for n in (*tavola.di_che, *(p for nome in tavola.nomi for p in parole(nome)))):
        d.perche = "a notte"
        return None
    periodi = _periodi_di_colonna(d, x)
    if _conta_le_righe(d, tavola) or _contano_loro(d, x):
        d.perche = "quante, non quanto"
        return None
    if _chi_e(d, tavola):
        d.perche = "chi?"
        return None
    x.trova_colonne()
    if not x.trova_voci():
        d.perche = "una voce si puo' intendere in due modi"
        return None
    if not _i_gruppi(d, x, v):
        d.perche = "che gruppi"
        return None
    x.trova_concetti()
    if v.estremi and not d.aggettivi and all(dove in x.colonne for dove in d.dove_estremi):   # «quante volte la massima…»: quella e' una colonna, non la richiesta del valore piu' alto
        v.estremi = False
    if x.non_ne_parla or not x.accorda():
        d.perche = x.non_ne_parla
        return None
    if che := _non_si_legge(d, x) or _prezzo_per_quantita(d, x) or _contromano(d, x):
        d.perche = che
        return None
    _una_per_riga(d, x)
    if not _il_tempo(d, x):
        return None
    x.trova_titolo()
    if che := _solo_dal_titolo(d, x):
        d.perche = che
        return None
    for m in re.finditer(r"qsoglia[a-d] ?([^\W\d_]+)(?!['\w])", d.t):   # l'unita' della soglia: che vada bene per la colonna lo guarda _di_quale_colonna()
        if _scala(m[1]) and m.start(1) not in x.usate:
            x.usate[m.start(1)] = "unita"
    contorno, chieste = [], {id(m) for dove, c in x.colonne.items() if (z := d.pezzo_di(dove)) and z.chiede for m in c}
    for z in d.pezzi:
        if not z.chiede and chieste and _CHIEDE_ALTRO.search(z.testo) and any(z.inizio <= dove < z.fine and not chieste.issuperset(id(m) for m in c) for dove, c in x.colonne.items()):   # «Guarda i giorni di pioggia. Quanti mm cadono in media?»
            d.perche = "due colonne"
            return None
        if not (resta := x.resta(z)):
            continue
        if z.chiede or not d.di_contorno(z, [(p, dove) for p, dove in z.parole if p in resta and dove not in x.usate]) or any(z.inizio <= dove[0] < z.fine for _c, _v, _r, dove, _e in x.voci):
            d.perche = " ".join(resta)
            return None
        contorno.append(z)
    if not _le_righe(d, x, v, tavola, periodi, contorno) or not _le_colonne(d, x, v, tavola, contorno) or not _le_unita(d, x, v) or not _le_soglie(d, x, v, tavola) or v.ultime and not _le_ultime(d, v, tavola):
        return None
    if v.filtro and v.nominate and len(v.colonne) > 1:
        v.colonne = [m for m in v.colonne if m is not v.filtro.colonne[0]]
    if _SPENDE.search(d.testo) and any(natura(m.nome) != "misura" and _CONCETTI[0][2].match((parole(m.nome) or ("",))[-1]) for m in v.colonne):   # l'estratto conto: anche lo stipendio, col segno piu'
        tutti = [a for m in v.colonne for _t, r in v.giri for i in r if (a := m.valori[i]) is not None]
        if any(a < 0 for a in tutti) or any(_IN_ENTRATA.search(liscio(c[i])) for _n, c in tavola.parole for _t, r in v.giri for i in r[:4000]) and not _IN_ENTRATA.search(d.testo):
            d.perche = "entrate e uscite insieme"
            return None
    if v.media and v.nominate and len(d.dove_media) == 1 and not re.match(r"[a-z]+ (?:di|del|dei|dell'|della|dello|delle|degli|of|der|des|de|do|dos|das) ", d.testo[d.dove_media[0]:d.dove_media[0] + 40]) and v.colonne and all(_LA_MEDIA.search(liscio(m.nome)) for m in v.colonne):
        v.sicuro, v.media = False, not (v.estremi or v.soglie)
    d.perche = ""
    return v


_QUANTI = re.compile(r"\b(?:quant[ei]|how many|how often|wie viele|wie oft|combien (?:de|d'|en)|cuant[oa]s|quant[oa]s|numero di|number of|anzahl(?: der)?|nombre de|numero de)(?: (?:altr[ei]|singol[ei]|vere?|i|le|gli|di|the|mi[ei]|my))? ([^\W\d_]+|€)")
_SI_CONTANO = re.compile(r"pass[oi]|km|chilometr\w*|kilomet\w*|metri|miglia|miles?|euro|€|dollar\w*|soldi|or[e]|minut[oi]|second[oi]|litr[oi]|bicchier[ei]|calori\w*|kcal|battit[oi]|pagin[ae]|client[ei]|copert[oi]|grad[oi]|chil[oi]|kg|gramm[oi]|kwh|mc|punt[oi]|pezz[oi]|gol|reti|vasche|ripetizion[ei]|flession[ei]|sigarett[ae]|caffe|uova|visitator[ei]"
                         r"|steps?|hours?|minutes?|lit(?:er|re)s?|calories|beats?|pages?|customers?|degrees?|points?|euros|pounds?|goals?|schritte?n?|stunden?|minuten?|kalorien|seiten?|kunden?|punkte?n?|tore|pas|heures?|kilometres|battements|clients?|degres?|buts|horas?|minutos?|pasos?|paginas?|clientes?|puntos?|calorias?|litros?|passos?|pontos?|latidos?|batimentos")


def _conta_le_righe(d: Domanda, tavola) -> bool:
    """«Quante spese faccio in media al mese?» e «quante volte al giorno la misuro in media?» contano le righe: la media dei numeri e' un'altra cosa. «Quanti passi faccio in media» no."""
    for m in _QUANTI.finditer(d.t):
        z = d.pezzo_di(m.start())
        if not z or not z.chiede or any(z.inizio <= q < z.fine for q in (x.start() for x in re.finditer(r"qsoglia", d.t))) or _SI_CONTANO.fullmatch(m[1]):
            continue
        sue = [c for c in tavola.misure if any(stessa(m[1], n) for n in parole(c.nome))]
        if not sue or any(natura(c.nome) == "misura" or _CONCETTI[0][2].match(liscio(c.nome)) or _CONCETTI[1][2].match(liscio(c.nome)) for c in sue):
            return True
    return False


def _periodi_di_colonna(d: Domanda, x: _Lettura) -> list[Quando]:
    """«la media del 2026», e i conti del 2026 stanno in una colonna che si chiama «2026»; o i mesi uno accanto all'altro."""
    anni = {m.nome.strip(): m for m in x.tavola.misure if _ANNO_O_MESE.fullmatch(m.nome.strip())}
    mesi = {k: m for m in x.tavola.misure if (k := _mese_della_colonna(m.nome))}
    if len(anni) < 2 and len(mesi) < 2:
        return d.periodi
    restano = []
    for q in d.periodi:
        dette = []
        for k in q.dati if q.come == "in" else ():
            a, m, g = _legge(k)
            dette.append(None if g else anni.get(str(a)) if m is None else mesi.get((m, a)) or mesi.get((m, None)))
        if dette and all(dette):
            x.colonne[q.inizio] = list(dict.fromkeys(dette))
        else:
            restano.append(q)
    return restano


def _i_gruppi(d: Domanda, x: _Lettura, v: Voluto) -> bool:
    """«per ogni materia», «in quale materia». False = non si capisce che gruppi vuole."""
    for p, dove, z in x.parole:   # «in media a bolletta», «per ogni partita»
        if z.chiede and dove not in x.usate and _E_UN_FATTO.match(p) and (m := _A_OGNUNO.search(d.t[max(0, dove - 24):dove])):
            if any(any(stessa(p, n) for n in parole(nome)) and len(x.tavola.voci(c)) < sum(bool(a) for a in celle) for c, (nome, celle) in enumerate(x.tavola.parole)):
                continue
            if _una_riga_e(x, p):
                x.usate.update({qui: "gruppo" for _p, qui, _z in x.parole if dove - 24 + m.start() <= qui <= dove or qui == dove})
    chiesti = [(dove, p, da) for dove, p, da in (*d.per_ogni, *(d.in_quale if d.media else ())) if (z := d.pezzo_di(dove)) and z.chiede and dove not in x.usate]
    for dove, p, da in chiesti:
        for c, (nome, celle) in enumerate(x.tavola.parole):
            if any(stessa(p, n) for n in parole(nome)):
                x.usate.update({qui: "gruppo" for _p, qui, _z in x.parole if da <= qui <= dove})
                gruppi = x.tavola.voci(c)
                if len(gruppi) == sum(bool(a) for a in celle):   # una riga per ogni alunno: la media e' quella delle sue colonne
                    v.per_riga = True
                elif len(gruppi) > 40 or v.gruppi:
                    return False
                else:
                    v.gruppi = [(f"Solo «{x.tavola.scritta(c, voce)[:40]}»", r) for voce, r in gruppi.items()]
                break
    if any(re.search(r"(?:ogni|ognun|ciascun|each|every|jede|chaque|cada)", d.t[max(0, dove - 14):dove]) and dove not in x.usate and p not in d.innocue and not any(r.fullmatch(p) for r in _CHE_TEMPO.values()) for dove, p, _da in d.per_ogni):
        return False
    return True


_E_UN_FATTO = re.compile(r"spes[aei]|riforniment|pien[oi]$|gir[oi]$|sedut|gita$|gite$|pedalat|camminat|passeggiat|voc[ei]|moviment|acquist|scontrin|fattur|lavor[oi]|intervent|cors[aei]|partit|gar[ae]|allenament|vendit|ordin[ei]|bollett|pagament|viagg|uscit|entrat|incass|operazion|transazion|misur|lettur|prov[ae]|compit|verific|interrogazion|esam|consegn|riparazion|appuntament|visit[ae]\b|turn[oi]|prestazion|poppat|riunion|prenotazion|candidatur|iniezion|attacc[oh]|episodi|sopralluog|trattament|commess[ae]\b|preventiv|lezion|spedizion|telefonat|chiamat|donazion|prestit|noleggi|seminagion"
                         r"|meetings?\b|bookings?\b|buchung|sitzung|reunion|reserva|reuniao|expense|payment|purchase|order|refuel|lesson|class(?:es)?\b|call|shipment|deliver|aulas?\b|clases?\b|lecon|envio|entrega|livraison|lieferung|sales?\b|runs?\b|workout|trips?\b|bills?\b|invoice|jobs?\b|games?\b|match|ausgabe|rechnung|zahlung|lauf|laufe|einkauf|depense|facture|achat|paiement|course|gasto|factura|compra|pago|viaje|despesa|conta|pagamento|corrida")
_FATTI_DI = ((("soldi", "spese"), re.compile(r"spes[ae]|acquist|pagament|moviment|operazion|uscit|expens|purchas|payment|ausgab|einkauf|zahlung|depens|achat|paiement|gasto|compra|pago|despesa")), (("litri",), re.compile(r"riforniment|pien[oi]$|refuel|fill|tankf|pleins?$|repostaj|abastec")),
             (("km", "velocita", "battiti", "passi"), re.compile(r"uscit|cors[ae]$|allenament|gir[oi]$|sedut|gita$|gite$|runs?$|workout|sessions?$|lauf$|laufe|sortie|seance|salida|entrenamiento|treino|corrida|pedalat|camminat|passeggiat")))
_A_OGNUNO = re.compile(r"(?:\b(?:a|ad|per|pro|par|por|ogni|each|every|jede[rnms]?|chaque|cada|ciascun[oa]?)|\b(?:in|on|im|en|de|em) ·+ (?:un|una|uno|an?|eine?|une|uma?|one)) $")
_UNO_QUALUNQUE = re.compile(r"\b(?:un|una|uno|an?|one|eine[mnr]?|ein|une|um|uma|a|ad|al|all'|alla|allo|per|pro|par|por) $")
_QUANTI_DI_LORO = re.compile(r"\b(?:quant[ei]|quali|how many|which|wie viele\w?|welche\w?|combien d[e']|quel(?:le)?s|cuant[ao]s|cuales|que|quant[ao]s|quais)(?: (?:altr[ei]|dei|delle|degli|miei|mie|i|le|of the|of my|mis|meus|minhas|mes))? $")


def _contano_loro(d: Domanda, x: _Lettura) -> str:
    """«Quanti clienti hanno speso piu' di 200 euro?», e lo stesso cliente ha due righe: contare le righe e' un'altra cosa. «Quante spese sopra 50» sono le righe; «quanti ordini», e l'ordine 101 c'e' due volte, no."""
    for p, dove, z in x.parole if d.soglie else ():
        if z.chiede and _QUANTI_DI_LORO.search(d.t[max(0, dove - 30):dove]) and not any(r.fullmatch(p) for r in _CHE_TEMPO.values()):
            for j, nome in enumerate(x.tavola.nomi):
                if any(stessa(p, n) for n in parole(nome)) and not any(m.nome == nome for m in x.tavola.misure):
                    scritte = [liscio(r[j]) for r in x.tavola.righe if r[j]]
                    if len(set(scritte)) < len(scritte) and (not _E_UN_FATTO.match(p) or any(any(c.isdigit() for c in s) for s in scritte)):
                        return p
    return ""


def _una_riga_e(x: _Lettura, p: str) -> bool:
    """Una riga di quella tabella e' proprio una «bolletta», una «partita», un «pieno»? Lo dice la colonna, il titolo o quello che c'e' segnato. Con una colonna «Partite: 12» no: li' «a partita» e' una divisione."""
    for j, nome in enumerate(x.tavola.nomi):
        if any(stessa(p, n) for n in parole(nome)):
            scritte = [liscio(r[j]) for r in x.tavola.righe if r[j]]
            return not any(m.nome == nome and _CONCETTI[0][2].match(liscio(m.nome)) is None for m in x.tavola.misure) and (len(set(scritte)) == len(scritte) or not any(c.isdigit() for s in scritte for c in s))
    if any(stessa(p, s) for s in x.tavola.di_che) or p.startswith("bollett") and any(re.match(r"luce|gas\b|acqua|telefon|internet|energia|corrente|riscaldament|utenz", s) for s in x.tavola.di_che):   # il foglio «Luce»: le bollette sono quelle
        return True
    return any(r.match(p) and any(x._parla_di(c, parole(m.nome), liscio(m.unita).strip(), m.ore) for c in _CONCETTI if c[0] in di for m in x.tavola.misure) for di, r in _FATTI_DI)


def _solo_dal_titolo(d: Domanda, x: _Lettura) -> str:
    """«Quante uova fa in media una gallina?», e il titolo dice «Uova delle galline»: quante sono non lo dice nessuno."""
    for p, dove, z in x.parole:
        if z.chiede and x.usate.get(dove) == "titolo" and not _E_UN_FATTO.match(p) and _UNO_QUALUNQUE.search(d.t[max(0, dove - 12):dove]) and re.search(r"^(?:un|una|uno|an?|one|eine|ein|une|um|uma)$|^(?:a|ad|per|pro|par|por)$", d.t[max(0, dove - 12):dove].split()[-1]) and p not in ("casa", "scuola", "ufficio", "home", "work"):
            return p
    return ""


_QUANTO_INCASSA = re.compile(r"(?:spen[ds]|spes|incass|ricav|fattur|guadagn|entrat|vendit|umsatz|einnahm|ausgab|ausgeg|depens|gast|ingres|receit|revenue|earn|income|spent|recett|gagn)\w*")
_UNITARIO = re.compile(r"prezz[oi]|prices?|preis\w*|prix|precios?|precos?|unitari[oa]|unit|costo")
_QUANTITA = re.compile(r"quantit\w*|qta|qty|pezzi|unita|units?|menge|anzahl|stuck\w*|cantidad|unidades|quantidade|copie|confezioni|venduti|vendute")


def _contromano(d: Domanda, x: _Lettura) -> str:
    """«Quanto guadagno in media?», e sono le spese di casa; «quanto spendo», e sono gli incassi del bar: la colonna si chiama «Importo» lo stesso."""
    for p, dove, z in x.parole:
        verso = {c[0] for c in _CONCETTI if c[1].match(p)}
        if not z.chiede or dove in x.per_intero or x.usate.get(dove) == "voce" or not verso & {"spese", "incassi"} or {"spese", "incassi"} <= verso or "soldi" in verso:
            continue
        suo = "spese" if "spese" in verso else "incassi"
        altro = "incassi" if suo == "spese" else "spese"
        scritte = {*x.tavola.di_che, *(n for nome in x.tavola.nomi for n in parole(nome))}
        voci = {n for c in range(len(x.tavola.parole)) for v in list(x.tavola.voci(c))[:400] for n in parole(v)}
        if any(_VERSO[altro].fullmatch(n) for n in scritte) and not any(_VERSO[suo].fullmatch(n) for n in scritte):
            return p
        if suo == "incassi" and not x.voci and any(_VERSO[altro].fullmatch(n) for n in voci) and not any(id(m) in x.di_nome(dove) for m in x.tavola.misure):
            return p
    return ""


def _prezzo_per_quantita(d: Domanda, x: _Lettura) -> str:
    """«Incasso medio», e nella tabella ci sono il prezzo e quanti pezzi: il conto e' una moltiplicazione, riga per riga."""
    nomi = [set(parole(m.nome)) for m in x.tavola.misure]
    if not any(any(_UNITARIO.fullmatch(p) for p in n) for n in nomi) or not any(any(_QUANTITA.fullmatch(p) for p in n) for n in nomi) or any(any(_QUANTO_INCASSA.fullmatch(p) or p.startswith(("total", "import", "amount", "betrag", "montant")) for p in n) for n in nomi):
        return ""
    return next((p for p, dove, z in x.parole if z.chiede and _QUANTO_INCASSA.fullmatch(p) and not (x.usate.get(dove) == "concetto" and any(q in x.per_intero for q in x.colonne if x.tratto(q) == x.tratto(dove)))), "")


def _non_si_legge(d: Domanda, x: _Lettura) -> str:
    """La colonna che vuole c'e', ma dentro i numeri non si leggono: «Durata: circa un'ora, 1h 20», «Voto: buono»."""
    for p, dove, z in x.parole:
        if z.chiede and dove not in x.usate:
            altra = any(x.tratto(q) == x.tratto(dove) for q in x.colonne)   # «il ritardo medio del treno»: la colonna «Treno: 7:32» dice quale, e quella che vuole e' il ritardo
            for nome, _celle in x.tavola.parole:
                if (natura(nome) == "misura" or nome in x.tavola.ambigue and (natura(nome) or not altra)) and any(stessa(p, n) for n in parole(nome)) and not _DI_PERSONE.match(liscio(nome)) and not any(r.fullmatch(p) for r in _CHE_TEMPO.values()) and not _E_UN_FATTO.match(p):
                    return p
    return ""


def _una_per_riga(d: Domanda, x: _Lettura) -> None:
    """Le parole che dicono di che cosa e' fatta una riga: «gli alunni», «il lavoro piu' caro», «del reparto vendite». «La materia migliore», con tanti voti per materia, non e' quella col voto piu' alto."""
    dette, aggettivi = {c for c, _v, _r, _d, _e in x.voci}, {dove for dove, _a in d.aggettivi}
    for p, dove, z in x.parole:
        if dove not in x.usate and z.chiede:
            if _FATTI_DI[2][1].match(p) and not x.colonne and not any(x._parla_di(c, parole(m.nome), liscio(m.unita).strip(), m.ore) for c in _CONCETTI if c[0] in ("km", "ore") for m in x.tavola.misure) and not any(stessa(p, s) for s in x.tavola.di_che) and not any(_CONCETTI[0][2].match(n) for m in x.tavola.misure for n in parole(m.nome)):   # «la corsa media», e ci sono solo i battiti
                continue
            if (sua := _famiglie((p,))) and (not _d_accordo(sua, x.di_tutta) or p == "corsa" and d.t[max(0, dove - 3):dove] == "di ") and not any(stessa(p, s) for s in x.tavola.di_che):
                continue
            if _E_UN_FATTO.match(p) and _una_riga_e(x, p) and not _A_OGNUNO.search(d.t[max(0, dove - 24):dove]):   # «i pieni di ottobre», «quanti acquisti sotto i 50 euro»
                x.usate[dove] = "righe"
                continue
            for c, (nome, celle) in enumerate(x.tavola.parole):
                if not any(stessa(p, n) for n in parole(nome)) or any(r.fullmatch(p) for r in _CHE_TEMPO.values()):
                    continue
                estremo = bool(d.aggettivi) and not d.media_estrema
                if (len(x.tavola.voci(c)) == sum(bool(a) for a in celle) or c in dette or _E_UN_FATTO.match(p) and estremo or d.soglie
                        or estremo and not d.con_piu and any(q not in aggettivi and z.inizio <= q < z.fine for q in x.colonne)):
                    x.usate[dove] = "righe"
            if re.match(r"(?:classe|squadra|gruppo|famiglia|team|class|klasse|mannschaft|equipe|equipo|clase|turma|iscritt[ie]|alunn[ie]|student[ie]|persone|soci|partecipanti|giocator[ie]|members?|students?|people|players?|personen|schuler|eleves?|personnes|alumnos|personas|alunos|pessoas)$", p) and any(
                    _DI_PERSONE.match(liscio(nome)) and len(x.tavola.voci(c)) == sum(bool(a) for a in celle) for c, (nome, celle) in enumerate(x.tavola.parole)):
                x.usate[dove] = "righe"


def _il_tempo(d: Domanda, x: _Lettura) -> bool:
    """«quanti giorni», «il giorno piu' freddo», «in che mese»: va bene se nella tabella c'e' una riga per ogni giorno, o per ogni mese."""
    for p, dove, z in x.parole:
        if dove in x.usate or not z.chiede:
            continue
        unita = next((k for k, r in _CHE_TEMPO.items() if r.fullmatch(p)), "")
        if not unita:
            continue
        prima, dopo = d.t[max(0, dove - 26):dove], d.t[dove + len(p):dove + len(p) + 22]
        contati = bool(re.search(r"\b(?:quant[ei]|many|vielen?|combien d[e']|combien de|cuant[ao]s|quant[ao]s)(?: [a-z]{1,8})? $", prima))
        subito = max((q for q, _a in d.aggettivi if q < dove and set(d.t[q:dove - 1]) == {"·"}), default=-1) >= 0   # «my shortest night»
        quale = (subito or bool(re.search(r"\b(?:qual[ei]?|che|which|what|welche[mnrs]?|quel(?:le)?s?|que|cual) $", prima)) or bool(re.search(r"\b(?:il|la|l'|the|der|den|die|das|le|el|o|a) $", prima)) and bool(re.match(r" (?:·|in cui|che|qsoglia|col |con |with |mit |avec |com |where|when|wo |ou |en que|em que|di |del |della )", dopo))) and (d.estremi or bool(d.soglie))
        if contati and d.soglie:
            x.usate[dove] = "contati " + unita
        elif quale and not d.media_estrema and x.tavola.uno_per(unita):
            x.usate[dove] = "quale"
        elif re.match(r" (?:in cui|che|quando|con|where|when|wo|ou|en que|em que|sopra|sotto|oltre|qsoglia)", dopo) and d.soglie and re.search(r"\b(?:i|nei|giorni|the|on|le|les|los|os) $", prima) and x.tavola.uno_per(unita):
            x.usate[dove] = "quale"
    return True


def _le_righe(d: Domanda, x: _Lettura, v: Voluto, tavola, periodi: list[Quando], contorno: list[Pezzo]) -> bool:
    tutte = list(range(len(tavola.righe)))
    veri = []
    for q in periodi:
        z = d.pezzo_di(q.inizio)
        if z in contorno and _IMPEGNO.search(z.testo):   # «Il 28 dicembre vado dal medico»
            continue
        if q.come == "fino" and q.dati == (_segnata(d.oggi),) and not any(tavola.quando):   # «ad oggi», e la tabella non ha date: tutte
            continue
        if q.come == "righe":
            if v.ultime or z in contorno:
                d.perche = "quali righe"
                return False
            v.ultime = q.dati
            continue
        veri.append((q, z in contorno))
    righe, nomi = set(tutte), []
    if veri or d.mese_per_mese or v.al_mese or v.al_giorno:
        v.calendario = tavola.calendario(d.oggi)
    if veri:
        cal = v.calendario
        if not cal or not cal.prima or not cal.sicuro and any(q.come not in ("in", "pezzo") for q, _c in veri):
            d.perche = "le date non si leggono"
            return False
        con_un_numero = {i for i in tutte if any(m.valori[i] is not None for m in tavola.misure)}
        if any(cal.righe[i] is None for i in con_un_numero):
            d.perche = "righe senza data"
            return False
        insiemi, fuori = [], []
        for q, di_contorno in {(q.come, q.dati): (q, c) for q, c in veri}.values():
            if q.come == "escluso":
                for k in q.dati:
                    anno, solo = cal._anno_di(cal.legge(k))
                    lim = cal._limiti(cal.legge(k), anno) if anno else None
                    r = cal.fra(*lim) if lim else []
                    if r is None or not solo:
                        d.perche = "il periodo da togliere"
                        return False
                    fuori.append((set(r), cal._nome(cal.legge(k), anno)))
                continue
            scelte = cal.scegli(q)
            if scelte is None or di_contorno and set(scelte[0]) < con_un_numero:
                d.perche = "il periodo"
                return False
            if q.come == "pezzo" and not q.dati[3]:
                v.scelta = True
            insiemi.append((set(scelte[0]), scelte[1], scelte[2], q))
        if len(insiemi) > 1:
            if all(a[0].isdisjoint(b[0]) for i, a in enumerate(insiemi) for b in insiemi[i + 1:]) and all(a[0] for a in insiemi) and not fuori:   # «la media di novembre, e quella di dicembre»
                v.gruppi = [(a[1][:1].upper() + a[1][1:], sorted(a[0])) for a in insiemi]
                v.sicuro, v.solo_i_gruppi = False, True
            elif not (insieme := set.intersection(*(a[0] for a in insiemi))) or not any(insieme == a[0] for a in insiemi):
                d.perche = "due periodi"
                return False
            else:
                insiemi = [next(a for a in insiemi if a[0] == insieme)][:1] if all(a[2] for a in insiemi) else [(insieme, ", ".join(a[1] for a in insiemi), False, insiemi[0][3])]
        for r, nome, sicuro, q in insiemi if not v.gruppi else ():
            righe, v.sicuro = righe & r, v.sicuro and sicuro
            nomi.append(nome)
            if not r:
                v.niente = nome
                return True
            v.date = _confini(cal, q, r)
        for r, nome in fuori:
            righe -= r
        if fuori:
            nomi.append("escluso " + ", ".join(n for _r, n in fuori))
        v.periodo = ", ".join(nomi)
    # le voci: una per colonna si incrociano, due nella stessa colonna vanno una per una
    per_colonna: dict[int, dict[str, tuple[list[int], bool]]] = {}
    for c, voce, r, _dove, esclusa in x.voci:
        per_colonna.setdefault(c, {})[voce] = (r, esclusa)
    piu_voci = [(c, dette) for c, dette in per_colonna.items() if len(dette) > 1]
    if len(piu_voci) > 1:
        d.perche = "tante voci"
        return False
    nomi_voci = []
    for c, dette in per_colonna.items():
        scritte = {voce: tavola.scritta(c, voce) for voce in dette}
        if len({e for _r, e in dette.values()}) > 1:
            d.perche = "voci dentro e fuori"
            return False
        if next(iter(dette.values()))[1]:
            righe -= {i for r, _e in dette.values() for i in r}
            nomi_voci.append("Tutto tranne " + ", ".join(f"«{s}»" for s in scritte.values()))
        elif len(dette) == 1:
            righe &= set(next(iter(dette.values()))[0])
            nomi_voci.append(f"«{next(iter(scritte.values()))}»")
            v.voce = next(iter(scritte.values()))
        else:
            if v.gruppi:
                d.perche = "tante voci"
                return False
            v.gruppi = [(f"Solo «{scritte[voce]}»", r) for voce, (r, _e) in dette.items()]
            v.sicuro, v.solo_i_gruppi = False, len(dette) < len(tavola.voci(c))   # «di mattina e di sera», e non c'e' altro: ognuna, e tutte insieme
    titolo = " - ".join(a for a in ((nomi_voci and nomi_voci[0].startswith("Tutto") and nomi_voci[0]) or nomi_voci and "Solo " + ", ".join(nomi_voci) or "", v.periodo) if a)
    if not righe:
        d.perche = "nessuna riga"
        return False
    fine = f" - {v.periodo}" if v.periodo else ""
    if v.gruppi:
        v.gruppi = [(n + (fine if fine and n.startswith("Solo") else ""), [i for i in r if i in righe]) for n, r in v.gruppi]
        v.gruppi = [(n, r) for n, r in v.gruppi if r]
    if d.mese_per_mese or v.scelta:
        cal = v.calendario
        if not cal or not cal.prima or v.gruppi:
            d.perche = "mese per mese"
            return False
        mesi = sorted({(r[0].year, r[0].month) for r in cal.righe if r})
        if len(mesi) > 24:
            return False
        v.gruppi = [(f"{MESI[m - 1].capitalize()}{f' {a}' if cal.anni_scritti else ''}", [i for i, r in enumerate(cal.righe) if r and (r[0].year, r[0].month) == (a, m) and (v.scelta or i in righe)]) for a, m in mesi]
        v.gruppi = [(n, r) for n, r in v.gruppi if r]
        v.sicuro = False
    v.giri = [(titolo[:1].upper() + titolo[1:] if titolo else "Tutte le righe", sorted(righe))]
    if v.scelta:
        v.giri.append(("Tutte le righe", tutte))
    if v.gruppi or v.per_riga or d.media_estrema or d.un_parere or d.da_scrivere:   # il numero va nel messaggio, non per forza nella risposta
        v.sicuro = False
    v.media_estrema, v.righe_sicure = d.media_estrema, v.sicuro
    return True


def _le_ultime(d: Domanda, v: Voluto, tavola) -> bool:
    """«Gli ultimi tre voti di matematica»: tre di matematica, non quelli di matematica fra gli ultimi tre."""
    n, ultime, righe_vere = v.ultime
    d.perche = "quali sono le ultime righe"
    cal = v.calendario = v.calendario or tavola.calendario(d.oggi)
    colonne = v.colonne if v.media or v.estremi or not v.soglie else [m for s in v.soglie for m in s.colonne]
    sue = [i for i in v.giri[0][1] if any(m.valori[i] is not None for m in colonne)]
    if v.gruppi or len(v.giri) > 1 or v.niente or v.filtro or not 1 <= n <= len(sue) or any(m.valori[i] is None for m in colonne for i in sue):
        return False
    ordine = [r[0] for i in sue if (r := cal.righe[i])] if cal and cal.prima else []
    su = len(ordine) == len(sue) and cal.sicuro and all(a <= b for a, b in zip(ordine, ordine[1:]))
    giu = len(ordine) == len(sue) and cal.sicuro and all(a >= b for a, b in zip(ordine, ordine[1:]))
    if su == giu and not (righe_vere and not ordine) or righe_vere and giu:   # dalla piu' nuova alla piu' vecchia, «le ultime righe» sono le piu' vecchie?
        return False
    in_fondo = ultime != giu
    if ordine and n < len(sue) and ordine[-n if in_fondo else n - 1] == ordine[-n - 1 if in_fondo else n]:   # due voti lo stesso giorno, e il taglio cade in mezzo
        return False
    scelte = sue[-n:] if in_fondo else sue[:n]
    v.giri = [((f"{v.giri[0][0]}, " if v.giri[0][0] != "Tutte le righe" else "") + ("le ultime " if ultime else "le prime ") + str(n), scelte)]
    v.giri = [(v.giri[0][0][:1].upper() + v.giri[0][0][1:], scelte)]
    v.date = None
    return True


def _confini(cal: Calendario, q: Quando, righe: set[int]) -> tuple[datetime.date, datetime.date] | None:
    """Da quando a quando: per «in media al giorno», dove i giorni senza niente contano."""
    if q.come == "in" and len(q.dati) == 1:
        k = cal.legge(q.dati[0])
        anno, _s = cal._anno_di(k)
        lim = cal._limiti(k, anno) if anno else None
        return (lim[0], min(lim[1], max(cal.oggi, cal.ultima))) if lim else None
    r = [cal.righe[i] for i in righe if cal.righe[i]]
    return (min(a[0] for a in r), max(a[1] for a in r)) if r else None


def _le_colonne(d: Domanda, x: _Lettura, v: Voluto, tavola, contorno: list[Pezzo]) -> bool:
    """Di quali colonne vuole la media: quelle che nomina, non quelle di «quante volte la massima e' sopra 140»."""
    dentro = [(a, b) for a, b, _s in _campi(d)]
    di_contorno = lambda dove: d.pezzo_di(dove) in contorno  # noqa: E731
    sue = {dove: c for dove, c in x.colonne.items() if not di_contorno(dove) and not any(a <= dove < b for a, b in dentro)}
    altre = {dove: c for dove, c in x.colonne.items() if not di_contorno(dove) and dove not in sue}
    for quali in (sue, altre, {dove: c for dove, c in x.colonne.items() if di_contorno(dove)}):
        if quali:
            dette = {id(m) for c in quali.values() for m in c}
            v.colonne, v.nominate = [m for m in tavola.misure if id(m) in dette], True
            della_media, degli_estremi = {x.tratto(q) for q in d.dove_media}, {x.tratto(q) for q, _a in d.aggettivi}
            con_la_media = {id(m) for dove, c in quali.items() if x.tratto(dove) in della_media for m in c}
            solo_estremi = {id(m) for dove, c in quali.items() if x.tratto(dove) in degli_estremi - della_media for m in c} - con_la_media
            if v.media and con_la_media and solo_estremi:
                v.di_estremi, v.colonne = [m for m in v.colonne if id(m) in solo_estremi], [m for m in v.colonne if id(m) not in solo_estremi]
            break
    else:
        v.colonne = list(tavola.misure)
    larghe = [c for c in x.colonne.values() if len(c) > 1]
    insieme = lambda c: {parola for m in c for parola in _di_pressione(m)} == {"max", "min"} and len(c) == 2  # noqa: E731
    if v.nominate and any(not insieme(c) for c in larghe) and len(v.colonne) > 1:   # «i soldi», e ci sono due colonne di soldi
        v.sicuro = False
    if not v.nominate and len(tavola.misure) > 1 and not insieme(tavola.misure):
        v.sicuro = False
        if len(v.colonne) > 6 and not v.voce and not v.per_riga and (d.media or d.estremi):
            d.perche = "troppe colonne"
            return False
    if len(v.colonne) > 1 and any(dove in x.a_occhio for dove in x.colonne):
        v.sicuro = False
    return True


def _di_pressione(m) -> set[str]:
    return {k[0] for n in parole(m.nome) for k in forme(n) if k[0] in ("max", "min")}


def _campi(d: Domanda) -> list[tuple[int, int, int]]:
    """[(da, a, dove sta la soglia)]: il pezzo di domanda che parla di quella soglia, da «quante volte» fino alla richiesta dopo."""
    fuori, prima = [], 0
    for m in re.finditer(r"qsoglia([a-d])", d.t):
        z = d.pezzo_di(m.start())
        inizio, fine = (z.inizio, z.fine) if z else (0, len(d.t))
        quante = [q for q in d.quante if inizio <= q < m.start()]
        chiesto = [q for q in d.dove_media if inizio <= q < m.start()]
        a = quante[-1] if quante and (not chiesto or quante[-1] > chiesto[-1]) else max([inizio, *chiesto])
        dopo = [q for q in (*d.dove_media, *(q for q, _a in d.aggettivi)) if m.end() <= q < fine]
        b = min(dopo) if dopo else fine
        if dopo:   # «… sopra 140 e la media della minima»: la seconda comincia dalla «e»
            e = d.t.rfind(" e ", m.end(), b)
            b = e if e > 0 else b
        fuori.append((max(a, 0), b, m.start()))
        prima = m.end()
    return fuori


def _le_soglie(d: Domanda, x: _Lettura, v: Voluto, tavola) -> bool:
    campi = _campi(d)
    gruppi = []
    for k, (a, b, dove) in enumerate(campi):
        ss = d.soglie[k]
        prima = d.t[a:dove]
        conta = any(a <= q < dove for q in d.quante)
        if not conta and gruppi and not any(gruppi[-1][5] < q < dove for q in (*d.dove_media,)):   # «… sopra 140 e sotto 160»: il «quante volte» e' lo stesso
            conta = gruppi[-1][4]
        media = [q for q in d.dove_media if a <= q < dove]
        if conta and all(q in d.quali for q in d.quante if a <= q < dove) and any(a <= q < dove for q in d.quante):   # «quali giorni ho superato…»: vuole i giorni, non quanti sono
            conta = None
        elif not conta:
            tra = d.t[media[-1]:dove] if media else ""
            if media and _E_LA_MEDIA.search(tra):   # «la media e' sopra 130?»: e' della media che parla
                continue
            if not media or not re.search(r"\b(?:di|del|dei|degli|delle|della|dell'|of|der|des|de|dos|das|sul|sulle|sui|con)\b", tra) and media:
                if re.search(r"\b(?:mai|ever|jemals|jamais|alguna vez|alguma vez)\b", prima) or not media and not d.media and not d.estremi:
                    conta = None
                else:
                    d.perche = "una soglia senza «quante volte»"
                    return False
        gruppi.append([ss, _di_quale_colonna(d, x, v, tavola, a, b, dove, ss), a, b, conta, dove, k])
    i = 0
    while i < len(gruppi):
        ss, colonne, a, b, conta, dove, k = gruppi[i]
        if colonne is None:
            d.perche = "la colonna della soglia"
            return False
        unita = next((come.split()[1] for qui, come in x.usate.items() if come.startswith("contati ") and a <= qui < dove), "righe")
        insieme, come = [Soglie(list(colonne[2]), colonne[0], "e", unita, colonne[1] and conta is True)], ""
        while i + 1 < len(gruppi) and (legame := re.search(r"^(?:\W|[a-z']+ ){0,9}?\b(e|ed|ma|and|und|et|y|o|oppure|or|oder|ou)\b", d.t[gruppi[i][5] + 8:gruppi[i + 1][5]])) and not any(gruppi[i][5] < q < gruppi[i + 1][5] for q in (*d.quante, *d.dove_media)):
            i += 1
            altra = gruppi[i]
            if altra[1] is None:
                d.perche = "la colonna della soglia"
                return False
            come = "o" if legame[1] in ("o", "oppure", "or", "oder", "ou") else "e"
            nuova_colonna = any(gruppi[i - 1][5] < q < altra[5] for q in x.colonne)
            if len(insieme) == 1 and not nuova_colonna and [id(m) for m in altra[1][0]] == [id(m) for m in insieme[0].colonne]:
                insieme[0].soglie += altra[1][2]
                insieme[0].come = come
            else:
                insieme.append(Soglie(list(altra[1][2]), altra[1][0], "e", unita, False))
        if len(insieme) == 1 and any(s.secondo for s in insieme[0].soglie):   # «140/90»
            due = _massima_e_minima(tavola)
            if not due:
                d.perche = "140/90 senza massima e minima"
                return False
            insieme = [Soglie([insieme[0].soglie[0]], [due[0]], "e", unita, False), Soglie([insieme[0].soglie[1]], [due[1]], "e", unita, False)]
        if len(insieme) > 1:
            if any(len(s.colonne) != 1 for s in insieme):
                d.perche = "le colonne delle due soglie"
                return False
            for s in insieme:
                s.insiste = False
            v.insieme = insieme
        if conta is False:   # None = si dicono, ma non e' un numero che ha chiesto
            if len(insieme) != 1 or len(insieme[0].colonne) != 1 or v.filtro:
                d.perche = "quali righe"
                return False
            v.filtro = insieme[0]
        else:
            v.soglie += insieme
        i += 1
    return True


def _massima_e_minima(tavola) -> tuple | None:
    alte, basse = [m for m in tavola.misure if "max" in _di_pressione(m)], [m for m in tavola.misure if "min" in _di_pressione(m)]
    return (alte[0], basse[0]) if len(alte) == len(basse) == 1 else None


def _puo_essere(unita: tuple[str, Fraction], m, valori: list, titolo=()) -> bool:
    """La colonna non dice in che unita' e' («Durata: 45, 90, 60»): possono essere quelle della domanda?"""
    suoi = {c[0] for c in _CONCETTI if any(c[2].match(n) for n in parole(m.nome) if not re.match(r"valor|value|total|gesamt|somma|summe", n))}
    if suoi and unita[0] in _PARLANO_DI and suoi.isdisjoint(_PARLANO_DI[unita[0]]):   # «piu' di 5000 metri», e la colonna sono i passi
        return False
    v = [abs(x) for x in valori if x]
    if not suoi and unita[0] in ("anni", "mesi", "tempo", "gradi"):
        nel_titolo = {(s[0], s[1]) for p in titolo if (s := _scala(p))} | {(k, None) for k in _PARLANO_DI if any(c[0] in _PARLANO_DI[k] and c[2].match(p) for c in _CONCETTI for p in titolo)}
        return unita in nel_titolo or (unita[0] == "gradi" or unita == ("tempo", 60) and max(v, default=0) <= 24) and any(k == unita[0] for k, _q in nel_titolo) and not any(k == unita[0] and q not in (None, unita[1]) for k, q in nel_titolo)
    if not v or not suoi or unita[0] in (*_VALUTE, "gradi", "percento", "kwh", "calorie", "anni", "mesi"):
        return unita[0] != "percento" or "percento" in _PARLANO_DI and not suoi.isdisjoint(_PARLANO_DI["percento"])
    alto, basso, mezzi = max(v), min(v), any(x != int(x) for x in v)
    return {("tempo", 60): alto <= 16 and ("sonno" in suoi and "ore" not in suoi or mezzi), ("tempo", 1): alto >= 25 and basso >= 5, ("tempo", 1440): False, ("lunghezza", 1000): alto < 500 and "altezza" not in suoi, ("lunghezza", 1): alto >= 1000 if "altezza" not in suoi else alto < 3,
            ("lunghezza", Fraction(1, 100)): alto >= 30, ("peso", 1000): alto < 500, ("peso", 1): alto >= 500, ("volume", 1000): alto < 500, ("miglia", 1): alto < 500, ("libbre", 1): alto < 1000}.get(unita, False)


_VALUTE = ("euro", "dollari", "sterline", "franchi")
_PARLANO_DI = {"tempo": ("ore", "sonno", "ritardo", "durata"), "lunghezza": ("km", "altezza", "pioggia", "lunghezza"), "peso": ("peso", "rese", "scorta"), "volume": ("litri", "rese", "consumo", "energia", "bevande", "scorta"), "velocita": ("velocita",), "miglia": ("km",), "libbre": ("peso",), "gradi": ("temperatura",), "anni": ("eta",), "mesi": ("eta",),
               "percento": ("umidita", "ossigeno", "voti"), "kwh": ("energia", "consumo", "rese"), "calorie": ("calorie",), **dict.fromkeys(_VALUTE, _DI_SOLDI)}


def _nella_sua_unita(ss: list[Soglia], m, unita: tuple[str, Fraction] | None, titolo=()) -> list[Soglia] | None:
    """«Piu' di un'ora», e la colonna e' in minuti: sopra 60. None = quella colonna e' di un'altra cosa, o l'unita' non la dice nessuno e i numeri non tornano."""
    sua, per = _scala_di(m), 60 if m.ore else 1
    valori = [a / per for a in m.valori if a is not None]
    if unita and sua:
        if unita[0] != sua[0]:
            return ss if sua[0] == "?" and unita[0] == "euro" and re.search(r"prezz|cost|price|preis|prix|prec|€|eur", liscio(m.nome)) else None
        quanto = unita[1] / sua[1]
        return ss if quanto == 1 else [Soglia(s.segno, float(Fraction(repr(s.n)) * quanto), s.dove, s.secondo, s.decimi) for s in ss]
    if not unita:
        return ss if all(_in_scala(s.n, valori, 5 if natura(m.nome) == "misura" else 10) for s in ss) else None
    return ss if _puo_essere(unita, m, valori, titolo) and (unita[0] in _VALUTE or all(_in_scala(s.n, valori) for s in ss)) else None


def _di_quale_colonna(d: Domanda, x: _Lettura, v: Voluto, tavola, a: int, b: int, dove: int, ss: list[Soglia]) -> tuple[list, bool, list[Soglia]] | None:
    """Come _la_colonna(), con le soglie nella sua unita'."""
    if (trovata := _la_colonna(d, x, v, tavola, a, b, dove, ss)) is None:
        return None
    colonne, certa = trovata
    if any(s.secondo for s in ss):
        return colonne, certa, ss
    dopo = re.match(r" ?([^\W\d_]+|[€$£%°])(?!['\w])", d.t[dove + 8:])
    unita = _scala(dopo[1]) if dopo else ("euro", Fraction(1)) if re.search(r"[€$£] ?$", d.t[max(0, dove - 2):dove]) else None
    lette = [(m, _nella_sua_unita(ss, m, unita, tavola.di_che)) for m in colonne]
    if len(colonne) == 1:
        return (colonne, certa, lette[0][1]) if lette[0][1] is not None else None
    if unita:   # «piu' di 10 minuti», e c'e' anche una colonna di euro
        lette = [(m, s) for m, s in lette if s is not None]
        if not lette or len(lette) > 1 and any(s is not ss for _m, s in lette):
            return None
        return [m for m, _s in lette], len(lette) == 1 and _scala_di(lette[0][0]) is not None, lette[0][1]
    return colonne, certa, ss


def _la_colonna(d: Domanda, x: _Lettura, v: Voluto, tavola, a: int, b: int, dove: int, ss: list[Soglia]) -> tuple[list, bool] | None:
    """(le colonne, e' sicura?) di «sopra 140»: quella detta subito dopo («8000 passi»), o l'ultima detta prima («la massima e' andata sopra»). None = non si sa e sarebbe a caso."""
    n = ss[0].n
    dopo = [(q, c) for q, c in x.colonne.items() if dove < q < min(b, dove + 34) and not re.search(r"\b(?:e|ed|and|und|et|y|o|or)\b|·", d.t[dove + 8:q])]
    prima = [(q, c) for q, c in x.colonne.items() if a <= q < dove]
    dentro = [(q, c) for q, c in x.colonne.items() if dove < q < b]
    ancora = [(q, c) for q, c in x.colonne.items() if q < a]
    if any(s.secondo for s in ss):
        return list(tavola.misure), False
    if dopo and prima and x.usate.get(min(dopo)[0]) == "concetto" and x.usate.get(max(q for q, _c in prima)) == "colonna" and _scala(x.parola(min(dopo)[0])):   # «l'utile e' stato sopra i mille euro»: gli euro sono l'unita', la colonna e' l'utile
        dopo = []
    quali = min(dopo)[1] if dopo else max(prima, key=lambda k: k[0])[1] if prima else min(dentro, key=lambda k: k[0])[1] if dentro else None
    if quali is None and ancora and len(v.colonne) >= 1 and v.nominate:
        quali = v.colonne if len(v.colonne) == 1 or {p for m in v.colonne for p in _di_pressione(m)} == {"max", "min"} else max(ancora, key=lambda k: k[0])[1]
    if quali is None:
        quali = list(tavola.misure)
    if len(quali) == 1:
        return list(quali), True
    if {p for m in quali for p in _di_pressione(m)} == {"max", "min"} and len(quali) == 2 and (due := _massima_e_minima(tavola)):   # «la pressione sopra 140» e' la massima
        dove_sta = [m for m in due if (vv := [y for y in m.valori if y is not None]) and min(vv) * 0.97 <= n <= max(vv) * 1.03]
        if len(dove_sta) == 1:
            return dove_sta, True
        if not dove_sta and n >= 120:
            return [due[0]], True
    return list(quali), False
