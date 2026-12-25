"""Le formule di un foglio di calcolo: tradotte come le vuole il file, spostate quando entra o esce una riga, e calcolate (25/12/2026).

Dentro a un .xlsx ogni formula ha accanto il suo ultimo risultato. Se Jack aggiunge una spesa e lascia li' il totale di prima, chi apre il foglio dal telefono o da un'anteprima legge un
numero falso; e se scrive «=SOMMA(B2:B10;5)» com'e' detta in italiano, Excel trova un nome che nel file non esiste. Qui si traduce, si sposta e si calcola, senza librerie in piu'.

Si calcola solo quello che si sa fare di sicuro. Tutto il resto e' NonSo: il risultato lo mette Excel quando apre il file, e nessuno ne legge uno inventato.

- in_inglese(formula): «=SOMMA(B2:B10;5)» → «SUM(B2:B10,5)»;
- da_scrivere(formula): la stessa, controllata: una formula scritta male rende il file «rovinato» per Excel;
- sposta(formula, …): gli stessi riferimenti dopo che sono entrate o uscite righe o colonne, o la formula copiata altrove;
- calcola(formula, valore_di, foglio): il risultato."""
from __future__ import annotations

import datetime
import math
import re
import time
import unicodedata
from decimal import ROUND_DOWN, ROUND_HALF_UP, ROUND_UP, Decimal
from functools import lru_cache

RIGHE, COLONNE = 1_048_576, 16_384   # quante ne ha un foglio


class NonSo(Exception):
    """Non si sa calcolare di sicuro: lo fa Excel."""


class Malscritta(ValueError):
    """La formula cosi' non si puo' scrivere: il messaggio dice che cosa non va."""


class Sbaglio(str):
    """Un errore di Excel («#DIV/0!»): e' un valore come gli altri, e passa a chi lo guarda."""


class _Salta(Exception):
    """Un errore di Excel incontrato a meta' conto: arriva fino a chi lo prende (SE.ERRORE), o e' il risultato."""

    def __init__(self, errore: Sbaglio):
        self.errore = errore


DIVISO, VALORE, RIF, NOME, NUM, NON_DISP = map(Sbaglio, ("#DIV/0!", "#VALUE!", "#REF!", "#NAME?", "#NUM!", "#N/A"))


# ------------------------------------------------------------------ lettere e numeri delle colonne

@lru_cache(maxsize=20_000)
def lettera(n: int) -> str:
    t = ""
    while n > 0:
        n, r = divmod(n - 1, 26)
        t = chr(65 + r) + t
    return t


@lru_cache(maxsize=20_000)
def numero(lettere: str) -> int:
    n = 0
    for c in lettere.upper():
        n = n * 26 + ord(c) - 64
    return n


# ------------------------------------------------------------------ i pezzi di una formula

_NOME = r"(?:[^\W\d][\w.\\?]*+|\\[\w.\\?]*+)"
_FOGLIO = r"(?:'(?:[^']|'')*+'|[^\W\d][\w.]*+(?::[^\W\d][\w.]*+)?+|\[\d{1,4}\](?:[^\W\d][\w.]*+)?+)!"
_CASELLA = r"\$?[A-Za-z]{1,3}\$?\d{1,7}"
_RIF = rf"(?:{_CASELLA}(?::{_CASELLA})?|\$?[A-Za-z]{{1,3}}:\$?[A-Za-z]{{1,3}}|\$?\d{{1,7}}:\$?\d{{1,7}})(?![\w.(\[!])"
_QUADRE = r"\[(?:[^\[\]']|'.|\[(?:[^\[\]']|'.)*+\])*+\]"
_TESTO = r'"(?:[^"]|"")*+"'
# Tutti i pezzi, uno dopo l'altro. «§» sta al posto di un riferimento: formule uguali in righe diverse hanno lo stesso modello, che si legge una volta sola.
_PEZZO = re.compile(rf"(?P<testo>{_TESTO})|(?P<dove>{_FOGLIO})?+(?:(?P<rif>{_RIF})|(?P<sbaglio>#(?:N/A|DIV/0!|[A-Z_]+[!?]|[A-Z_]+))|(?P<tab>{_NOME}?+{_QUADRE})|(?P<fun>{_NOME}(?=\())|(?P<nome>{_NOME})|(?P<posto>§))"
                    r"|(?P<num>(?:\d++(?:\.\d*+)?+|\.\d++)(?:[eE][+-]?\d++)?+)|(?P<segno><=|>=|<>|[-+*/^&=<>%:,(){};@#])|(?P<spazio>\s++)")
# Solo quello che serve per trovare i riferimenti; i numeri ci sono perche' «1E5» non e' la casella E5.
_CON_RIF = re.compile(rf"(?P<testo>{_TESTO})|(?P<dove>{_FOGLIO})?+(?:(?P<rif>{_RIF})|{_NOME}?+{_QUADRE}|{_NOME})|\d[\w.]*+")
_PARTI = re.compile(r"(\$?)([A-Za-z]{1,3})(\$?)(\d{1,7})(?::(\$?)([A-Za-z]{1,3})(\$?)(\d{1,7}))?|(\$?)([A-Za-z]{1,3}):(\$?)([A-Za-z]{1,3})|(\$?)(\d{1,7}):(\$?)(\d{1,7})")


class Rif:
    """Un riferimento scritto in una formula: da quale casella a quale, e dove ci sono i $. «tipo»: «casella», «zona», «colonne» (A:C), «righe» (2:5)."""
    __slots__ = ("dove", "tipo", "c1", "r1", "c2", "r2", "fc1", "fr1", "fc2", "fr2")

    def __init__(self, dove: str, testo: str):
        m = _PARTI.fullmatch(testo)
        self.dove = dove
        if m[2]:
            self.fc1, self.c1, self.fr1, self.r1 = m[1], numero(m[2]), m[3], int(m[4])
            self.tipo = "zona" if m[6] else "casella"
            self.fc2, self.c2, self.fr2, self.r2 = (m[5], numero(m[6]), m[7], int(m[8])) if m[6] else (m[1], self.c1, m[3], self.r1)
        elif m[10]:
            self.tipo, self.fc1, self.c1, self.fc2, self.c2, self.fr1, self.r1, self.fr2, self.r2 = "colonne", m[9], numero(m[10]), m[11], numero(m[12]), "$", 1, "$", RIGHE
        else:
            self.tipo, self.fr1, self.r1, self.fr2, self.r2, self.fc1, self.c1, self.fc2, self.c2 = "righe", m[13], int(m[14]), m[15], int(m[16]), "$", 1, "$", COLONNE

    def __str__(self) -> str:
        if not (0 < min(self.c1, self.c2) and max(self.c1, self.c2) <= COLONNE and 0 < min(self.r1, self.r2) and max(self.r1, self.r2) <= RIGHE):
            return self.dove + "#REF!"
        if self.tipo == "colonne":
            return f"{self.dove}{self.fc1}{lettera(self.c1)}:{self.fc2}{lettera(self.c2)}"
        if self.tipo == "righe":
            return f"{self.dove}{self.fr1}{self.r1}:{self.fr2}{self.r2}"
        prima = f"{self.dove}{self.fc1}{lettera(self.c1)}{self.fr1}{self.r1}"
        return prima if self.tipo == "casella" else f"{prima}:{self.fc2}{lettera(self.c2)}{self.fr2}{self.r2}"

    def foglio(self, qui: str) -> str:
        """Il nome del foglio che guarda, minuscolo; «qui» se non lo dice. "" = piu' fogli insieme, o un altro file."""
        return nome_del_foglio(self.dove) if self.dove else qui.lower()


@lru_cache(maxsize=2000)
def nome_del_foglio(dove: str) -> str:
    """«'Spese 2026'!» → «spese 2026». "" = «Gennaio:Marzo!» o «[1]Foglio1!»."""
    t = dove[:-1]
    if t.startswith("'"):
        t = t[1:-1].replace("''", "'")
    return "" if "[" in t or ":" in t else t.lower()


def fra_apici(nome: str) -> str:
    """Il nome di un foglio come va scritto davanti a una casella: «Spese», «'Spese 2026'»."""
    semplice = re.fullmatch(r"[^\W\d][\w.]*+", nome) and not re.fullmatch(r"(?i)[A-Z]{1,3}\d{1,7}|R\d*C\d*|R|C|TRUE|FALSE|VERO|FALSO", nome)
    return nome if semplice else "'" + nome.replace("'", "''") + "'"


def con_riferimenti(formula: str, cambia) -> str:
    """Ogni riferimento passa da «cambia»: che lo modifica e torna True, o torna False e resta scritto com'era."""
    def uno(m: re.Match) -> str:
        if m["rif"] is None:
            return m[0]
        r = Rif(m["dove"] or "", m["rif"])
        return str(r) if r.c2 <= COLONNE and cambia(r) else m[0]   # «XYZ10»: quella colonna non c'e', e' un nome
    return _CON_RIF.sub(uno, _non_infinita(formula))


def _non_infinita(formula: str) -> str:
    """In Excel una formula ha al massimo 8.192 caratteri: una molto piu' lunga e' un guasto, o una trappola per far girare a vuoto chi la legge."""
    if len(formula) > 16_384:
        raise NonSo
    return formula


def riferimenti(formula: str) -> list[Rif]:
    return [Rif(m["dove"] or "", m["rif"]) for m in _CON_RIF.finditer(_non_infinita(formula)) if m["rif"] is not None]


def _entrate(a: int, b: int, da: int, quante: int, ultima: int) -> tuple[int, int] | None:
    """Dove finiscono le righe (o le colonne) da «a» a «b» dopo che a «da» ne sono entrate «quante», o uscite se sono meno di zero. None = sono sparite."""
    if quante > 0:
        return a + quante if a >= da else a, min(ultima, b + quante) if b >= da and a != b else b + quante if b >= da else b   # C2:C1048576 arriva gia' in fondo al foglio
    dopo = da - quante   # la prima che resta
    if a >= da and b < dopo:
        return None
    return a if a < da else da if a < dopo else a + quante, b if b < da or b == ultima and a == 1 else da - 1 if b < dopo else b + quante


