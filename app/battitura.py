"""«fammi un sudocu», «qunati giorni mancano a natale», «sveglia ore 7 dmn»: la frase coi tasti giusti (1/1/2027).

Serve solo ai riconoscitori senza AI, e solo quando la frase com'e' non dice niente a nessuno: l'AI e l'utente vedono sempre quella vera. Si corregge una lettera per parola, verso un elenco corto
di parole chiave, e mai una parola che in italiano esiste («foglia» non diventa «foglio»)."""
from __future__ import annotations

import re

_CHIAVI = frozenset("""sudoku cruciverba quadretti quadrettato calendario password timer labirinto tabellina tabelline moltiplicazioni divisioni addizioni sottrazioni etichette cartello attestato segnaposto pentagramma tombola volantino
ricordami svegliami promemoria sveglia domani dopodomani stasera minuti secondi quanti quanto giorni mancano settimane radice quadrata percentuale chilometri grammi litri stampare soluzioni foglio righe fattoriale mediana frazione binario romani
lunedì martedì mercoledì giovedì venerdì sabato domenica gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre natale pasqua capodanno ferragosto
plurale participio passato sillabe vocali morse fahrenheit celsius biglietto regalo buono battaglia navale genera scritto""".split())
# Parole vere a una lettera da quelle: non sono errori (trovate nei testi del manuale di Jack, piu' le forme dello stesso nome)
_ESISTONO = frozenset("""addizione aprire aprirle aprile attentato attestati battaglie biglietti binari binaria bombola bonario borse buona buone buoni calendari carrello cartella cartelle cartelli cassato castello chilometro corse dighe divisione domenico dominica etichetta faggio figlio fogli foglia foglie forse frazioni frizione general genere generi genero generò giorno gironi grammo guanti guanto iscritto libri litro locali maggior mancato mancata mancate mancati mancino mancina aprilo aprila aprili aprine domini domain ridice gennaro giorgi gaggio cantello rimani soglio mores tombolo manzano manciano generai righi aggio quarrata caprile buglio laglio zuglio varzo agosta favale sebato moggio manmano romans romanz division pentagrammi labirinti mancava mancavo mandano mangio manzo marco mario marmo martello marzio marzi mazzo mediano mediani medina minute minuta minuto moltiplicazione morde morne morsa morsi morso morte mosse mouse nasale navali navata oglio omaggio orazione paggio passano passata passate passati passavo passito percentuali plurali quadrate quadrati quadrato quando quanta quante quarti quarto quinti quinto radici raggio razione regala regali regalò regolo ricordarmi ricordati ridami right romana romane romania romano romanzi sabati sabato saggio salato scritta scritte scritti second seconda seconde secondo seconds settimana sillaba soluzione sottrazione stampate stampante suono svegli svegliarmi svegliati sveglie sveglio tabellino tabellone tassato tenera trazione tuono veglia vocale voglio volantini worse domina domine domande domando domanda gusto angusto stampato stampata litigi lastre quinte quanti fattoriali mediane radice time times tiger miner dimora remore romando giugni batuffoli svaniti nasali navale sudore cartellone pasquale pasquali natali natale vitali martiri gonfio foglietto maggi maggese giuramento mezzogiorno stare""".split())
_ALTRE = {"sodoku": "sudoku", "soduku": "sudoku", "suduku": "sudoku", "sudoko": "sudoku", "dmn": "domani", "qnti": "quanti", "qnte": "quante", "quadrettini": "quadretti", "quadretini": "quadretti", "qnt": "quanto", "passwd": "password", "psw": "password", "pwd": "password", "sn": "sono", "ke": "che", "gg": "giorni", "min.": "minuti",
          "compleano": "compleanno", "parolle": "parole", "ventipercento": "20%", "diecipercento": "10%", "cinquantapercento": "50%"}
_INSIEME = ((re.compile(r"(?i)\b(?:cruci verba|crucci ?verba|cruciverbe)\b"), "cruciverba"), (re.compile(r"(?i)\bpass word\b"), "password"), (re.compile(r"(?i)\bquando fa(?= \d)"), "quanto fa"), (re.compile(r"(?i)\bqnt (?=giorn|or[ae]|min|sett|lett|person)"), "quanti "),
            (re.compile(r"(?i)\Atabellina (\d{1,2})\Z"), r"tabellina del \1"), (re.compile(r"(?i)\A(?:in )?numeri romani (\d{1,4})\Z"), r"\1 in numeri romani"), (re.compile(r"(?i)\A(password|pin) (?:da |di )?(\d{1,2})(?: caratteri| cifre)?\Z"), r"genera una \1 di \2 caratteri"))
_SUE = re.compile(r"(?i)\bscritt[oa]\b|\btesto\b|[:«\"“\n]")   # da li' in poi sono parole sue


def _una(a: str, b: str) -> bool:
    """Una lettera di troppo, che manca, sbagliata, o due scambiate."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    return a[i + 1:] == b[i + 1:] or a[i + 1:] == b[i:] or a[i:] == b[i + 1:] or len(a) == len(b) and a[i:i + 2] == b[i:i + 2][::-1] and a[i + 2:] == b[i + 2:]


def _parola(m: re.Match) -> str:
    p = m[0].lower()
    if p in _ALTRE:
        return _ALTRE[p]
    if len(p) < 5 or p in _CHIAVI or p in _ESISTONO:
        return m[0]
    vicine = [c for c in _CHIAVI if len(c) >= 5 and _una(p, c)]
    return vicine[0] if len(vicine) == 1 else m[0]


def corretta(testo) -> str:
    """La frase corretta, o "" se non c'era niente da correggere."""
    if not isinstance(testo, str) or not 5 <= len(testo) <= 200:
        return ""
    t = " ".join(testo.split())
    fine = m.start() if (m := _SUE.search(t)) else len(t)
    capo = _INSIEME[3][0].sub(_INSIEME[3][1], t[:fine])
    capo = re.sub(r"(?<![\w/.@-])[a-zà-ÿA-ZÀ-Ý]{2,20}\.?(?![\w/@-]|\.\w)", lambda m: _parola(m) if not m[0].endswith(".") or m[0].lower() in _ALTRE else _parola(re.match(r"\w+", m[0])) + ".", capo)
    for cerca, metti in _INSIEME:
        capo = cerca.sub(metti, capo)
    nuova = capo + t[fine:]
    from . import forme_corte
    return forme_corte.lunga(nuova) or (nuova if nuova != t else "")   # «piedi in metri 6»: dopo la battitura, la forma intera