def sposta(formula: str, foglio: str = "", qui: str = "", righe: tuple[int, int] = (0, 0), colonne: tuple[int, int] = (0, 0), giu: int = 0, destra: int = 0) -> str:
    """Gli stessi riferimenti dopo che nel foglio «foglio» a righe=(da, quante) sono entrate delle righe, o uscite se «quante» e' meno di zero (colonne: lo stesso). «qui» e' il foglio dove sta
    la formula: se i due nomi sono vuoti vale per tutti i riferimenti senza foglio davanti. Con «giu» e «destra» la formula e' copiata altrove, e si muovono solo quelli senza $."""
    def cambia(r: Rif) -> bool:
        if giu or destra:
            if r.tipo != "colonne":
                r.r1, r.r2 = r.r1 if r.fr1 else r.r1 + giu, r.r2 if r.fr2 else r.r2 + giu
            if r.tipo != "righe":
                r.c1, r.c2 = r.c1 if r.fc1 else r.c1 + destra, r.c2 if r.fc2 else r.c2 + destra
            return True
        suo = r.foglio(qui)
        if suo != foglio.lower() or r.dove and not suo:
            return False
        prima = r.r1, r.r2, r.c1, r.c2
        for (da, quante), a, b, ultima in ((righe, "r1", "r2", RIGHE), (colonne, "c1", "c2", COLONNE)):
            if quante:
                x, y = getattr(r, a), getattr(r, b)
                nuove = _entrate(min(x, y), max(x, y), da, quante, ultima)
                if nuove is None:
                    r.r1 = 0   # scritto diventa #REF!
                    return True
                setattr(r, a, nuove[0] if x <= y else nuove[1])
                setattr(r, b, nuove[1] if x <= y else nuove[0])
        return prima != (r.r1, r.r2, r.c1, r.c2)
    return con_riferimenti(formula, cambia)


# ------------------------------------------------------------------ come si dicono, e come le vuole il file

_ITALIANO = """ABS=ABS ASS=ABS SE=IF E=AND O=OR NON=NOT SE.ERRORE=IFERROR SE.NON.DISP.=IFNA SE.NON.DISP=IFNA PIU.SE=IFS SOMMA=SUM SOMMA.SE=SUMIF SOMMA.PIU.SE=SUMIFS SOMMA.Q=SUMSQ MATR.SOMMA.PRODOTTO=SUMPRODUCT SUBTOTALE=SUBTOTAL
MEDIA=AVERAGE MEDIA.SE=AVERAGEIF MEDIA.PIU.SE=AVERAGEIFS MEDIA.VALORI=AVERAGEA MEDIANA=MEDIAN MODA=MODE MAX.PIU.SE=MAXIFS MIN.PIU.SE=MINIFS MAX.VALORI=MAXA MIN.VALORI=MINA GRANDE=LARGE PICCOLO=SMALL RANGO=RANK RANGO.UG=RANK.EQ
RANGO.MEDIA=RANK.AVG CONTA.NUMERI=COUNT CONTA.VALORI=COUNTA CONTA.VUOTE=COUNTBLANK CONTA.SE=COUNTIF CONTA.PIU.SE=COUNTIFS FREQUENZA=FREQUENCY DEV.ST=STDEV DEV.ST.C=STDEV.S DEV.ST.P=STDEV.P DEV.ST.POP=STDEVP VAR.POP=VARP
PRODOTTO=PRODUCT ARROTONDA=ROUND ARROTONDA.PER.DIF=ROUNDDOWN ARROTONDA.PER.ECC=ROUNDUP ARROTONDA.DIFETTO=FLOOR ARROTONDA.ECCESSO=CEILING ARROTONDA.MULTIPLO=MROUND TRONCA=TRUNC RESTO=MOD QUOZIENTE=QUOTIENT SEGNO=SIGN RADQ=SQRT
POTENZA=POWER PI.GRECO=PI SEN=SIN DISPARI=ODD PARI=EVEN FATTORIALE=FACT CASUALE=RAND CASUALE.TRA=RANDBETWEEN GRADI=DEGREES RADIANTI=RADIANS COMBINAZIONE=COMBIN AGGREGA=AGGREGATE CERCA.VERT=VLOOKUP CERCA.ORIZZ=HLOOKUP CERCA.X=XLOOKUP
CERCA=LOOKUP CONFRONTA=MATCH CONFRONTA.X=XMATCH INDICE=INDEX INDIRETTO=INDIRECT SCARTO=OFFSET SCEGLI=CHOOSE RIF.RIGA=ROW RIF.COLONNA=COLUMN RIGHE=ROWS COLONNE=COLUMNS INDIRIZZO=ADDRESS COLLEG.IPERTESTUALE=HYPERLINK FILTRO=FILTER
DATI.ORDINA=SORT DATI.ORDINA.PER=SORTBY UNICI=UNIQUE SEQUENZA=SEQUENCE MATR.TRASPOSTA=TRANSPOSE CONCATENA=CONCATENATE TESTO.UNISCI=TEXTJOIN SINISTRA=LEFT DESTRA=RIGHT STRINGA.ESTRAI=MID LUNGHEZZA=LEN ANNULLA.SPAZI=TRIM MAIUSC=UPPER
MINUSC=LOWER MAIUSC.INIZ=PROPER TESTO=TEXT VALORE=VALUE TROVA=FIND RICERCA=SEARCH SOSTITUISCI=SUBSTITUTE RIMPIAZZA=REPLACE RIPETI=REPT IDENTICO=EXACT CODICE.CARATT=CHAR CODICE=CODE LIBERA=CLEAN FISSO=FIXED OGGI=TODAY ADESSO=NOW
DATA=DATE DATA.VALORE=DATEVALUE ANNO=YEAR MESE=MONTH GIORNO=DAY ORA=HOUR MINUTO=MINUTE SECONDO=SECOND ORARIO=TIME ORARIO.VALORE=TIMEVALUE GIORNO.SETTIMANA=WEEKDAY NUM.SETTIMANA=WEEKNUM NUM.SETTIMANA.ISO=ISOWEEKNUM DATA.MESE=EDATE
FINE.MESE=EOMONTH GIORNO.LAVORATIVO=WORKDAY GIORNI.LAVORATIVI.TOT=NETWORKDAYS GIORNI=DAYS GIORNO360=DAYS360 DATA.DIFF=DATEDIF FRAZIONE.ANNO=YEARFRAC VAL.VUOTO=ISBLANK VAL.NUMERO=ISNUMBER VAL.TESTO=ISTEXT VAL.ERRORE=ISERROR
VAL.ERR=ISERR VAL.NON.DISP=ISNA VAL.NON.TESTO=ISNONTEXT VAL.LOGICO=ISLOGICAL VAL.PARI=ISEVEN VAL.DISPARI=ISODD VAL.FORMULA=ISFORMULA NON.DISP=NA NUM=N TIPO=TYPE CELLA=CELL VERO=TRUE FALSO=FALSE RATA=PMT INTERESSI=IPMT P.RATA=PPMT
VA=PV VAL.FUT=FV VAN=NPV TIR.COST=IRR TASSO=RATE NUM.RATE=NPER AMMORT.COST=SLN EFFETTIVO=EFFECT NOMINALE=NOMINAL"""
_TEDESCO = """WENN=IF UND=AND ODER=OR NICHT=NOT WENNFEHLER=IFERROR WENNS=IFS SUMME=SUM SUMMEWENN=SUMIF SUMMEWENNS=SUMIFS SUMMENPRODUKT=SUMPRODUCT TEILERGEBNIS=SUBTOTAL MITTELWERT=AVERAGE MITTELWERTWENN=AVERAGEIF MITTELWERTWENNS=AVERAGEIFS
ANZAHL=COUNT ANZAHL2=COUNTA ANZAHLLEEREZELLEN=COUNTBLANK ZAHLENWENN=COUNTIF ZAHLENWENNS=COUNTIFS PRODUKT=PRODUCT RUNDEN=ROUND ABRUNDEN=ROUNDDOWN AUFRUNDEN=ROUNDUP GANZZAHL=INT REST=MOD WURZEL=SQRT POTENZ=POWER SVERWEIS=VLOOKUP
WVERWEIS=HLOOKUP XVERWEIS=XLOOKUP VERGLEICH=MATCH VERKETTEN=CONCATENATE TEXTKETTE=CONCAT TEXTVERKETTEN=TEXTJOIN LINKS=LEFT RECHTS=RIGHT TEIL=MID LANGE=LEN GLATTEN=TRIM GROSS=UPPER KLEIN=LOWER WERT=VALUE HEUTE=TODAY JETZT=NOW
DATUM=DATE JAHR=YEAR MONAT=MONTH TAG=DAY WAHR=TRUE FALSCH=FALSE KGROSSTE=LARGE KKLEINSTE=SMALL ISTLEER=ISBLANK ISTZAHL=ISNUMBER RMZ=PMT"""
_FRANCESE = """SI=IF ET=AND OU=OR SIERREUR=IFERROR SI.CONDITIONS=IFS SOMME=SUM SOMME.SI=SUMIF SOMME.SI.ENS=SUMIFS SOMMEPROD=SUMPRODUCT SOUS.TOTAL=SUBTOTAL MOYENNE=AVERAGE MOYENNE.SI=AVERAGEIF MOYENNE.SI.ENS=AVERAGEIFS NB=COUNT NBVAL=COUNTA
NB.VIDE=COUNTBLANK NB.SI=COUNTIF NB.SI.ENS=COUNTIFS PRODUIT=PRODUCT ARRONDI=ROUND ARRONDI.INF=ROUNDDOWN ARRONDI.SUP=ROUNDUP ENT=INT RACINE=SQRT PUISSANCE=POWER RECHERCHEV=VLOOKUP RECHERCHEH=HLOOKUP RECHERCHEX=XLOOKUP EQUIV=MATCH
CONCATENER=CONCATENATE JOINDRE.TEXTE=TEXTJOIN GAUCHE=LEFT DROITE=RIGHT STXT=MID NBCAR=LEN SUPPRESPACE=TRIM MAJUSCULE=UPPER MINUSCULE=LOWER TEXTE=TEXT CNUM=VALUE AUJOURDHUI=TODAY MAINTENANT=NOW ANNEE=YEAR MOIS=MONTH JOUR=DAY VRAI=TRUE
FAUX=FALSE GRANDE.VALEUR=LARGE PETITE.VALEUR=SMALL ESTVIDE=ISBLANK ESTNUM=ISNUMBER VPM=PMT"""
_SPAGNOLO = """Y=AND NO=NOT SI.ERROR=IFERROR SI.CONJUNTO=IFS SUMA=SUM SUMAR.SI=SUMIF SUMAR.SI.CONJUNTO=SUMIFS SUMAPRODUCTO=SUMPRODUCT SUBTOTALES=SUBTOTAL PROMEDIO=AVERAGE PROMEDIO.SI=AVERAGEIF PROMEDIO.SI.CONJUNTO=AVERAGEIFS CONTAR=COUNT
CONTARA=COUNTA CONTAR.BLANCO=COUNTBLANK CONTAR.SI=COUNTIF CONTAR.SI.CONJUNTO=COUNTIFS PRODUCTO=PRODUCT REDONDEAR=ROUND REDONDEAR.MENOS=ROUNDDOWN REDONDEAR.MAS=ROUNDUP ENTERO=INT RESIDUO=MOD RAIZ=SQRT POTENCIA=POWER BUSCARV=VLOOKUP
BUSCARH=HLOOKUP BUSCARX=XLOOKUP COINCIDIR=MATCH CONCATENAR=CONCATENATE UNIRCADENAS=TEXTJOIN IZQUIERDA=LEFT DERECHA=RIGHT EXTRAE=MID LARGO=LEN ESPACIOS=TRIM MAYUSC=UPPER TEXTO=TEXT VALOR=VALUE HOY=TODAY AHORA=NOW FECHA=DATE ANO=YEAR
MES=MONTH DIA=DAY VERDADERO=TRUE K.ESIMO.MAYOR=LARGE K.ESIMO.MENOR=SMALL ESBLANCO=ISBLANK ESNUMERO=ISNUMBER PAGO=PMT"""
_PORTOGHESE = """NAO=NOT SEERRO=IFERROR SE.ERRO=IFERROR SES=IFS SOMA=SUM SOMASE=SUMIF SOMA.SE=SUMIF SOMASES=SUMIFS SOMARPRODUTO=SUMPRODUCT MEDIASE=AVERAGEIF MEDIASES=AVERAGEIFS CONT.NUM=COUNT CONTAR.NUM=COUNT CONT.VALORES=COUNTA CONTAR.VAL=COUNTA
CONTAR.VAZIO=COUNTBLANK CONT.SE=COUNTIF CONTAR.SE=COUNTIF CONT.SES=COUNTIFS MULT=PRODUCT PRODUTO=PRODUCT ARRED=ROUND ARREDONDAR.PARA.BAIXO=ROUNDDOWN ARREDONDAR.PARA.CIMA=ROUNDUP PROCV=VLOOKUP PROCH=HLOOKUP PROCX=XLOOKUP
CORRESP=MATCH UNIRTEXTO=TEXTJOIN ESQUERDA=LEFT DIREITA=RIGHT EXT.TEXTO=MID NUM.CARACT=LEN ARRUMAR=TRIM MAIUSCULA=UPPER MINUSCULA=LOWER HOJE=TODAY AGORA=NOW VERDADEIRO=TRUE MAIOR=LARGE MENOR=SMALL EHCELVAZIA=ISBLANK EHNUM=ISNUMBER
PGTO=PMT"""
_TRADOTTE = {k: v for lingua in (_PORTOGHESE, _SPAGNOLO, _FRANCESE, _TEDESCO, _ITALIANO) for k, v in (x.split("=") for x in lingua.split())}
_ERRORI = {"#RIF!": "#REF!", "#VALORE!": "#VALUE!", "#NOME?": "#NAME?", "#N/D": "#N/A", "#NULLO!": "#NULL!", "#BEZUG!": "#REF!", "#WERT!": "#VALUE!", "#NV": "#N/A", "#ZAHL!": "#NUM!", "#VALEUR!": "#VALUE!", "#NOM?": "#NAME?", "#VALOR!": "#VALUE!"}
_SPECIALI = {"totali": "Totals", "totale": "Totals", "intestazioni": "Headers", "dati": "Data", "tutti": "All", "tutto": "All", "questa riga": "This Row", "ergebnisse": "Totals", "kopfzeilen": "Headers", "daten": "Data", "alle": "All",
             "diese zeile": "This Row", "totaux": "Totals", "en-tetes": "Headers", "donnees": "Data", "tout": "All", "cette ligne": "This Row", "totales": "Totals", "encabezados": "Headers", "datos": "Data", "todo": "All",
             "esta fila": "This Row", "totais": "Totals", "cabecalhos": "Headers", "dados": "Data", "tudo": "All", "esta linha": "This Row"}

# Quante cose vuole ogni funzione: con una di piu' o di meno Excel dice che il file e' rovinato.
_QUANTE = {n: tuple(int(x) if x else 255 for x in (q.split("-") if "-" in q else (q, q))) for n, _due, q in (x.partition(":") for x in """ABS:1 ACOS:1 ADDRESS:2-5 AND:1- ASIN:1 ATAN:1 ATAN2:2 AVERAGE:1- AVERAGEA:1- AVERAGEIF:2-3 AVERAGEIFS:3-
CEILING:2 CELL:1-2 CHAR:1 CHOOSE:2- CLEAN:1 CODE:1 COLUMN:0-1 COLUMNS:1 COMBIN:2 CONCAT:1- CONCATENATE:1- CORREL:2 COS:1 COUNT:1- COUNTA:1- COUNTBLANK:1 COUNTIF:2 COUNTIFS:2- CUMIPMT:6 CUMPRINC:6 DATE:3 DATEDIF:3 DATEVALUE:1 DAY:1
DAYS:2 DAYS360:2-3 DEGREES:1 EDATE:2 EFFECT:2 EOMONTH:2 EVEN:1 EXACT:2 EXP:1 FACT:1 FALSE:0 FIND:2-3 FIXED:1-3 FLOOR:2 FORECAST:3 FREQUENCY:2 FV:3-5 GCD:1- GEOMEAN:1- HLOOKUP:3-4 HOUR:1 HYPERLINK:1-2 IF:2-3 IFERROR:2 IFNA:2 IFS:2-
INDEX:2-4 INDIRECT:1-2 INT:1 IPMT:4-6 IRR:1-2 ISBLANK:1 ISERR:1 ISERROR:1 ISEVEN:1 ISFORMULA:1 ISLOGICAL:1 ISNA:1 ISNONTEXT:1 ISNUMBER:1 ISODD:1 ISOWEEKNUM:1 ISREF:1 ISTEXT:1 LARGE:2 LCM:1- LEFT:1-2 LEN:1 LN:1 LOG:1-2 LOG10:1
LOOKUP:2-3 LOWER:1 MATCH:2-3 MAX:1- MAXA:1- MAXIFS:3- MEDIAN:1- MID:3 MIN:1- MINA:1- MINIFS:3- MINUTE:1 MOD:2 MODE:1- MONTH:1 MROUND:2 N:1 NA:0 NETWORKDAYS:2-3 NOMINAL:2 NOT:1 NOW:0 NPER:3-5 NPV:2- ODD:1 OFFSET:3-5 OR:1-
PERCENTILE:2 PI:0 PMT:3-5 POWER:2 PPMT:4-6 PRODUCT:1- PROPER:1 PV:3-5 QUARTILE:2 QUOTIENT:2 RADIANS:1 RAND:0 RANDBETWEEN:2 RANK:2-3 RANK.EQ:2-3 RANK.AVG:2-3 RATE:3-6 REPLACE:4 REPT:2 RIGHT:1-2 ROUND:2 ROUNDDOWN:2 ROUNDUP:2 ROW:0-1
ROWS:1 SEARCH:2-3 SECOND:1 SIGN:1 SIN:1 SLN:3 SMALL:2 SQRT:1 STDEV:1- STDEV.S:1- STDEV.P:1- STDEVP:1- SUBSTITUTE:3-4 SUBTOTAL:2- SUM:1- SUMIF:2-3 SUMIFS:3- SUMPRODUCT:1- SUMSQ:1- SWITCH:3- T:1 TAN:1 TEXT:2 TEXTJOIN:3- TIME:3
TIMEVALUE:1 TODAY:0 TRANSPOSE:1 TRIM:1 TRUE:0 TRUNC:1-2 TYPE:1 UPPER:1 VALUE:1 VAR:1- VARP:1- VLOOKUP:3-4 WEEKDAY:1-2 WEEKNUM:1-2 WORKDAY:2-3 XLOOKUP:3-6 XMATCH:2-4 XOR:1- YEAR:1 YEARFRAC:2-3""".split())}
# Le altre che esistono, senza sapere quante cose vogliono; e quelle arrivate dopo il 2007, che nel file hanno «_xlfn.» davanti (se manca, Excel scrive #NOME?).
_ALTRE = frozenset("""ACCRINT ACCRINTM ACOSH AMORDEGRC AMORLINC AREAS ASC ASINH ATANH AVEDEV BAHTTEXT BESSELI BESSELJ BESSELK BESSELY BETADIST BETAINV BIN2DEC BIN2HEX BIN2OCT BINOMDIST CHIDIST CHIINV CHITEST COMPLEX CONFIDENCE CONVERT COSH COUPDAYBS
COUPDAYS COUPDAYSNC COUPNCD COUPNUM COUPPCD COVAR CRITBINOM CUBEKPIMEMBER CUBEMEMBER CUBEMEMBERPROPERTY CUBERANKEDMEMBER CUBESET CUBESETCOUNT CUBEVALUE DAVERAGE DB DCOUNT DCOUNTA DDB DEC2BIN DEC2HEX DEC2OCT DELTA DEVSQ DGET DISC DMAX DMIN
DOLLAR DOLLARDE DOLLARFR DPRODUCT DSTDEV DSTDEVP DSUM DURATION DVAR DVARP ERF ERFC ERROR.TYPE EXPONDIST FACTDOUBLE FDIST FINDB FINV FISHER FISHERINV FTEST FVSCHEDULE GAMMADIST GAMMAINV GAMMALN GESTEP GETPIVOTDATA GROWTH HARMEAN HEX2BIN
HEX2DEC HEX2OCT HYPGEOMDIST IMABS IMAGINARY IMARGUMENT IMCONJUGATE IMCOS IMDIV IMEXP IMLN IMLOG10 IMLOG2 IMPOWER IMPRODUCT IMREAL IMSIN IMSQRT IMSUB IMSUM INFO INTERCEPT INTRATE ISPMT JIS KURT LEFTB LENB LINEST LOGEST LOGINV
LOGNORMDIST MDETERM MDURATION MIDB MINVERSE MIRR MMULT MULTINOMIAL NEGBINOMDIST NETWORKDAYS.INTL NORMDIST NORMINV NORMSDIST NORMSINV OCT2BIN OCT2DEC OCT2HEX ODDFPRICE ODDFYIELD ODDLPRICE ODDLYIELD PEARSON PERCENTRANK PERMUT PHONETIC POISSON
PRICE PRICEDISC PRICEMAT PROB RECEIVED REPLACEB RIGHTB ROMAN RSQ RTD SEARCHB SERIESSUM SINH SKEW SLOPE SQRTPI STANDARDIZE STDEVA STDEVPA STEYX SUMX2MY2 SUMX2PY2 SUMXMY2 SYD TANH TBILLEQ TBILLPRICE TBILLYIELD TDIST TINV TREND TRIMMEAN
TTEST VARA VARPA VDB WEIBULL WORKDAY.INTL XIRR XNPV YIELD YIELDDISC YIELDMAT ZTEST""".split())
_NUOVE = frozenset("""ACOT ACOTH AGGREGATE ARABIC ARRAYTOTEXT BASE BETA.DIST BETA.INV BINOM.DIST BINOM.DIST.RANGE BINOM.INV BITAND BITLSHIFT BITOR BITRSHIFT BITXOR CEILING.MATH CEILING.PRECISE CHISQ.DIST CHISQ.DIST.RT CHISQ.INV CHISQ.INV.RT CHISQ.TEST
COMBINA CONCAT CONFIDENCE.NORM CONFIDENCE.T COT COTH COVARIANCE.P COVARIANCE.S CSC CSCH DAYS DECIMAL ERF.PRECISE ERFC.PRECISE EXPON.DIST F.DIST F.DIST.RT F.INV F.INV.RT F.TEST FILTERXML FLOOR.MATH FLOOR.PRECISE FORECAST.ETS
FORECAST.ETS.CONFINT FORECAST.ETS.SEASONALITY FORECAST.ETS.STAT FORECAST.LINEAR FORMULATEXT GAMMA GAMMA.DIST GAMMA.INV GAMMALN.PRECISE GAUSS HYPGEOM.DIST IFNA IFS IMAGE IMCOSH IMCOT IMCSC IMCSCH IMSEC IMSECH IMSINH IMTAN ISFORMULA
ISOWEEKNUM LOGNORM.DIST LOGNORM.INV MAXIFS MINIFS MODE.SNGL NEGBINOM.DIST NORM.DIST NORM.INV NORM.S.DIST NORM.S.INV NUMBERVALUE PDURATION PERCENTILE.EXC PERCENTILE.INC PERCENTRANK.EXC PERCENTRANK.INC PERMUTATIONA PHI POISSON.DIST
QUARTILE.EXC QUARTILE.INC RANK.AVG RANK.EQ RRI SEC SECH SHEET SHEETS SKEW.P STDEV.P STDEV.S SWITCH T.DIST T.DIST.2T T.DIST.RT T.INV T.INV.2T T.TEST TEXTAFTER TEXTBEFORE TEXTJOIN UNICHAR UNICODE VALUETOTEXT VAR.P VAR.S WEBSERVICE
WEIBULL.DIST XLOOKUP XMATCH XOR Z.TEST""".split())
# Queste danno tante caselle insieme, o vogliono un file scritto in un altro modo: da qui non si scrivono.
_SOLO_EXCEL = frozenset("""FILTER SORT SORTBY UNIQUE SEQUENCE RANDARRAY LET LAMBDA BYCOL BYROW CHOOSECOLS CHOOSEROWS DROP EXPAND HSTACK VSTACK MAKEARRAY MAP REDUCE SCAN TAKE TEXTSPLIT TOCOL TOROW WRAPCOLS WRAPROWS MUNIT MODE.MULT FREQUENCY TRANSPOSE
MMULT MINVERSE LINEST LOGEST TREND GROWTH STOCKHISTORY GROUPBY PIVOTBY PY ISOMITTED""".split())
CONOSCIUTE = frozenset((*_QUANTE, *_ALTRE, *_NUOVE, *_SOLO_EXCEL))

_DETTO = re.compile(rf"(?P<testo>{_TESTO})|(?P<dove>'(?:[^']|'')*+'!|[^\W\d][\w.]*+!)?+(?:(?P<rif>{_RIF})|(?P<tab>{_NOME}?+{_QUADRE})|(?P<fun>{_NOME}(?=\s{{0,3}}\())|(?P<nome>{_NOME}))|(?P<sbaglio>#[¡¿]?[^\W\d_]+(?:/[^\W_]{{1,2}})?[!?]?)"
                    r"|(?P<num>\d++(?:\.\d++)?+|\.\d++)|(?P<altro>.)", re.S)


def _senza_accenti(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))


def _nome_inglese(n: str) -> tuple[str, bool]:
    """(il nome com'e' nel file, se era detto in un'altra lingua)."""
    grande = n.upper()
    nudo = grande.replace("_XLFN.", "").replace("_XLWS.", "")
    if nudo in CONOSCIUTE:
        return grande if grande == nudo else n, False
    tradotto = _TRADOTTE.get(_senza_accenti(grande).rstrip("'"))
    return (tradotto, True) if tradotto else (n, False)


def _quadre_inglesi(t: str) -> str:
    """«Tabella1[[#Totali];[Importo]]» → «Tabella1[[#Totals],[Importo]]»; «[@Importo]» e «Tabella1[@Importo]» → «[[#This Row],[Importo]]»."""
    nome, _q, dentro = t.partition("[")
    dentro = dentro[:-1]
    dentro = re.sub(r"\][;,]\s?\[", "],[", dentro)
    dentro = re.sub(r"#([^\[\]#@]{3,20})(?=\]|$)", lambda m: "#" + _SPECIALI.get(_senza_accenti(m[1]).lower(), m[1]), dentro)
    if dentro.startswith("@") and nome:
        resto = dentro[1:].strip()
        dentro = "[#This Row]" + (("," + (resto if resto.startswith("[") else f"[{resto}]")) if resto else "")
    return f"{nome}[{dentro}]"


def _tradotta(formula: str, virgole: bool | None) -> str:
    """«virgole»: True = una virgola fra due cifre e' quella dei decimali; False = divide due cose; None = dipende da dov'e' (dentro a una funzione detta in un'altra lingua e' un decimale)."""
    pezzi = [(m.lastgroup, m[0], m["dove"] or "") for m in _DETTO.finditer(formula)]
    punto_e_virgola = any(tipo == "altro" and t == ";" for tipo, t, _d in pezzi)
    fuori, aperte, i = [], [], 0
    while i < len(pezzi):
        tipo, t, dove = pezzi[i]
        if tipo == "fun":
            nome, altra = _nome_inglese(t)
            while pezzi[i + 1][1] != "(":   # «SOMMA (A1)»: nel file lo spazio non ci va
                i += 1
            i += 1
            fuori += [nome, "("]
            aperte.append((True, altra))
        elif tipo == "nome" and not dove and _senza_accenti(t).upper() in ("VERO", "FALSO", "WAHR", "FALSCH", "VRAI", "FAUX", "VERDADERO", "VERDADEIRO", "TRUE", "FALSE"):
            fuori.append(_TRADOTTE.get(_senza_accenti(t).upper(), t.upper()))
        elif tipo == "rif":
            fuori.append(dove + t[len(dove):].upper())
        elif tipo == "tab":
            fuori.append(_quadre_inglesi(t))
        elif tipo == "sbaglio":
            fuori.append(_ERRORI.get(_senza_accenti(t).upper().replace("¡", "").replace("¿", ""), t.upper()))
        elif t == "(":
            aperte.append((False, False))
            fuori.append(t)
        elif t == ")":
            if aperte:
                aperte.pop()
            fuori.append(t)
        elif t == "{":
            fine = next((k for k in range(i, len(pezzi)) if pezzi[k][1] == "}"), len(pezzi) - 1)   # {1.2;3}: li' dentro la virgola divide sempre, e il punto e virgola va a capo
            fuori += [{"\\": ","}.get(x[1], x[1]) for x in pezzi[i:fine + 1]]
            i = fine
        elif t == ";":
            fuori.append(",")
        elif t == "," and 0 < i < len(pezzi) - 1 and pezzi[i - 1][0] == pezzi[i + 1][0] == "num" and "." not in fuori[-1] and pezzi[i + 1][1].isdigit():
            funzione, altra = aperte[-1] if aperte else (False, False)
            decimale = punto_e_virgola or not funzione or (altra if virgole is None else virgole)
            fuori.append(f".{pezzi[i + 1][1]}" if decimale else ",")
            if decimale:
                fuori[-2:] = ["".join(fuori[-2:])]
                i += 1
        else:
            fuori.append(t)
        i += 1
    return "".join(fuori)


def in_inglese(formula: str) -> str:
    """«=SOMMA(B2:B10;5)» → «SUM(B2:B10,5)»: i nomi delle funzioni, i punti e virgola e la virgola dei decimali come li vuole il file; le parole fra virgolette restano. Non dice se e' scritta giusta."""
    t = str(formula).strip().replace("\u00a0", " ")
    t = t[1:].lstrip() if t.startswith("=") else t
    if len(t) > 16_384:
        return t
    prima = _tradotta(t, None)
    if "," in t and ";" not in t:   # «ROUND(B2*1,22,2)»: se cosi' le cose non tornano, la virgola era un'altra
        for virgole in (None, True, False):
            letta = _tradotta(t, virgole)
            try:
                _modello(_in_bianco(letta))
                return letta
            except Malscritta:
                continue
    return prima


def da_scrivere(formula: str, anche: frozenset[str] = frozenset()) -> str:
    """La formula come va messa nel file, dopo averla letta tutta. «anche»: le funzioni in piu' di quel file (le macro). Malscritta = il perche', per chi l'ha detta."""
    t = in_inglese(formula) if len(str(formula)) <= 8000 else str(formula)
    if not t or len(t) > 8000:
        raise Malscritta("e' vuota" if not t else "e' troppo lunga")
    for r in riferimenti(t):
        if "#REF!" in str(r) or "[" in r.dove:
            raise Malscritta(f"«{r.dove}…» sta in un altro file" if "[" in r.dove else "guarda una casella che non esiste")
    m = _modello(_in_bianco(t))
    for f in sorted(m.funzioni):
        if f in _SOLO_EXCEL:
            raise Malscritta(f"{f} riempie tante caselle insieme: quella va scritta in Excel")
        if f not in CONOSCIUTE and f not in anche:
            raise Malscritta(f"la funzione {f} in Excel non c'e'")

    def con_davanti(x: re.Match) -> str:
        nome = "" if x["dove"] or not x["fun"] else x["fun"].upper()
        return "_xlfn." + nome if nome in _NUOVE else nome if nome in CONOSCIUTE else x[0]
    return _PEZZO.sub(con_davanti, t)


# ------------------------------------------------------------------ leggere una formula: diventa una funzione da chiamare

class _Modello:
    """Una formula letta, coi riferimenti lasciati in bianco. «calcola(q)» da' il risultato; «q» sa le caselle e quali riferimenti ci vanno."""
    __slots__ = ("calcola", "funzioni", "nomi", "tabelle")

    def __init__(self, calcola, funzioni, nomi, tabelle):
        self.calcola, self.funzioni, self.nomi, self.tabelle = calcola, funzioni, nomi, tabelle


def _non_so(_q):
    raise NonSo


_FORZA = {"=": 1, "<": 1, ">": 1, "<=": 1, ">=": 1, "<>": 1, "&": 2, "+": 3, "-": 3, "*": 4, "/": 4, "^": 5}
_PROFONDA = 100   # quante parentesi una dentro l'altra (Excel ne vuole al massimo 64)


class _Lettore:
    def __init__(self, chiave: str):
        self.pezzi, dove = [], 0
        for m in _PEZZO.finditer(chiave):
            if m.start() != dove:
                break
            self.pezzi.append(("nome" if m.lastgroup == "rif" else m.lastgroup, m[0], m["dove"] or ""))
            dove = m.end()
        if dove != len(chiave):
            raise Malscritta(f"non si capisce «{chiave[dove:dove + 12].replace('§', '…')}»")
        self._spazi()
        self.i, self.quanti, self.dentro = 0, 0, 0
        self.funzioni, self.nomi, self.tabelle = set(), [], []

    def _spazi(self) -> None:
        """Uno spazio fra due zone e' «quello che hanno in comune»; tutti gli altri non contano."""
        buoni = []
        for i, p in enumerate(self.pezzi):
            if p[0] != "spazio":
                buoni.append(p)
            elif buoni and i + 1 < len(self.pezzi) and (buoni[-1][0] in ("posto", "nome", "tab") or buoni[-1][1] == ")") and (self.pezzi[i + 1][0] in ("posto", "nome", "tab", "fun") or self.pezzi[i + 1][1] == "("):
                buoni.append(("segno", " ", ""))
        self.pezzi = [*buoni, ("fine", "", "")]

    def tutto(self) -> _Modello:
        f = self.espressione(0)
        if self.pezzi[self.i][0] != "fine":
            raise Malscritta(f"dopo «{self.pezzi[self.i - 1][1].replace('§', '…')}» non ci si aspetta «{self.pezzi[self.i][1].replace('§', '…')}»")
        return _Modello(f, frozenset(self.funzioni), tuple(self.nomi), tuple(self.tabelle))

    def espressione(self, forza: int):
        self.dentro += 1
        if self.dentro > _PROFONDA:
            raise Malscritta("ha troppe parentesi una dentro l'altra")
        f = self.primo()
        while True:
            tipo, t, _d = self.pezzi[self.i]
            if tipo != "segno":
                break
            if t in (":", " "):   # A1:INDICE(…), o due zone che si incrociano
                self.i += 1
                self.primo()
                f = _non_so
            elif t == "%":
                self.i += 1
                f = _percento(f)
            elif t == "#":
                raise Malscritta("il segno # dopo una casella si scrive solo in Excel")
            elif (sua := _FORZA.get(t)) and sua > forza:
                self.i += 1
                f = _operazione(t, f, self.espressione(sua))
            else:
                break
        self.dentro -= 1
        return f

    def primo(self):
        tipo, t, dove = self.pezzi[self.i]
        self.i += 1
        if tipo == "posto":
            k = self.quanti
            self.quanti += 1
            return lambda q: q.rr[k]
        if tipo == "num":
            n = float(t)
            if not math.isfinite(n):
                raise Malscritta(f"{t} e' un numero troppo grande")
            return lambda q: n
        if tipo == "testo":
            s = t[1:-1].replace('""', '"')
            return lambda q: s
        if tipo == "sbaglio":
            e = Sbaglio(t)
            return lambda q: e
        if tipo == "fun":
            return self.funzione(t, dove)
        if tipo == "tab":
            self.tabelle.append(t)
            return lambda q: q.tabella(t)
        if tipo == "nome":
            if not dove and t.upper() in ("TRUE", "FALSE"):
                b = t.upper() == "TRUE"
                return lambda q: b
            self.nomi.append((dove, t))
            return lambda q: q.nome(dove, t)
        if t == "(":
            f = self.espressione(0)
            while self.pezzi[self.i][1] == "," and self.pezzi[self.i][0] == "segno":   # (A1:A3,C1:C3): due zone insieme
                self.i += 1
                self.espressione(0)
                f = _non_so
            self.chiusa()
            return f
        if t == "-":
            return _meno(self._stretto())
        if t == "+":
            return self._stretto()
        if t == "{":
            return self.lista()
        if t == "@":
            raise Malscritta("il segno @ si scrive solo dentro alle parentesi quadre")
        raise Malscritta("finisce a meta'" if tipo == "fine" else f"«{t}» e' nel posto sbagliato")

    def _stretto(self):
        """Quello che viene dopo un meno davanti: in Excel lega piu' dell'elevamento a potenza, e -2^2 fa 4."""
        f = self.primo()
        while self.pezzi[self.i][1] in (":", " ", "%") and self.pezzi[self.i][0] == "segno":
            t = self.pezzi[self.i][1]
            self.i += 1
            if t == "%":
                f = _percento(f)
            else:
                self.primo()
                f = _non_so
        return f

    def chiusa(self) -> None:
        if self.pezzi[self.i][1] != ")" or self.pezzi[self.i][0] != "segno":
            raise Malscritta("manca una parentesi chiusa" if self.pezzi[self.i][0] == "fine" else f"«{self.pezzi[self.i][1].replace('§', '…')}» e' nel posto sbagliato")
        self.i += 1

    def funzione(self, t: str, dove: str):
        nome = t.upper().replace("_XLFN.", "").replace("_XLWS.", "")
        self.funzioni.add(nome)
        self.i += 1   # la parentesi
        dentro = []
        if self.pezzi[self.i][1] == ")" and self.pezzi[self.i][0] == "segno":
            self.i += 1
        else:
            while True:
                tipo, x, _d = self.pezzi[self.i]
                dentro.append(None if tipo == "segno" and x in (",", ")") else self.espressione(0))
                if self.pezzi[self.i][1] == "," and self.pezzi[self.i][0] == "segno":
                    self.i += 1
                    continue
                self.chiusa()
                break
        minimo, massimo = _QUANTE.get(nome, (0, 255))
        if not minimo <= len(dentro) <= massimo and not dove:
            raise Malscritta(f"{nome} vuole {minimo if minimo == massimo else f'da {minimo} a {massimo}' if massimo < 255 else f'almeno {minimo}'} valori, e ne ha {len(dentro)}")
        if dove or nome not in _FUNZIONI:
            return _non_so
        return _FUNZIONI[nome](dentro)

    def lista(self):
        righe, riga, segno = [], [], 1
        while True:
            tipo, t, _d = self.pezzi[self.i]
            self.i += 1
            if t in "+-" and tipo == "segno":
                segno = -1 if t == "-" else 1
                continue
            if tipo not in ("num", "testo", "nome", "sbaglio") or tipo == "nome" and t.upper() not in ("TRUE", "FALSE"):
                raise Malscritta("fra parentesi graffe vanno solo numeri e parole")
            riga.append(segno * float(t) if tipo == "num" else t[1:-1].replace('""', '"') if tipo == "testo" else Sbaglio(t) if tipo == "sbaglio" else t.upper() == "TRUE")
            segno, (tipo, t, _d) = 1, self.pezzi[self.i]
            self.i += 1
            if t == ",":
                continue
            righe.append(riga)
            riga = []
            if t == "}":
                break
            if t != ";":
                raise Malscritta("le parentesi graffe non si chiudono")
        if len({len(r) for r in righe}) > 1:
            raise Malscritta("fra parentesi graffe le righe sono di lunghezza diversa")
        return lambda q: [list(r) for r in righe]


@lru_cache(maxsize=4096)
def _modello(chiave: str) -> _Modello:
    return _Lettore(chiave).tutto()


def _in_bianco(formula: str, zone: list | None = None) -> str:
    """La formula coi riferimenti tolti: quelli vanno in «zone»."""
    def uno(m: re.Match) -> str:
        if m["rif"] is None:
            return m[0]
        r = Rif(m["dove"] or "", m["rif"])
        if r.c2 > COLONNE:
            return m[0]
        if zone is not None:
            zone.append(r)
        return "§"
    return _CON_RIF.sub(uno, formula)


def leggi(formula: str) -> tuple[_Modello, list[Rif]]:
    """(il modello, i riferimenti che ci vanno dentro). Malscritta se non si capisce."""
    zone: list[Rif] = []
    return _modello(_in_bianco(_non_infinita(formula), zone)), zone


# ------------------------------------------------------------------ i valori: numeri, testi, vero/falso, niente (None), errori; una zona e' (foglio, c1, r1, c2, r2), una lista di righe e' una tabella di valori

class _Conto:
    """Quello che serve mentre si calcola una formula: chi sa i valori («amb»), i suoi riferimenti, in che casella sta."""
    __slots__ = ("amb", "rr", "foglio", "colonna", "riga", "insieme", "giri")

    def __init__(self, amb, rr, foglio, colonna_, riga):
        self.amb, self.rr, self.foglio, self.colonna, self.riga, self.insieme, self.giri = amb, rr, foglio, colonna_, riga, False, 0

    def nome(self, dove: str, nome: str):
        """Un nome dato a una zona o a un conto (Formule, Gestione nomi)."""
        testo = self.amb.nome(nome, nome_del_foglio(dove) if dove else self.foglio)
        if testo is None or self.giri > 20:
            raise NonSo
        m, zone = leggi(testo)
        q = _Conto(self.amb, _zone(zone, self.foglio), self.foglio, self.colonna, self.riga)
        q.giri, q.insieme = self.giri + 1, self.insieme
        if any(not (r.fc1 and r.fr1 and r.fc2 and r.fr2) for r in zone):
            raise NonSo   # un nome senza $ dipende da chi lo guarda
        return m.calcola(q)

    def tabella(self, testo: str):
        zona = self.amb.tabella(testo, self.foglio, self.colonna, self.riga)
        if zona is None:
            raise NonSo
        return zona


def _zone(rr: list[Rif], qui: str) -> list[tuple | None]:
    fuori = []
    for r in rr:
        foglio = r.foglio(qui)
        fuori.append((foglio, min(r.c1, r.c2), min(r.r1, r.r2), max(r.c1, r.c2), max(r.r1, r.r2)) if foglio or not r.dove else ("\0",))   # «\0»: piu' fogli insieme, o un altro file
    return fuori


def _uno(x, q):
    """Un valore solo: da una zona di una casella il suo valore. Un errore si propaga."""
    if type(x) is tuple:
        if len(x) == 1 or x[1] != x[3] or x[2] != x[4]:
            raise NonSo
        x = q.amb.valore(x[0], x[1], x[2])
    elif type(x) is list:
        raise NonSo
    if type(x) is Sbaglio:
        raise _Salta(x)
    return x


def _num(x) -> float:
    t = type(x)
    if t is float or t is int:
        return x
    if x is None:
        return 0
    if t is bool:
        return int(x)
    if t is Sbaglio:
        raise _Salta(x)
    if re.fullmatch(r"\s*[+-]?\d{1,15}\s*", x):
        return int(x)
    if any(c.isdigit() for c in x):
        raise NonSo   # «5,5» e' un numero in Italia e un errore altrove; «3/4» e' una data
    raise _Salta(VALORE)


def _parola(x) -> str:
    """Un valore dentro a una frase."""
    if x is None:
        return ""
    if type(x) is str:
        return x
    if type(x) is not bool and x == int(x) and abs(x) < 1e15:
        return str(int(x))
    raise NonSo   # 1,5 o 1.5, VERO o TRUE: dipende dalla lingua di Excel


def _vero(x) -> bool:
    if type(x) is str:
        if x.strip().upper() in ("TRUE", "FALSE", "VERO", "FALSO") or any(c.isdigit() for c in x):
            raise NonSo
        raise _Salta(VALORE)
    return bool(x)


def tondo(x: float) -> float:
    """Con 15 cifre, come le tiene Excel: 0,1+0,2 fa 0,3."""
    return float(f"{x:.15g}")


def _buono(x: float) -> float:
    if x != x or x in (math.inf, -math.inf):
        raise _Salta(NUM)
    return x


def _somma_due(a: float, b: float) -> float:
    r = a + b
    return 0.0 if r and abs(r) < 1e-15 * max(abs(a), abs(b)) * 4 else r   # 1-0,9-0,1: Excel scrive zero


def _dividi(a: float, b: float) -> float:
    if b == 0:
        raise _Salta(DIVISO)
    return a / b


def _potenza(a: float, b: float) -> float:
    if a == 0 and b <= 0:
        raise _Salta(NUM if b == 0 else DIVISO)
    try:
        r = float(a) ** b
    except (OverflowError, ValueError) as exc:
        raise _Salta(NUM) from exc
    if type(r) is complex:
        raise _Salta(NUM)
    return r


def _ordine(a, b) -> int:
    """-1, 0, 1. In Excel ogni numero viene prima di ogni testo, e ogni testo prima di VERO e FALSO; una casella vuota vale zero, o niente, o FALSO."""
    if a is None:
        a = b if b is None else "" if type(b) is str else False if type(b) is bool else 0
    if b is None:
        b = "" if type(a) is str else False if type(a) is bool else 0
    ta, tb = (2 if type(x) is bool else 1 if type(x) is str else 0 for x in (a, b))
    if ta != tb:
        return -1 if ta < tb else 1
    if ta == 1:
        a, b = a.lower(), b.lower()
        if a == b:
            return 0
        if not (re.fullmatch(r"[a-z0-9 ]*", a) and re.fullmatch(r"[a-z0-9 ]*", b)):
            return 2   # diversi; quale venga prima dipende dalla lingua
        return -1 if a < b else 1
    if ta == 0:
        a, b = tondo(a), tondo(b)
    return (a > b) - (a < b)


def _prima_o_dopo(a, b) -> int:
    o = _ordine(a, b)
    if o == 2:
        raise NonSo
    return o


def _insieme(f, q, *xx):
    """«f» su valori soli, o (dentro a MATR.SOMMA.PRODOTTO) casella per casella su zone della stessa misura."""
    if q.insieme and any(type(x) is list or type(x) is tuple and (len(x) == 1 or x[1] != x[3] or x[2] != x[4]) for x in xx):
        tavole = _tavole(q, xx)
        righe, colonne = max(len(t) for t in tavole), max(len(t[0]) for t in tavole)
        if any(len(t) not in (1, righe) or len(t[0]) not in (1, colonne) for t in tavole):
            raise _Salta(NON_DISP)
        _tempo(q)
        return [[f(*(_sano(t[i if len(t) > 1 else 0][j if len(t[0]) > 1 else 0]) for t in tavole)) for j in range(colonne)] for i in range(righe)]
    return f(*(_uno(x, q) for x in xx))


def _sano(x):
    if type(x) is Sbaglio:
        raise _Salta(x)
    return x


def _tavole(q, xx) -> list[list[list]]:
    """Le zone come righe di valori. Una colonna intera si ferma dove finiscono i dati, per tutte allo stesso punto."""
    zone = [x for x in xx if type(x) is tuple]
    if any(len(z) == 1 for z in zone):
        raise NonSo
    alte = [min(z[4] - z[2] + 1, max(1, q.amb.fine(z[0])[1] - z[2] + 1)) for z in zone]
    fuori = []
    for x in xx:
        if type(x) is tuple:
            alta, larga = min(x[4] - x[2] + 1, max(alte)), x[3] - x[1] + 1
            if alta * larga > 1_500_000:
                raise NonSo
            t = [[None] * larga for _ in range(alta)]
            for r, c, v in q.amb.zona(x[0], x[1], x[2], x[3], x[2] + alta - 1):
                t[r - x[2]][c - x[1]] = v
            fuori.append(t)
        else:
            fuori.append(x if type(x) is list else [[x]])
    return fuori


def _tempo(q) -> None:
    if q.amb.scadenza and time.monotonic() > q.amb.scadenza:
        raise NonSo


def _operazione(segno: str, a, b):
    conto = {"+": lambda x, y: _buono(_somma_due(_num(x), _num(y))), "-": lambda x, y: _buono(_somma_due(_num(x), -_num(y))), "*": lambda x, y: _buono(_num(x) * _num(y)), "/": lambda x, y: _dividi(_num(x), _num(y)),
             "^": lambda x, y: _potenza(_num(x), _num(y)), "&": lambda x, y: _parola(x) + _parola(y), "=": lambda x, y: _ordine(x, y) == 0, "<>": lambda x, y: _ordine(x, y) != 0,
             "<": lambda x, y: _prima_o_dopo(x, y) < 0, ">": lambda x, y: _prima_o_dopo(x, y) > 0, "<=": lambda x, y: _prima_o_dopo(x, y) <= 0, ">=": lambda x, y: _prima_o_dopo(x, y) >= 0}[segno]
    return lambda q: _insieme(conto, q, a(q), b(q))


def _meno(a):
    return lambda q: _insieme(lambda x: 0 - _num(x), q, a(q))


def _percento(a):
    return lambda q: _insieme(lambda x: _num(x) / 100, q, a(q))


# ------------------------------------------------------------------ le funzioni

def _numeri(q, dentro):
    """I numeri di SOMMA, MEDIA, MAX…: da una zona solo i numeri veri; un valore scritto dentro alla formula conta anche se e' un testo che si legge come numero."""
    for a in dentro:
        x = 0 if a is None else a(q)
        if type(x) is tuple:
            if len(x) == 1:
                raise NonSo
            for _r, _c, v in q.amb.zona(*x):
                t = type(v)
                if t is float or t is int:
                    yield v
                elif t is Sbaglio:
                    raise _Salta(v)
        elif type(x) is list:
            for riga in x:
                for v in riga:
                    if type(_sano(v)) in (float, int):
                        yield v
        else:
            yield _num(x)


def _tutti(q, dentro):
    """Ogni valore, anche i testi: (valore, sta in una zona?)."""
    for a in dentro:
        x = None if a is None else a(q)
        if type(x) is tuple:
            if len(x) == 1:
                raise NonSo
            for _r, _c, v in q.amb.zona(*x):
                yield v, True
        elif type(x) is list:
            for riga in x:
                for v in riga:
                    yield v, True
        else:
            yield x, False


def _somma(nn) -> float:
    return _buono(math.fsum(nn))


def _media(nn) -> float:
    nn = list(nn)
    return _dividi(math.fsum(nn), len(nn))


def _prodotto(nn) -> float:
    r, qualcuno = 1.0, False
    for n in nn:
        r, qualcuno = r * n, True
    return _buono(r) if qualcuno else 0


def _scarto(campione: bool, radice: bool):
    def conto(nn) -> float:
        nn = list(nn)
        if len(nn) <= campione:
            raise _Salta(DIVISO)
        m = math.fsum(nn) / len(nn)
        v = math.fsum((n - m) ** 2 for n in nn) / (len(nn) - campione)
        return math.sqrt(v) if radice else v
    return conto


def _di_numeri(conto):
    return lambda dentro: lambda q: conto(_numeri(q, dentro))


def _conta(q, dentro) -> int:
    return sum(1 for v, in_zona in _tutti(q, dentro) if type(v) in (float, int) or not in_zona and (type(v) is bool or v is None or type(v) is str and _come_numero(v)))


def _come_numero(v: str) -> bool:
    try:
        _num(v)
        return True
    except _Salta:
        return False


def _conta_piene(q, dentro) -> int:
    return sum(1 for v, in_zona in _tutti(q, dentro) if v is not None or not in_zona)


def _zona_di(a, q) -> tuple:
    x = a(q) if a else None
    if type(x) is not tuple or len(x) == 1:
        raise NonSo
    return x


def _conta_vuote(dentro):
    def conto(q) -> int:
        z = _zona_di(dentro[0], q)
        return (z[3] - z[1] + 1) * (z[4] - z[2] + 1) - sum(1 for _r, _c, v in q.amb.zona(*z) if not (type(v) is str and v == ""))
    return conto


_PARZIALI = {1: _media, 2: lambda nn: sum(1 for _ in nn), 4: lambda nn: max(nn, default=0), 5: lambda nn: min(nn, default=0), 6: _prodotto, 7: _scarto(True, True), 8: _scarto(False, True), 9: _somma, 10: _scarto(True, False), 11: _scarto(False, False)}


def _subtotale(dentro):
    """SUBTOTALE(9;…): salta gli altri subtotali e le righe nascoste da un filtro; da 101 a 111 anche quelle nascoste a mano."""
    def conto(q):
        quale = int(_num(_uno(dentro[0](q), q))) if dentro[0] else 0
        if quale % 100 not in range(1, 12) or not 0 < quale < 112:
            raise _Salta(VALORE)
        valori = []
        for a in dentro[1:]:
            foglio, *z = _zona_di(a, q)
            nascoste = q.amb.nascoste(foglio)
            for r, c, v in q.amb.zona(foglio, *z):
                if nascoste and (n := nascoste.get(r)) and (n > 1 or quale > 100) or q.amb.subtotale(foglio, c, r):
                    continue
                if quale % 100 == 3 or type(v) in (float, int):
                    valori.append(v)
                elif type(v) is Sbaglio and quale % 100 != 2:
                    raise _Salta(v)
        return len(valori) if quale % 100 == 3 else _PARZIALI[quale % 100](valori)
    return conto


def _arrotonda(come):
    def conto(x, cifre) -> float:
        n, k = Decimal(repr(tondo(_num(x)))), int(_num(cifre))
        if abs(k) > 30:
            return float(n) if k > 0 else 0.0
        return float(n.quantize(Decimal(1).scaleb(-k), rounding=come))
    return conto


def _intero(x) -> int:
    n = _num(x)
    if n != int(n) and tondo(n) == int(tondo(n)):
        raise NonSo   # 7,999999999999999 o 8? dipende da quanti decimali tiene chi calcola
    return math.floor(n)


def _resto(a, b) -> float:
    a, b = _num(a), _num(b)
    if b == 0:
        raise _Salta(DIVISO)
    if a == int(a) and b == int(b):
        return a - b * (a // b)
    return _somma_due(a, -b * _intero(a / b))


def _semplice(conto, *se_manca):
    """Una funzione di valori soli. «se_manca»: che cosa vale l'ultimo se non e' scritto (SINISTRA(A1) e' SINISTRA(A1;1))."""
    def fatta(dentro):
        manca = se_manca if len(dentro) == 1 else ()
        return lambda q: _insieme(conto, q, *(None if a is None else a(q) for a in dentro), *manca)
    return fatta


def _se(dentro):
    def conto(q):
        scelta = 1 if _vero(_uno(dentro[0](q), q) if dentro[0] else None) else 2
        if scelta >= len(dentro):
            return False
        return 0 if dentro[scelta] is None else dentro[scelta](q)
    return conto


def _se_errore(dentro):
    def conto(q):
        try:
            x = dentro[0](q) if dentro[0] else None
            return _uno(x, q)
        except _Salta:
            return dentro[1](q) if dentro[1] else 0
    return conto


def _logica(tutti: bool):
    def fatta(dentro):
        def conto(q):
            visti = [bool(_sano(v)) if in_zona else _vero(_sano(v)) for v, in_zona in _tutti(q, dentro) if not (in_zona and (v is None or type(v) is str))]
            if not visti:
                raise _Salta(VALORE)
            return all(visti) if tutti else any(visti)
        return conto
    return fatta


def _con_jolly(t: str):
    """«Conad*», «M?rio»: la prova da fare su un testo. None = non ci sono jolly. I pezzi fra un asterisco e l'altro si cercano uno dopo l'altro: anche in un testo lunghissimo finisce subito."""
    if not any(c in t for c in "*?~"):
        return None
    pezzi, ultimo, i = [""], 0, 0
    while i < len(t):
        c, ultimo = t[i], ultimo + 1
        if c == "~" and i + 1 < len(t) and t[i + 1] in "*?~":
            i += 1
            pezzi[-1] += re.escape(t[i])
        elif c == "*":
            pezzi.append("")
            ultimo = 0
        else:
            pezzi[-1] += "." if c == "?" else re.escape(c)
        i += 1
    rr = [re.compile(x, re.S) for x in pezzi]

    def va(s: str) -> bool:
        if len(rr) == 1:
            return rr[0].fullmatch(s) is not None
        m, fine = rr[0].match(s), len(s) - ultimo   # «ultimo»: quante lettere vuole il pezzo dopo l'ultimo asterisco
        if not m or m.end() > fine:
            return False
        dove = m.end()
        for r in rr[1:-1]:
            m = r.search(s, dove, fine)
            if not m:
                return False
            dove = m.end()
        return dove <= fine and rr[-1].fullmatch(s, fine) is not None
    return va


def _criterio(x):
    """Che cosa vuole CONTA.SE: «>100», «Conad», «<>», «*spesa*», o un valore. Torna una funzione da provare su ogni casella (None = vuota)."""
    if x is None:
        x = 0   # una casella vuota come criterio vale zero
    if type(x) is bool:
        return lambda v: v is x
    if type(x) is str:
        m = re.match(r"(<>|<=|>=|=|<|>)?(.*)", x, re.S)
        segno, resto = m[1] or "", m[2]
        if re.fullmatch(r"-?\d{1,15}", resto):
            x = int(resto)
        elif not resto:
            if segno in ("", "="):
                return (lambda v: v is None or v == "" and type(v) is str) if not segno else lambda v: v is None
            if segno == "<>":
                return lambda v: v is not None
            raise NonSo
        elif _forse_numero(resto.strip()) or resto.strip().upper() in ("TRUE", "FALSE", "VERO", "FALSO") or resto.startswith("#"):
            raise NonSo   # una data, un prezzo, un decimale: come si legge dipende dalla lingua di Excel
        elif segno in ("", "=", "<>"):
            cerca, jolly = resto.lower(), _con_jolly(resto.lower())
            uguale = (lambda v: type(v) is str and jolly(v.lower())) if jolly else lambda v: type(v) is str and v.lower() == cerca
            return uguale if segno != "<>" else lambda v: not uguale(v)
        else:
            raise NonSo
    else:
        segno = ""
    n = tondo(x)
    scritto = str(int(n)) if n == int(n) and abs(n) < 1e15 else ""

    def stesso(v) -> bool:
        return type(v) in (float, int) and tondo(v) == n or type(v) is str and v.strip() == scritto != ""
    if segno in ("", "="):
        return stesso
    if segno == "<>":
        return lambda v: not stesso(v)
    prova = {"<": lambda v: v < n, ">": lambda v: v > n, "<=": lambda v: v <= n, ">=": lambda v: v >= n}[segno]
    return lambda v: type(v) in (float, int) and prova(tondo(v))


def _forse_numero(t: str) -> bool:
    """«45,90», «25/12/2026», «3 gen», «10%»: Excel ci legge un numero o una data, e quale dipende dalla sua lingua. «Camera 2» e «Conad» no."""
    return any(c.isdigit() for c in t) and re.fullmatch(r"[\d\s.,/:€$£¥%+()'-]*+(?:[^\W\d_]{3,10}+[\s.,/-]{0,3}\d{0,4}|e[+-]?\d{1,3}|[ap]m)?", t, re.I) is not None


def _criteri(q, dentro) -> list[tuple[tuple, object]]:
    if len(dentro) % 2:
        raise _Salta(VALORE)
    return [(_zona_di(dentro[i], q), _criterio(_uno(dentro[i + 1](q), q) if dentro[i + 1] else None)) for i in range(0, len(dentro), 2)]


def _che_vanno(q, somma: tuple, criteri):
    """I valori della zona «somma» nelle righe dove vanno bene tutti i criteri."""
    alta, larga = somma[4] - somma[2], somma[3] - somma[1]
    if any(z[4] - z[2] != alta or z[3] - z[1] != larga for z, _c in criteri):
        raise _Salta(VALORE)
    piene = [{(r - z[2], c - z[1]): v for r, c, v in q.amb.zona(*z)} for z, _c in criteri]
    for r, c, v in q.amb.zona(*somma):
        if all(prova(p.get((r - somma[2], c - somma[1]))) for p, (_z, prova) in zip(piene, criteri)):
            if type(v) in (float, int):
                yield v
            elif type(v) is Sbaglio:
                raise _Salta(v)


def _stessa_misura(z: tuple, come: tuple) -> tuple:
    """SOMMA.SE prende dalla zona da sommare solo l'angolo in alto a sinistra: la misura e' quella dell'altra."""
    return (z[0], z[1], z[2], min(COLONNE, z[1] + come[3] - come[1]), min(RIGHE, z[2] + come[4] - come[2]))


def _se_uno(conto):
    """SOMMA.SE e MEDIA.SE: zona, criterio, e se c'e' la zona da sommare."""
    def fatta(dentro):
        def calcola_(q):
            criteri = _criteri(q, dentro[:2])
            zona = criteri[0][0]
            return conto(_che_vanno(q, _stessa_misura(_zona_di(dentro[2], q), zona) if len(dentro) > 2 else zona, criteri))
        return calcola_
    return fatta


def _somma_piu_se(dentro):
    return lambda q: _somma(_che_vanno(q, _zona_di(dentro[0], q), _criteri(q, dentro[1:])))


def _conta_se(dentro):
    def conto(q) -> int:
        criteri = _criteri(q, dentro)
        prima = criteri[0][0]
        if any(z[4] - z[2] != prima[4] - prima[2] or z[3] - z[1] != prima[3] - prima[1] for z, _c in criteri):
            raise _Salta(VALORE)
        piene = [{(r - z[2], c - z[1]): v for r, c, v in q.amb.zona(*z)} for z, _c in criteri]
        posti = set().union(*piene)
        vanno = sum(1 for k in posti if all(prova(p.get(k)) for p, (_z, prova) in zip(piene, criteri)))
        if all(prova(None) for _z, prova in criteri):   # anche le caselle vuote dappertutto
            vanno += (prima[4] - prima[2] + 1) * (prima[3] - prima[1] + 1) - len(posti)
        return vanno
    return conto


def _somma_prodotti(dentro):
    def conto(q) -> float:
        prima, q.insieme = q.insieme, True
        try:
            tavole = _tavole(q, [None if a is None else a(q) for a in dentro])
        finally:
            q.insieme = prima
        if any(len(t) != len(tavole[0]) or len(t[0]) != len(tavole[0][0]) for t in tavole):
            raise _Salta(VALORE)
        _tempo(q)
        fuori = []
        for righe in zip(*tavole):
            for vv in zip(*righe):
                p = 1.0
                for v in vv:
                    p *= v if type(_sano(v)) in (float, int) else 0
                fuori.append(p)
        return _somma(fuori)
    return conto


def _trova(q, x, zona: tuple, in_riga: bool, quale: int) -> int | None:
    """Il posto (da 0) di «x» in una colonna o in una riga: quale=0 proprio quello; 1 l'ultimo che non lo supera, coi valori in ordine crescente; -1 il contrario. None = non c'e'."""
    if x is None:
        x = 0
    jolly = _con_jolly(x.lower()) if type(x) is str and quale == 0 else None
    visti, tipo = [], 1 if type(x) is str else 2 if type(x) is bool else 0
    for r, c, v in q.amb.zona(*zona):
        k = c - zona[1] if in_riga else r - zona[2]
        if type(v) is Sbaglio or v is None:
            continue
        suo = 1 if type(v) is str else 2 if type(v) is bool else 0
        if quale == 0:
            if jolly(v.lower()) if jolly and suo == 1 else suo == tipo and _ordine(v, x) == 0:
                return k
        elif suo == tipo:
            visti.append((k, v))
    if quale == 0:
        return None
    if tipo:
        raise NonSo   # le parole in ordine: l'ordine dipende dalla lingua
    nn = [tondo(v) * quale for _k, v in visti]
    if any(a > b for a, b in zip(nn, nn[1:])):
        raise NonSo   # non e' in ordine: Excel da' un risultato a caso
    x = tondo(x) * quale
    return next((k for (k, _v), n in zip(reversed(visti), reversed(nn)) if n <= x), None)


def _cerca_vert(dentro):
    def conto(q):
        x, z, quale = _uno(dentro[0](q), q) if dentro[0] else None, _zona_di(dentro[1], q), int(_num(_uno(dentro[2](q), q))) if dentro[2] else 0
        esatto = len(dentro) > 3 and not (dentro[3] and _vero(_uno(dentro[3](q), q)))
        if quale < 1:
            raise _Salta(VALORE)
        if quale > z[3] - z[1] + 1:
            raise _Salta(RIF)
        k = _trova(q, x, (z[0], z[1], z[2], z[1], z[4]), False, 0 if esatto else 1)
        if k is None:
            raise _Salta(NON_DISP)
        return (z[0], z[1] + quale - 1, z[2] + k, z[1] + quale - 1, z[2] + k)
    return conto


def _confronta(dentro):
    def conto(q) -> int:
        x, z = _uno(dentro[0](q), q) if dentro[0] else None, _zona_di(dentro[1], q)
        quale = 1 if len(dentro) < 3 else 0 if dentro[2] is None else _num(_uno(dentro[2](q), q))
        if z[1] != z[3] and z[2] != z[4]:
            raise _Salta(NON_DISP)
        k = _trova(q, x, z, z[2] == z[4] and z[1] != z[3], (quale > 0) - (quale < 0))
        if k is None:
            raise _Salta(NON_DISP)
        return k + 1
    return conto


def _indice(dentro):
    def conto(q):
        z = _zona_di(dentro[0], q)
        if len(dentro) > 3:
            raise NonSo
        righe, colonne = z[4] - z[2] + 1, z[3] - z[1] + 1
        quali = [int(_num(_uno(a(q), q))) if a else 0 for a in dentro[1:]]
        if len(quali) == 1 and righe > 1 and colonne > 1:
            raise NonSo
        r, c = quali if len(quali) == 2 else (1, quali[0]) if righe == 1 and colonne > 1 else (quali[0], 1)
        if r < 0 or c < 0:
            raise _Salta(VALORE)
        if r > righe or c > colonne:
            raise _Salta(RIF)
        return (z[0], z[1] + c - 1 if c else z[1], z[2] + r - 1 if r else z[2], z[1] + c - 1 if c else z[3], z[2] + r - 1 if r else z[4])
    return conto


def _unisci(dentro):
    def conto(q) -> str:
        t = "".join(_parola(_sano(v)) for v, _z in _tutti(q, dentro))
        if len(t) > 32_767:
            raise _Salta(VALORE)
        return t
    return conto


def _concatena(dentro):
    return lambda q: "".join(_parola(_uno(a(q), q)) if a else "" for a in dentro)


def _lettere(x) -> str:
    t = _parola(x)
    if any(ord(c) > 0xFFFF for c in t):
        raise NonSo   # una faccina per Excel sono due lettere
    return t


def _sinistra(t, n) -> str:
    if _num(n) < 0:
        raise _Salta(VALORE)
    return _lettere(t)[:int(_num(n))]


def _destra(t, n) -> str:
    if _num(n) < 0:
        raise _Salta(VALORE)
    t, n = _lettere(t), int(_num(n))
    return t[-n:] if n else ""


def _estrai(t, da, n) -> str:
    if _num(da) < 1 or _num(n) < 0:
        raise _Salta(VALORE)
    da = int(_num(da)) - 1
    return _lettere(t)[da:da + int(_num(n))]


def _maiuscole(come):
    def conto(t) -> str:
        t = _parola(t)
        fatto = come(t)
        if len(fatto) != len(t):
            raise NonSo   # «ß» diventa «SS» per Python, non per Excel
        return fatto
    return conto


def _data(anno, mese, giorno):
    def conto(q):
        a, m, g = (int(_num(_uno(x(q), q))) if x else 0 for x in (anno, mese, giorno))
        a += 1900 if 0 <= a < 1900 else 0
        if not 0 <= a <= 9999 or abs(m) > 120_000 or abs(g) > 4_000_000:
            raise _Salta(NUM)
        a, m = a + (m - 1) // 12, (m - 1) % 12 + 1
        if not 1900 <= a <= 9999:
            raise _Salta(NUM)
        n = in_numero(datetime.date(a, m, 1), q.amb.dal_1904) + g - 1
        if n < 0:
            raise _Salta(NUM)
        if n <= 60 and not q.amb.dal_1904:
            raise NonSo   # Excel crede che ci sia stato il 29 febbraio 1900
        return n
    return conto


def in_numero(g: datetime.date, dal_1904: bool = False) -> int:
    """Una data come la tiene Excel: i giorni passati dal 1900 (o dal 1904 nei file nati su un vecchio Mac)."""
    if dal_1904:
        return (g - datetime.date(1904, 1, 1)).days
    n = (g - datetime.date(1899, 12, 30)).days
    return n if n > 60 else n - 1


def in_data(n: float, dal_1904: bool = False) -> datetime.date | None:
    """Il contrario. None = non e' una data (o e' il 29 febbraio 1900, che non c'e' mai stato)."""
    giorni = math.floor(n)
    if giorni < (0 if dal_1904 else 1) or giorni > 2_958_465 or giorni == 60 and not dal_1904:
        return None
    return datetime.date(1904, 1, 1) + datetime.timedelta(giorni) if dal_1904 else datetime.date(1899, 12, 30) + datetime.timedelta(giorni + (giorni < 60))


def _pezzo_di_data(quale: int):
    def fatta(dentro):
        def conto(q):
            def uno(x) -> int:
                n = _num(x)
                if n < 0 or n >= 2_958_466:
                    raise _Salta(NUM)
                if n < 1 and not q.amb.dal_1904:
                    return (1900, 1, 0)[quale]   # una casella vuota: per Excel e' il «giorno zero» del 1900
                g = in_data(n, q.amb.dal_1904)
                return (g.year, g.month, g.day)[quale] if g else (1900, 2, 29)[quale]
            return _insieme(uno, q, dentro[0](q) if dentro[0] else None)
        return conto
    return fatta


_arrotonda_a, _arrotonda_su, _arrotonda_giu = _arrotonda(ROUND_HALF_UP), _arrotonda(ROUND_UP), _arrotonda(ROUND_DOWN)
_FUNZIONI = {
    "SUM": _di_numeri(_somma), "AVERAGE": _di_numeri(_media), "MIN": _di_numeri(lambda nn: min(nn, default=0)), "MAX": _di_numeri(lambda nn: max(nn, default=0)), "PRODUCT": _di_numeri(_prodotto),
    "COUNT": lambda dentro: lambda q: _conta(q, dentro), "COUNTA": lambda dentro: lambda q: _conta_piene(q, dentro), "COUNTBLANK": _conta_vuote, "SUBTOTAL": _subtotale,
    "ROUND": _semplice(_arrotonda_a), "ROUNDUP": _semplice(_arrotonda_su), "ROUNDDOWN": _semplice(_arrotonda_giu), "ABS": _semplice(lambda x: abs(_num(x))), "INT": _semplice(_intero), "MOD": _semplice(_resto),
    "IF": _se, "IFERROR": _se_errore, "AND": _logica(True), "OR": _logica(False), "NOT": _semplice(lambda x: not _vero(x)), "TRUE": lambda dentro: lambda q: True, "FALSE": lambda dentro: lambda q: False,
    "SUMIF": _se_uno(_somma), "AVERAGEIF": _se_uno(_media), "SUMIFS": _somma_piu_se, "COUNTIF": _conta_se, "COUNTIFS": _conta_se, "SUMPRODUCT": _somma_prodotti,
    "VLOOKUP": _cerca_vert, "MATCH": _confronta, "INDEX": _indice, "CONCATENATE": _concatena, "CONCAT": _unisci,
    "LEFT": _semplice(_sinistra, 1), "RIGHT": _semplice(_destra, 1), "MID": _semplice(_estrai), "LEN": _semplice(lambda x: len(_lettere(x))), "TRIM": _semplice(lambda x: " ".join(p for p in _parola(x).split(" ") if p)),
    "UPPER": _semplice(_maiuscole(str.upper)), "LOWER": _semplice(_maiuscole(str.lower)), "DATE": lambda dentro: _data(*dentro), "YEAR": _pezzo_di_data(0), "MONTH": _pezzo_di_data(1), "DAY": _pezzo_di_data(2),
}


# ------------------------------------------------------------------ calcolare

class Ambiente:
    """Chi sa i valori delle caselle. Con «valore_di» solo si calcola quasi tutto; foglio.py ne ha uno suo, che sa anche i nomi, le tabelle, le righe nascoste, e scorre solo le caselle piene."""
    dal_1904, scadenza = False, 0.0

    def __init__(self, valore_di=None):
        self.valore_di = valore_di

    def valore(self, foglio: str, colonna_: int, riga: int):
        return self.valore_di(foglio, colonna_, riga)

    def zona(self, foglio: str, c1: int, r1: int, c2: int, r2: int):
        """(riga, colonna, valore) di ogni casella piena, una riga dopo l'altra."""
        if (r2 - r1 + 1) * (c2 - c1 + 1) > 2_000_000:
            raise NonSo
        for r in range(r1, r2 + 1):
            for c in range(c1, c2 + 1):
                if (v := self.valore(foglio, c, r)) is not None:
                    yield r, c, v

    def fine(self, foglio: str) -> tuple[int, int]:
        """L'ultima colonna e l'ultima riga con qualcosa dentro."""
        return COLONNE, RIGHE

    def nome(self, nome: str, foglio: str) -> str | None:
        return None

    def tabella(self, testo: str, foglio: str, colonna_: int, riga: int) -> tuple | None:
        return None

    def nascoste(self, foglio: str) -> dict[int, int]:
        """{riga: 1 = nascosta a mano, 2 = da un filtro}."""
        return {}

    def subtotale(self, foglio: str, colonna_: int, riga: int) -> bool:
        return False


def calcola(formula: str, valore_di, foglio: str, colonna: int = 0, riga: int = 0):   # noqa: A002
    """Il risultato: un numero, un testo, vero o falso, o un Sbaglio («#DIV/0!»). NonSo se non si sa fare di sicuro. valore_di(foglio, colonna, riga) da' il valore di una casella: il nome del
    foglio minuscolo, la colonna come numero (A = 1), None se e' vuota; una data e' il suo numero. «colonna» e «riga»: dove sta la formula, per «[@Importo]»."""
    amb = valore_di if isinstance(valore_di, Ambiente) else Ambiente(valore_di)
    try:
        m, zone = leggi(formula[1:] if formula.startswith("=") else formula)
    except Malscritta as exc:
        raise NonSo from exc
    return risultato(m, zone, amb, foglio.lower(), colonna, riga)


def risultato(m: _Modello, zone: list[Rif], amb: Ambiente, foglio: str, colonna_: int, riga: int):
    q = _Conto(amb, _zone(zone, foglio), foglio, colonna_, riga)
    try:
        x = _uno(m.calcola(q), q)
    except _Salta as exc:
        return exc.errore
    except (RecursionError, OverflowError, ArithmeticError, MemoryError) as exc:
        raise NonSo from exc
    if x is None:
        return 0
    if type(x) is float:
        x = tondo(_finito(x))
        return int(x) if x == int(x) and abs(x) < 1e15 else x
    return x


def _finito(x: float) -> float:
    if not math.isfinite(x):
        raise NonSo
    return x
